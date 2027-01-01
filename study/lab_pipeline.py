"""CodeBuild and CodePipeline for study/lab.py. A build runs its buildspec's commands on this computer, a pipeline runs its stages with
its role's permissions, and the Lambda deploy action shifts an alias's traffic and goes back when an alarm fires. A minute lasts four seconds."""
import datetime
import io
import json
import os
import random
import re
import subprocess
import tempfile
import threading
import time
import uuid
import zipfile
from pathlib import Path

import boto3
import yaml

import lab_iam

ACCOUNT, MINUTE = "123456789012", 4
projects, builds, pipelines, executions, last_error, history = {}, {}, {}, {}, {}, []
now = lambda: datetime.datetime.now(datetime.timezone.utc)


def client(service, role, region, port):
    s = lab_iam.credentials_for(role, "pipeline")
    return boto3.client(service, region_name=region, endpoint_url=f"http://localhost:{port}", aws_access_key_id=s.access_key_id,
                        aws_secret_access_key=s.secret_access_key, aws_session_token=s.session_token)


# ---------- CodeBuild ----------

def run_build(build, project, port, home, given=None):
    """The phases in AWS's order. A failed build phase still leads to post_build, and a failed earlier one doesn't."""
    role, region, name = project["serviceRole"], build["region"], project["name"]
    s3, logs = client("s3", role, region, port), client("logs", role, region, port)
    lines, good = [], True

    def phase(kind, work):
        nonlocal good
        start, error = now(), None
        try:
            work()
        except Exception as problem:   # noqa: BLE001  every problem fails the phase
            error, good = str(problem), False
        build["phases"].append({"phaseType": kind, "phaseStatus": "FAILED" if error else "SUCCEEDED", "startTime": start, "endTime": now(),
                                "contexts": [{"statusCode": "COMMAND_EXECUTION_ERROR", "message": error}] if error else []})
        return not error

    with tempfile.TemporaryDirectory(dir=home) as folder:
        def source():
            data = given
            if data is None:
                bucket, key = project["source"]["location"].split("/", 1)
                data = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                for item in archive.infolist():
                    path = Path(archive.extract(item, folder))
                    if path.is_file():
                        path.chmod(item.external_attr >> 16 & 0o777 or 0o644)

        def commands(kind):
            for command in (spec["phases"].get(kind) or {}).get("commands") or []:
                lines.append(f"[Container] Running command {command}")
                env = {**os.environ, "PATH": f"{home}/shims:{os.environ['PATH']}", "HOME": str(home), "CODEBUILD_BUILD_ID": build["id"],
                       "CODEBUILD_BUILD_SUCCEEDING": str(int(good)), "PYTHONDONTWRITEBYTECODE": "1"}
                done = subprocess.run(["bash", "-c", command], cwd=folder, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                lines.extend(done.stdout.splitlines())
                if done.returncode:
                    raise RuntimeError(f"Error while executing command: {command}. Reason: exit status {done.returncode}")

        def upload():
            rules = spec.get("artifacts")
            if project["artifacts"]["type"] == "NO_ARTIFACTS" or not rules:
                return
            base, data = Path(folder) / rules.get("base-directory", "."), io.BytesIO()
            files = sorted({f for pattern in rules["files"] for f in base.glob(pattern) if f.is_file()})
            if not files:
                raise RuntimeError("CLIENT_ERROR: no matching artifact paths found")
            with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
                for file in files:
                    archive.write(file, file.relative_to(base))
            build["output"] = data.getvalue()
            to = project["artifacts"]
            if to["type"] == "S3":
                middle = [build["id"].split(":")[1]] if to.get("namespaceType") == "BUILD_ID" else []
                s3.put_object(Bucket=to["location"], Key="/".join([p for p in (to.get("path"), *middle, to["name"]) if p]), Body=build["output"])

        spec = {"phases": {}}
        phase("SUBMITTED", lambda: None)
        phase("PROVISIONING", lambda: None)
        go = phase("DOWNLOAD_SOURCE", source)
        if go:
            try:
                spec = yaml.safe_load((Path(folder) / "buildspec.yml").read_text())
            except OSError:
                go = phase("DOWNLOAD_SOURCE", lambda: (_ for _ in ()).throw(RuntimeError("YAML_FILE_ERROR: buildspec.yml: no such file or directory")))
        go = go and phase("INSTALL", lambda: commands("install")) and phase("PRE_BUILD", lambda: commands("pre_build"))
        if go:
            fine = phase("BUILD", lambda: commands("build"))
            if fine or (spec["phases"].get("build") or {}).get("on-failure") != "ABORT":
                phase("POST_BUILD", lambda: commands("post_build"))
            phase("UPLOAD_ARTIFACTS", upload)
        phase("FINALIZING", lambda: None)
    group, stream = f"/aws/codebuild/{name}", build["id"].split(":")[1]
    try:
        try:
            logs.create_log_group(logGroupName=group)
        except logs.exceptions.ResourceAlreadyExistsException:
            pass
        logs.create_log_stream(logGroupName=group, logStreamName=stream)
        logs.put_log_events(logGroupName=group, logStreamName=stream, logEvents=[{"timestamp": int(time.time() * 1000), "message": l or " "} for l in lines])
    except Exception as error:   # noqa: BLE001
        print("lab_pipeline> no build log:", error, flush=True)
    build["phases"].append({"phaseType": "COMPLETED", "startTime": now()})
    build.update(buildComplete=True, endTime=now(), currentPhase="COMPLETED", buildStatus="SUCCEEDED" if good else "FAILED")


# ---------- CodePipeline ----------

class Stopped(Exception):
    pass


def run_pipeline(run, port, home, first=0):
    pipeline, region = run["pipeline"], run["region"]
    role, store = pipeline["roleArn"], pipeline["artifactStore"]["location"]
    aws = lambda service: client(service, role, region, port)

    def source(action, settings):
        made = aws("s3").get_object(Bucket=settings["S3Bucket"], Key=settings["S3ObjectKey"])
        run["revision"] = made.get("VersionId")
        return made["Body"].read(), f"S3 version {run['revision']}"

    def build(action, settings):
        started = aws("codebuild").start_build(projectName=settings["ProjectName"], idempotencyToken=run["id"] + action["name"])["build"]["id"]
        while not builds[started]["buildComplete"]:
            time.sleep(0.2)
        if builds[started]["buildStatus"] != "SUCCEEDED":
            bad = next(p for p in builds[started]["phases"] if p.get("phaseStatus") == "FAILED")
            raise Stopped(f"Build terminated with state: FAILED. Phase: {bad['phaseType']}, Code: COMMAND_EXECUTION_ERROR, Message: {bad['contexts'][0]['message']}")
        return builds[started].get("output"), started

    def approve(action, settings):
        entry = run["actions"][-1]
        entry["token"] = str(uuid.uuid4())
        while "answer" not in entry:
            time.sleep(0.1)
        entry.pop("token")
        if entry["answer"]["status"] != "Approved":
            raise Stopped("Rejected: " + entry["answer"]["summary"])
        return None, entry["answer"]["summary"]

    def deploy(action, settings):
        lambdas, name, alias = aws("lambda"), settings["FunctionName"], settings["FunctionAlias"]
        alarms = [a for a in settings.get("Alarms", "").split(",") if a]
        ringing = lambda: alarms and [a["AlarmName"] for a in aws("cloudwatch").describe_alarms(AlarmNames=alarms)["MetricAlarms"] if a["StateValue"] == "ALARM"]
        old = lambdas.get_alias(FunctionName=name, Name=alias)["FunctionVersion"]
        lambdas.get_function_configuration(FunctionName=name)
        lambdas.update_function_code(FunctionName=name, ZipFile=run["artifacts"][action["inputArtifacts"][0]["name"]])
        new = lambdas.publish_version(FunctionName=name)["Version"]
        shape = re.fullmatch(r"(Canary|Linear)(\d+)Percent(?:Every)?(\d+)Minutes?", settings.get("DeployStrategy", "AllAtOnce"))
        share = int(shape[2]) if shape else 100
        while share < 100:
            lambdas.update_alias(FunctionName=name, Name=alias, RoutingConfig={"AdditionalVersionWeights": {new: share / 100}})
            until = time.time() + int(shape[3]) * MINUTE
            while time.time() < until:
                if bad := ringing():
                    lambdas.update_alias(FunctionName=name, Name=alias, FunctionVersion=old, RoutingConfig={"AdditionalVersionWeights": {}})
                    raise Stopped(f"The deployment was rolled back to version {old}, because these alarms are in the ALARM state: {', '.join(bad)}")
                time.sleep(0.3)
            share = 100 if shape[1] == "Canary" else share + int(shape[2])
        lambdas.update_alias(FunctionName=name, Name=alias, FunctionVersion=new, RoutingConfig={"AdditionalVersionWeights": {}})
        return None, f"version {new}"

    work = {"S3": source, "CodeBuild": build, "Manual": approve, "Lambda": deploy}
    for stage in pipeline["stages"][first:]:
        for action in stage["actions"]:
            entry = {"stage": stage["name"], "name": action["name"], "type": action["actionTypeId"], "status": "InProgress", "start": now(), "id": str(uuid.uuid4())}
            run["actions"].append(entry)
            try:
                for item in action.get("inputArtifacts") or []:   # The role has to be able to read the artifact.
                    key = f"{pipeline['name']}/{item['name']}/{run['id']}"
                    run["artifacts"][item["name"]] = aws("s3").get_object(Bucket=store, Key=key)["Body"].read()
                data, entry["summary"] = work[action["actionTypeId"]["provider"]](action, action.get("configuration", {}))
                for item in action.get("outputArtifacts") or []:
                    run["artifacts"][item["name"]] = data
                    aws("s3").put_object(Bucket=store, Key=f"{pipeline['name']}/{item['name']}/{run['id']}", Body=data)
                entry.update(status="Succeeded", end=now())
            except Exception as error:   # noqa: BLE001
                entry.update(status="Failed", end=now(), summary=str(error))
                run.update(status="Failed", end=now())
                print("lab_pipeline> stopped:", error, flush=True)
                return
    run.update(status="Succeeded", end=now())


def install(port, home):
    from moto.awslambda.models import LambdaBackend, lambda_backends
    from moto.cloudwatch.models import cloudwatch_backends
    from moto.cloudwatch.responses import CloudWatchResponse
    from moto.codebuild.responses import CodeBuildResponse
    from moto.codepipeline.responses import CodePipelineResponse
    from moto.core.exceptions import JsonRESTError
    from moto.core.responses import ActionResult, EmptyResult

    # ---------- An alias with two versions, and alarms on its errors ----------
    plain = LambdaBackend.invoke

    def invoke(self, function_name, qualifier, body, headers, response_headers):
        name = function_name.split(":function:")[-1]
        if ":" in name:
            name, qualifier = name.split(":")
        version = qualifier
        try:
            alias = self.get_alias(qualifier, name) if qualifier and not qualifier.isdigit() and qualifier != "$LATEST" else None
        except Exception:   # noqa: BLE001  no such alias: the original gives the right error
            alias = None
        if alias:
            version = alias.function_version
            for other, weight in ((alias.routing_config or {}).get("AdditionalVersionWeights") or {}).items():
                version = other if random.random() < float(weight) else version
        reply = plain(self, name if alias else function_name, version if alias else qualifier, body, headers, response_headers)
        response_headers["x-amz-executed-version"] = str(version or "$LATEST")
        if alias and "x-amz-function-error" in response_headers:
            last_error[f"{name}:{qualifier}"] = time.time()
            for alarm in cloudwatch_backends[self.account_id][self.region_name].alarms.values():
                if alarm.namespace == "AWS/Lambda" and alarm.metric_name == "Errors" and any(d.name == "Resource" and d.value == f"{name}:{qualifier}" for d in alarm.dimensions):
                    history.insert(0, (alarm.name, now(), f"Alarm updated from {alarm.state_value} to ALARM")) if alarm.state_value != "ALARM" else None
                    alarm.update_state("Threshold Crossed: 1 datapoint was greater than or equal to the threshold (1.0).", "{}", "ALARM")
                    threading.Thread(target=calm, args=(alarm, f"{name}:{qualifier}"), daemon=True).start()
        return reply

    def calm(alarm, resource):
        while time.time() < last_error[resource] + 2 * MINUTE:
            time.sleep(0.5)
        if alarm.state_value == "ALARM":
            history.insert(0, (alarm.name, now(), "Alarm updated from ALARM to OK"))
            alarm.update_state("Threshold Crossed: no datapoints were received and missing data is notBreaching.", "{}", "OK")
    LambdaBackend.invoke = invoke
    CloudWatchResponse.describe_alarm_history = lambda api: ActionResult({"AlarmHistoryItems": [
        {"AlarmName": name, "Timestamp": when, "HistoryItemType": "StateUpdate", "HistorySummary": text}
        for name, when, text in history if name == (api._get_param("AlarmName") or name)]})

    def refuse(kind, message):
        raise JsonRESTError(kind, message)

    # ---------- CodeBuild ----------
    def shown(name):
        p = projects.get(name) or refuse("ResourceNotFoundException", f"Project cannot be found: arn:aws:codebuild:ap-southeast-1:{ACCOUNT}:project/{name}")
        return {**p, "arn": f"arn:aws:codebuild:ap-southeast-1:{ACCOUNT}:project/{name}"}

    def save_project(api):
        given = {k: api._get_param(k) for k in ("name", "source", "artifacts", "environment", "serviceRole", "logsConfig", "timeoutInMinutes")}
        projects[given["name"]] = {**projects.get(given["name"], {}), **{k: v for k, v in given.items() if v is not None}}
        return ActionResult({"project": shown(given["name"])})

    def start_build(api):
        project = shown(api._get_param("projectName"))
        key = f"{project['name']}:{uuid.uuid4()}"
        build = builds[key] = {"id": key, "region": api.region, "projectName": project["name"], "buildStatus": "IN_PROGRESS", "currentPhase": "SUBMITTED",
                               "buildComplete": False, "startTime": now(), "phases": []}
        run = next((r for r in executions.values() if (api._get_param("idempotencyToken") or "?").startswith(r["id"])), None)
        given = run and next(iter(run["artifacts"].values()))
        if project["source"]["type"] == "CODEPIPELINE" and not run:
            refuse("InvalidInputException", "Source type CODEPIPELINE can only be started by CodePipeline")
        threading.Thread(target=run_build, args=(build, project, port, home, given), daemon=True).start()
        return ActionResult({"build": view(build)})

    def view(build):
        return {**{k: v for k, v in build.items() if k not in ("region", "output")}, "logs": {"groupName": f"/aws/codebuild/{build['projectName']}", "streamName": build["id"].split(":")[1]}}

    for name, call in {
        "create_project": save_project, "update_project": save_project, "start_build": start_build,
        "batch_get_builds": lambda api: ActionResult({"builds": [view(builds[i]) for i in api._get_param("ids")]}),
        "batch_get_projects": lambda api: ActionResult({"projects": [shown(n) for n in api._get_param("names") if n in projects]}),
        "list_projects": lambda api: ActionResult({"projects": sorted(projects)}),
        "delete_project": lambda api: projects.pop(api._get_param("name"), None) and EmptyResult() or EmptyResult(),
    }.items():
        setattr(CodeBuildResponse, name, call)

    # ---------- CodePipeline ----------
    def start(pipeline, region, first=0, target=None, trigger="StartPipelineExecution"):
        run = {"id": str(uuid.uuid4()), "pipeline": pipeline, "region": region, "status": "InProgress", "start": now(), "actions": [], "artifacts": {}, "trigger": trigger}
        executions[run["id"]] = run
        if target:   # A rollback uses the artifacts of the earlier execution.
            run.update(kind="ROLLBACK", target=target["id"])
            pipeline_role = client("s3", pipeline["roleArn"], region, port)
            for name, data in target["artifacts"].items():
                pipeline_role.put_object(Bucket=pipeline["artifactStore"]["location"], Key=f"{pipeline['name']}/{name}/{run['id']}", Body=data)
        threading.Thread(target=run_pipeline, args=(run, port, home, first), daemon=True).start()
        return run

    def find(api, key="name"):
        name = api._get_param(key) or api._get_param("pipelineName")
        return pipelines.get(name) or refuse("PipelineNotFoundException", f"Account '{ACCOUNT}' does not have a pipeline with name '{name}'")

    def of(pipeline):
        return [r for r in reversed(executions.values()) if r["pipeline"]["name"] == pipeline["name"]]

    def create_pipeline(api):
        p = api._get_param("pipeline")
        p["version"] = pipelines.get(p["name"], {}).get("version", 0) + 1
        fresh = p["name"] not in pipelines
        pipelines[p["name"]] = p
        if fresh:
            start(p, api.region, trigger="CreatePipeline")
        return ActionResult({"pipeline": p})

    def action_state(entry):
        latest = {"actionExecutionId": entry["id"], "status": entry["status"], "lastStatusChange": entry.get("end", entry["start"])}
        for key in ("token", "summary"):
            if entry.get(key):
                latest[key] = entry[key]
        if entry["status"] == "Failed":
            latest["errorDetails"] = {"code": "JobFailed", "message": entry["summary"]}
        return {"actionName": entry["name"], "latestExecution": latest}

    def get_pipeline_state(api):
        p = find(api)
        states = []
        for stage in p["stages"]:
            run = next((r for r in of(p) if any(a["stage"] == stage["name"] for a in r["actions"])), None)
            mine = [a for a in run["actions"] if a["stage"] == stage["name"]] if run else []
            state = {"stageName": stage["name"], "inboundTransitionState": {"enabled": True}, "actionStates": [action_state(a) for a in mine]}
            if mine:
                state["latestExecution"] = {"pipelineExecutionId": run["id"], "status": mine[-1]["status"]}
            states.append(state)
        return ActionResult({"pipelineName": p["name"], "pipelineVersion": p["version"], "stageStates": states})

    def put_approval_result(api):
        for run in of(find(api, "pipelineName")):
            for entry in run["actions"]:
                if entry.get("token") and entry["token"] == api._get_param("token"):
                    entry["answer"] = api._get_param("result")
                    return ActionResult({"approvedAt": now()})
        refuse("InvalidApprovalTokenException", "The approval token is not valid")

    def summary(r):
        return {"pipelineExecutionId": r["id"], "status": r["status"], "startTime": r["start"], "lastUpdateTime": r.get("end", now()),
                "executionType": r.get("kind", "STANDARD"), "trigger": {"triggerType": r["trigger"]}}

    def get_pipeline_execution(api):
        r = executions.get(api._get_param("pipelineExecutionId")) or refuse("PipelineExecutionNotFoundException", "The pipeline execution was not found")
        return ActionResult({"pipelineExecution": {"pipelineName": r["pipeline"]["name"], "pipelineVersion": r["pipeline"]["version"], "pipelineExecutionId": r["id"], "status": r["status"]}})

    def list_action_executions(api):
        only = (api._get_param("filter") or {}).get("pipelineExecutionId")
        found = [(r, a) for r in of(find(api, "pipelineName")) if only in (None, r["id"]) for a in reversed(r["actions"])]
        return ActionResult({"actionExecutionDetails": [{
            "pipelineExecutionId": r["id"], "actionExecutionId": a["id"], "stageName": a["stage"], "actionName": a["name"], "status": a["status"], "startTime": a["start"],
            "output": {"executionResult": {"externalExecutionSummary": a.get("summary") or "", **({"errorDetails": {"code": "JobFailed", "message": a["summary"]}} if a["status"] == "Failed" else {})}},
        } for r, a in found]})

    def rollback_stage(api):
        p, target = find(api, "pipelineName"), executions.get(api._get_param("targetPipelineExecutionId"))
        names = [s["name"] for s in p["stages"]]
        stage = api._get_param("stageName")
        if not target or target.get("kind") == "ROLLBACK" or not any(a["stage"] == stage and a["status"] == "Succeeded" for a in target["actions"]):
            refuse("UnableToRollbackStageException", "The target execution did not succeed in this stage")
        one = {**p, "stages": [s for s in p["stages"] if s["name"] == stage]}
        return ActionResult({"pipelineExecutionId": start(one, api.region, 0, target, "ManualRollback")["id"]}) if stage in names[1:] else refuse("ValidationException", "Source stages can't be rolled back")

    def delete_pipeline(api):
        pipelines.pop(api._get_param("name"), None)
        return EmptyResult()

    for name, call in {
        "create_pipeline": create_pipeline, "update_pipeline": create_pipeline, "delete_pipeline": delete_pipeline, "get_pipeline_state": get_pipeline_state,
        "get_pipeline": lambda api: ActionResult({"pipeline": find(api), "metadata": {}}), "rollback_stage": rollback_stage,
        "list_pipelines": lambda api: ActionResult({"pipelines": [{"name": n, "version": p["version"], "pipelineType": p.get("pipelineType", "V1")} for n, p in pipelines.items()]}),
        "start_pipeline_execution": lambda api: ActionResult({"pipelineExecutionId": start(find(api), api.region)["id"]}),
        "list_pipeline_executions": lambda api: ActionResult({"pipelineExecutionSummaries": [summary(r) for r in of(find(api, "pipelineName"))][:api._get_param("maxResults") or 100]}),
        "get_pipeline_execution": get_pipeline_execution, "list_action_executions": list_action_executions, "put_approval_result": put_approval_result,
    }.items():
        setattr(CodePipelineResponse, name, call)
