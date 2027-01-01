"""Amazon ECS on Fargate for study/lab.py. moto keeps clusters, task definitions and services, but starts nothing.
This starts each task's app (see lab_docker.py) with its task role, fetches secrets with its execution role,
replaces stopped tasks, rolls out new revisions, and rolls back like the deployment circuit breaker."""
import json
import os
import random
import signal
import socket
import threading
import time
import urllib.request
from pathlib import Path

import lab_docker
import lab_iam

THRESHOLD = 3   # How many tasks may fail before a rollback. AWS uses 3 for small services.


class Failed(Exception):
    pass


def install(gateway, home):
    from moto.core.utils import utcnow
    from moto.ec2.models import ec2_backends
    from moto.ecr.models import ecr_backends
    from moto.ecs.models import EC2ContainerServiceBackend as Backend, Service, Task, TaskDefinition, ecs_backends
    from moto.ecs.responses import EC2ContainerServiceResponse as Api
    from moto.ssm.models import ssm_backends
    lock = threading.RLock()
    breakers = {}   # service name -> is its circuit breaker on?
    running, rollouts, backends = {}, {}, set()   # task ARN -> its process; service ARN -> its rollout

    def allowed(role, action, resource):
        if not lab_iam.service_can(role, action, resource):
            raise Failed(f"AccessDeniedException: User: {role.replace(':role/', ':assumed-role/').replace(':iam:', ':sts:')} is not authorized to "
                         f"perform: {action} on resource: {resource} because no identity-based policy allows the {action} action")

    def launch(backend, task):
        """Start a task's container, or say why it can't start."""
        definition = backend.describe_task_definition(task.task_definition_arn)
        account, region = backend.account_id, backend.region_name
        container = definition.container_definitions[0]
        execution, role = definition.execution_role_arn, definition.task_role_arn
        registry, _, rest = container["image"].partition("/")
        repository, _, tag = rest.rpartition(":")
        try:
            allowed(execution, "ecr:GetAuthorizationToken", "*")
            env = {item["name"]: item["value"] for item in container.get("environment", [])}
            for secret in container.get("secrets") or []:
                allowed(execution, "ssm:GetParameters", secret["valueFrom"])
                parameter = ssm_backends[account][region].get_parameter(secret["valueFrom"].split(":parameter")[1])
                env[secret["name"]] = parameter.response_object(decrypt=True, region=region)["Value"]
        except Failed as error:
            raise Failed(f"ResourceInitializationError: unable to pull secrets or registry auth: {error}")
        store = ecr_backends[account][region].repositories.get(repository)
        with lab_docker.state(home) as data:
            image = data["images"].get(f"pushed:{container['image']}")
        if not image or not store or not any(tag in (i.image_tags or []) for i in store.images):
            raise Failed(f"CannotPullContainerError: pull image manifest has been retried 1 time(s): failed to resolve ref {container['image']}: not found")
        allowed(execution, "ecr:BatchGetImage", store.arn)
        if role:
            keys = lab_iam.credentials_for(role, task.id)
            env.update(AWS_ACCESS_KEY_ID=keys.access_key_id, AWS_SECRET_ACCESS_KEY=keys.secret_access_key, AWS_SESSION_TOKEN=keys.session_token)
        env.update(AWS_REGION=region, AWS_DEFAULT_REGION=region, AWS_ENDPOINT_URL=f"http://localhost:{gateway.port}")
        process, port = lab_docker.start(home, image, env, task.id)
        details = {d["name"]: d["value"] for d in task.attachments[0]["details"]}
        ip = f"203.0.113.{random.randint(20, 250)}"
        ec2_backends[account][region].get_network_interface(details["networkInterfaceId"]).public_ip = ip
        lab_docker.address(home, ip, port)
        logs = container.get("logConfiguration", {}).get("options", {})
        running[task.task_arn] = {"process": process, "port": port, "logs": logs, "stream": f"{logs.get('awslogs-stream-prefix')}/{container['name']}/{task.id}", "read": 0, "started": time.time()}

    def end(task, reason):
        task.last_status = task.desired_status = "STOPPED"
        task.stopped_reason = task.stopped_reason or reason
        found = running.pop(task.task_arn, None)
        for detail in task.attachments[0]["details"]:   # The network interface goes away with its task.
            ec2_backends[task._account_id][task.region_name].enis.pop(detail["value"], None)
        if found:
            copy_logs(task, found)
            try:
                os.killpg(found["process"].pid, signal.SIGTERM)
            except OSError:
                pass

    def copy_logs(task, found):
        text = (Path(home) / f"{task.id}.log").read_text()
        lines, found["read"] = text[found["read"]:].splitlines(), len(text)
        if not lines or not found["logs"]:
            return
        logs = gateway.client("logs")
        try:
            logs.create_log_stream(logGroupName=found["logs"]["awslogs-group"], logStreamName=found["stream"])
        except logs.exceptions.ClientError:
            pass
        now = int(time.time() * 1000)
        logs.put_log_events(logGroupName=found["logs"]["awslogs-group"], logStreamName=found["stream"], logEvents=[{"timestamp": now, "message": line} for line in lines])

    def container_of(task):
        return ecs_backends[task._account_id][task.region_name].describe_task_definition(task.task_definition_arn).container_definitions[0]

    def healthy(task):
        """With a health check, the app must say that it is well. Without one, ECS is content when the app runs."""
        if not container_of(task).get("healthCheck"):
            with socket.socket() as line:
                return line.connect_ex(("localhost", running[task.task_arn]["port"])) == 0
        try:
            return urllib.request.urlopen(f"http://localhost:{running[task.task_arn]['port']}/health", timeout=1).status == 200
        except Exception:
            return False

    def deployment(service, arn):
        now = utcnow()
        return {**service.deployments[0], "id": f"ecs-svc/{random.randint(10**18, 10**19)}", "status": "PRIMARY", "rolloutState": "IN_PROGRESS", "failedTasks": 0,
                "rolloutStateReason": "ECS deployment in progress.", "taskDefinition": arn, "runningCount": 0, "createdAt": now, "updatedAt": now}

    # moto adds up memory per container, which Fargate tasks needn't set, and moves tasks on each time they are read.
    Backend._calculate_task_resource_requirements = lambda self, definition: {}
    Task.advance = lambda self: None
    run_task = Backend.run_task

    def tick(backend, service):
        wanted = service.desired_count if service.status == "ACTIVE" else 0
        arn = backend.describe_task_definition(service.task_definition).arn
        rollout = rollouts.setdefault(service.arn, {"target": None, "good": None, "failures": 0, "again": 0})
        breaker = breakers.get(service.name, True)
        if rollout["target"] != arn:
            first = rollout["target"] is None
            rollout.update(target=arn, failures=0)
            new = deployment(service, arn)
            service.deployments = [new] if first else [new, *({**d, "status": "ACTIVE"} for d in service.deployments[:1])]
        tasks = [t for t in backend.tasks.get(service.cluster_name, {}).values() if t.group == f"service:{service.name}" and t.last_status != "STOPPED"]
        for task in list(tasks):
            if task.task_arn not in running or running[task.task_arn]["process"].poll() is not None:
                if service.deployments[0]["rolloutState"] == "IN_PROGRESS":
                    rollout["failures"] += 1
                end(task, "Essential container in task exited")
                tasks.remove(task)
            elif container_of(task).get("healthCheck") and not healthy(task) and time.time() > running[task.task_arn]["started"] + 4:
                rollout["failures"] += 1
                end(task, "Task failed container health checks")
                tasks.remove(task)
        new = [t for t in tasks if t.task_definition_arn == arn]
        for task in new[wanted:]:
            end(task, "Scaling activity initiated by deployment")
        new = new[:wanted]
        if len(new) < wanted and (rollout["failures"] < THRESHOLD or not breaker and time.time() > rollout["again"]):
            rollout["again"] = time.time() + 2   # ECS waits longer after each failure.
            task, = run_task(backend, service.cluster_name, arn, 1, None, service.deployments[0]["id"], None, "FARGATE", service.network_configuration, f"service:{service.name}")
            try:
                task.last_status = "PENDING"
                launch(backend, task)
                new.append(task)
            except Failed as error:
                rollout["failures"] += 1
                end(task, str(error))
        ready = [t for t in new if healthy(t)]
        for task in ready:
            task.last_status = "RUNNING"
        primary = service.deployments[0]
        old = [t for t in tasks if t.task_definition_arn != arn]
        if breaker and rollout["failures"] >= THRESHOLD and rollout["good"] and rollout["good"] != arn:
            primary.update(rolloutState="FAILED", rolloutStateReason="ECS deployment circuit breaker: tasks failed to start.")
            message = f"(service {service.name}) rolling back to {rollout['good'].split('/')[-1]}."
            service.events.insert(0, {"id": primary["id"], "createdAt": utcnow(), "message": message})
            service.task_definition = rollout["good"]
        elif len(ready) == wanted:
            for task in old:
                end(task, "Scaling activity initiated by deployment")
            old = []
            primary.update(rolloutState="COMPLETED", rolloutStateReason="ECS deployment completed.")
            service.deployments, rollout["good"], rollout["failures"] = [primary], arn, 0
        primary.update(runningCount=len(ready), pendingCount=wanted - len(ready), desiredCount=wanted, failedTasks=rollout["failures"])
        service.running_count, service.pending_count = len(ready) + len(old), wanted - len(ready)

    def loop():
        while True:
            time.sleep(0.3)
            with lock:
                for backend in list(backends):
                    for service in list(backend.services.values()):
                        try:
                            tick(backend, service)
                        except Exception as error:
                            print(f"lab_containers> {type(error).__name__}: {error}", flush=True)
                    for tasks in backend.tasks.values():
                        for task in tasks.values():
                            if found := running.get(task.task_arn):
                                copy_logs(task, found)
                                if found["process"].poll() is not None:
                                    end(task, "Essential container in task exited")
    threading.Thread(target=loop, daemon=True).start()

    def definition_from_template(cls, name, template, account_id, region_name, **options):
        given = template["Properties"]
        containers = []
        for item in given["ContainerDefinitions"]:
            log = item.get("LogConfiguration", {})
            containers.append({"name": item["Name"], "image": item["Image"], "essential": True,
                               "environment": [{"name": e["Name"], "value": e["Value"]} for e in item.get("Environment", [])],
                               "secrets": [{"name": e["Name"], "valueFrom": e["ValueFrom"]} for e in item.get("Secrets", [])],
                               "logConfiguration": {"logDriver": log.get("LogDriver"), "options": log.get("Options", {})}})
        return ecs_backends[account_id][region_name].register_task_definition(
            given["Family"], containers, network_mode=given["NetworkMode"], cpu=given["Cpu"], memory=given["Memory"],
            requires_compatibilities=given["RequiresCompatibilities"], task_role_arn=given.get("TaskRoleArn"), execution_role_arn=given["ExecutionRoleArn"])

    def service_from_template(cls, name, template, account_id, region_name, **options):
        given = template["Properties"]
        network = given["NetworkConfiguration"]["AwsvpcConfiguration"]
        subnets = network["Subnets"]
        return ecs_backends[account_id][region_name].create_service(
            given["Cluster"].split("/")[-1], name, int(given["DesiredCount"]), task_definition_str=given["TaskDefinition"], launch_type=given["LaunchType"],
            network_configuration={"awsvpcConfiguration": {"subnets": subnets.split(",") if isinstance(subnets, str) else subnets,
                                                           "securityGroups": network["SecurityGroups"], "assignPublicIp": network["AssignPublicIp"]}})
    TaskDefinition.create_from_cloudformation_json = classmethod(definition_from_template)
    Service.create_from_cloudformation_json = classmethod(service_from_template)

    def with_breaker(original, first):
        def call(api):
            given = api._get_param("deploymentConfiguration")
            if first or given:
                name = (api._get_param("serviceName") or api._get_param("service")).split("/")[-1]
                breakers[name] = ((given or {}).get("deploymentCircuitBreaker") or {}).get("enable", False)
            return original(api)
        return call
    Api.create_service, Api.update_service = with_breaker(Api.create_service, True), with_breaker(Api.update_service, False)

    create_service, update_service, delete_service, stop_task = Backend.create_service, Backend.update_service, Backend.delete_service, Backend.stop_task
    list_tasks = Backend.list_tasks

    def listed(self, cluster=None, container=None, family=None, started_by=None, service=None, status=None):
        """Like AWS: running tasks, unless the caller asks for stopped ones, and only those of the given service."""
        found = list_tasks(self, cluster, container, family, started_by, None, None)
        return [t for t in found if t.desired_status == (status or "RUNNING") and (not service or t.group == f"service:{service.split('/')[-1]}")]

    def create(self, *args, **options):
        with lock:
            backends.add(self)
            service = create_service(self, *args, **options)
            service.events = []
            tick(self, service)
            return service

    def update(self, properties):
        with lock:
            service = update_service(self, properties)
            tick(self, service)
            return service

    def delete(self, cluster, name, force):
        with lock:
            for task in self.tasks.get(cluster.split("/")[-1], {}).values():
                if task.group == f"service:{name}" and task.last_status != "STOPPED":
                    end(task, "Service deleted")
            return delete_service(self, cluster, name, force)

    def run(self, *args, **options):
        with lock:
            backends.add(self)
            tasks = run_task(self, *args, **options)
            for task in tasks:
                try:
                    launch(self, task)
                except Failed as error:
                    end(task, str(error))
            return tasks

    def stop(self, cluster, name, reason):
        with lock:
            task = stop_task(self, cluster, name, reason)
            end(task, reason or "Task stopped by user")
            return task
    Backend.list_tasks = listed
    Backend.create_service, Backend.update_service, Backend.delete_service, Backend.run_task, Backend.stop_task = create, update, delete, run, stop
