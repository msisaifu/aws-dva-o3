"""Fills gaps in moto's messaging services for study/lab.py: SQS batches to Lambda, SNS queue policies,
EventBridge targets, moving messages out of a dead-letter queue, and JSONata in Step Functions."""
import json
import os
import sys
import threading
import time
import traceback
import uuid

import lab_iam

AGAIN = 0.3   # seconds before a failed message is tried again, instead of the queue's visibility timeout
LATER = float(os.environ.get("LAB_LATER", 0))   # the same, but other messages overtake it in the meantime


def poll():
    """What Lambda's pollers do: read a batch, call the function, and delete what worked."""
    from moto.awslambda.models import lambda_backends
    from moto.sqs.models import sqs_backends
    while True:
        time.sleep(AGAIN)
        for account, regions in list(lambda_backends.items()):
            for region, functions in list(regions.items()):
                for mapping in list(functions._event_source_mappings.values()):
                    if ":sqs:" not in mapping.event_source_arn or not mapping.enabled:
                        continue
                    try:
                        deliver(functions, sqs_backends[account][region], mapping)
                    except Exception:
                        traceback.print_exc()


def deliver(functions, queues, mapping):
    name = mapping.event_source_arn.split(":")[-1]
    if name not in queues.queues:
        return
    role = functions.get_function(mapping.function_arn).role
    for action in ("ReceiveMessage", "DeleteMessage", "GetQueueAttributes"):
        if not lab_iam.service_can(role, f"sqs:{action}", mapping.event_source_arn):
            return print(f"lab_iam> {role} can't call sqs:{action} on {name}", flush=True)
    messages = queues.receive_message(name, mapping.batch_size, 0, 60, ["All"])
    if not messages:
        return
    records = [{"messageId": m.id, "receiptHandle": m.receipt_handle, "body": m.body, "messageAttributes": {},
                "attributes": {"ApproximateReceiveCount": str(m.approximate_receive_count), "SentTimestamp": str(m.sent_timestamp)},
                "eventSource": "aws:sqs", "eventSourceARN": mapping.event_source_arn, "awsRegion": functions.region_name} for m in messages]
    headers = {}
    reply = functions.invoke(function_name=mapping.function_arn, qualifier=None, body=json.dumps({"Records": records}),
                             headers={}, response_headers=headers)
    failed = {m.id for m in messages}
    if "x-amz-function-error" not in headers:
        reply = json.loads(reply or "null") or {}
        reports = "ReportBatchItemFailures" in (mapping.function_response_types or [])
        failed = {f["itemIdentifier"] for f in reply.get("batchItemFailures", [])} if reports else set()
    for message in messages:
        if message.id not in failed:
            queues.delete_message(name, message.receipt_handle)
    def show_again():
        for message in messages:
            if message.id in failed:
                queues.change_message_visibility(name, message.receipt_handle, 0)
    if LATER:
        threading.Timer(LATER, show_again).start()
    else:
        time.sleep(AGAIN)
        show_again()


def install():
    import jsonata
    from botocore.credentials import Credentials
    import moto.core.config as config
    from moto.core.responses import ActionResult
    from moto.events.models import EventPattern, Rule
    from moto.events.responses import EventsHandler
    from moto.sns.models import Subscription
    from moto.sqs.models import Queue, sqs_backends
    from moto.sqs.responses import SQSResponse
    from moto.stepfunctions.parser.models import StepFunctionsParserBackend
    from moto.stepfunctions.parser.asl.jsonata import jsonata as engine
    from moto.stepfunctions.parser.asl.utils.boto_client import boto_client_for

    config.default_user_config["stepfunctions"] = {"execute_state_machine": True}

    def evaluate(expression):
        try:
            return jsonata.Jsonata(expression).evaluate(None)
        except Exception as error:
            raise engine.JSONataException("UNKNOWN", str(error))
    engine._eval_jsonata = evaluate

    # moto calls the function while a message is being sent, one message at a time. poll() does it instead.
    add = Queue.add_message

    def add_only(self, message):
        mappings, self.lambda_event_source_mappings = self.lambda_event_source_mappings, {}
        try:
            add(self, message)
        finally:
            self.lambda_event_source_mappings = mappings
    Queue.add_message = add_only
    threading.Thread(target=poll, daemon=True).start()

    # A topic can send only to a queue whose policy allows SNS. Otherwise the message is lost, without an error.
    publish = Subscription.publish

    def publish_if_allowed(self, *args, **options):
        if self.protocol == "sqs":
            account, region = self.endpoint.split(":")[4], self.endpoint.split(":")[3]
            queue = sqs_backends[account][region].queues.get(self.endpoint.split(":")[-1])
            if queue is None or "sns.amazonaws.com" not in str(queue.policy):
                return
        publish(self, *args, **options)
    Subscription.publish = publish_if_allowed

    # Rules can also start workflows and call functions.
    send = Rule.send_to_targets

    def send_to_all(self, event, *args, **options):
        every = self.targets
        self.targets = [t for t in every if t["Arn"].split(":")[2] not in ("states", "lambda")]
        try:
            send(self, event, *args, **options)
        finally:
            self.targets = every
        if not self.event_pattern.matches_event(event):
            return
        for target in self.targets:
            service, region = target["Arn"].split(":")[2:4]
            body = json.dumps(event, default=str)
            if service == "states":
                if not lab_iam.service_can(target.get("RoleArn", ""), "states:StartExecution", target["Arn"]):
                    print(f"lab_iam> {target.get('RoleArn')} can't start {target['Arn']}", flush=True)
                    continue
                boto_client_for(region, "stepfunctions").start_execution(stateMachineArn=target["Arn"], input=body)
            elif service == "lambda":
                boto_client_for(region, "lambda").invoke(FunctionName=target["Arn"], InvocationType="Event", Payload=body)
    Rule.send_to_targets = send_to_all

    def test_event_pattern(self):
        event = json.loads(self._get_param("Event"))
        return json.dumps({"Result": EventPattern.load(self._get_param("EventPattern")).matches_event(event)})
    EventsHandler.test_event_pattern = test_event_pattern

    # A run without a name gets a random one.
    start = StepFunctionsParserBackend.start_execution

    def start_named(self, *args, **options):
        names = start.__code__.co_varnames[1:start.__code__.co_argcount]
        options = {**dict(zip(names, args)), **options}
        options["name"] = options.get("name") or str(uuid.uuid4())
        return start(self, **options)
    StepFunctionsParserBackend.start_execution = start_named

    # A workflow's tasks use the workflow's role.
    def client_with_role(region, service, state_credentials=None):
        client = boto_client_for(region, service, state_credentials)
        if state_credentials:
            session = lab_iam.credentials_for(state_credentials.role_arn, "workflow")
            client._request_signer._credentials = Credentials(session.access_key_id, session.secret_access_key, session.session_token)
        return client
    import moto.stepfunctions.parser.asl.component.state.exec.state_task.service.state_task_service_factory  # noqa: F401
    for module in list(sys.modules.values()):
        if module.__name__.startswith("moto.stepfunctions") and getattr(module, "boto_client_for", None) is boto_client_for:
            module.boto_client_for = client_with_role

    def start_message_move_task(self):
        source = self._get_param("SourceArn").split(":")[-1]
        queues = self.sqs_backend
        dead = queues.queues[source]
        home = next(q for q in queues.queues.values() if q.dead_letter_queue is dead)
        for message in list(dead._messages):
            dead._messages.remove(message)
            message.approximate_receive_count, message.visible_at = 0, 0
            home.add_message(message)
        if self.headers.get("X-Amz-Target"):
            return ActionResult({"TaskHandle": "lab"})
        # Older AWS CLIs expect XML, for which moto uses the wrong name.
        return ("<StartMessageMoveTaskResponse><StartMessageMoveTaskResult><TaskHandle>lab</TaskHandle></StartMessageMoveTaskResult>"
                "<ResponseMetadata><RequestId>lab</RequestId></ResponseMetadata></StartMessageMoveTaskResponse>")
    SQSResponse.start_message_move_task = start_message_move_task
