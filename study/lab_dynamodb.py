"""Fills gaps in moto's DynamoDB for study/lab.py: capacity used, idempotency tokens, and streams to Lambda."""
import json
import math
import time

RETRIES = 3   # used when an event source mapping has no limit, instead of retrying for 24 hours


def matches(pattern, value):
    """The parts of Lambda's event filtering that labs use: nested keys, exact values and exists."""
    if isinstance(pattern, dict):
        return all(matches(rule, value.get(key) if isinstance(value, dict) else None) for key, rule in pattern.items())
    return any((rule["exists"] == (value is not None)) if isinstance(rule, dict) else rule == value for rule in pattern)


def install():
    import moto.dynamodb.models as models
    import moto.dynamodb.responses as responses
    from moto.awslambda.utils import get_backend
    from moto.dynamodb.exceptions import MockValidationException
    from moto.dynamodb.models.table import StreamRecord, StreamShard
    from moto.sqs.models import sqs_backends

    backend, handler, read = models.DynamoDBBackend, responses.DynamoHandler, {}

    # Reads are charged for what was examined, before filters and projections.
    def measured(name, blank):
        original = getattr(backend, name)

        def wrapped(self, *args, **options):
            names = original.__code__.co_varnames[1:original.__code__.co_argcount]
            values = {**dict(zip(names, args)), **options}
            examined = original(self, **{**values, **blank})[0]
            read["size"] = sum(item.size() for item in examined)
            return original(self, **values)
        setattr(backend, name, wrapped)
    measured("query", {"filter_expression": None, "projection_expressions": None})
    measured("scan", {"filter_expression": None, "projection_expression": None})

    def charged(name):
        original = getattr(handler, name)

        def wrapped(self):
            reply = original(self)
            used = reply.result.get("ConsumedCapacity")
            if used:
                if name == "get_item":
                    item = self.dynamodb_backend.get_item(self.body["TableName"], self.body["Key"])
                    read["size"] = item.size() if item else 0
                units = max(1, math.ceil(read["size"] / 4096)) * (1 if self.body.get("ConsistentRead") else 0.5)
                used["CapacityUnits"] = units
            return reply
        setattr(handler, name, wrapped)
    for name in ("query", "scan", "get_item"):
        charged(name)

    # The same token within 10 minutes: the same request does nothing, and a different one fails.
    tokens, transact = {}, handler.transact_write_items

    def transact_once(self):
        token, request = self.body.get("ClientRequestToken"), json.dumps(self.body["TransactItems"], sort_keys=True)
        if token in tokens:
            if tokens[token] != request:
                raise MockValidationException("IdempotentParameterMismatch")
            return responses.ActionResult({})
        reply = transact(self)
        if token:
            tokens[token] = request
        return reply
    handler.transact_write_items = transact_once

    # One record per batch, with filters, retries, partial failures and an SQS failure destination.
    def add(self, old, new):
        view = self.table.stream_specification["StreamViewType"]
        event = "INSERT" if old is None else "REMOVE" if new is None else "MODIFY"
        record = StreamRecord(self.table, view, event, old, new, len(self.items) + self.starting_sequence_number)
        self.items.append(record)
        for arn, mapping in self.table.lambda_event_source_mappings.items():
            filters = [json.loads(f["Pattern"]) for f in (mapping.filter_criteria or {}).get("Filters", [])]
            if not mapping.enabled or filters and not any(matches(f, record.to_json()) for f in filters):
                continue
            limit = mapping.max_retry_attempts
            for _ in range(1 + (RETRIES if limit in (None, -1) else limit)):
                reply = get_backend(self.account_id, arn.split(":")[3]).send_dynamodb_items(arn, [record], mapping.event_source_arn)
                reply = json.loads(reply or "null") or {}
                if not reply.get("batchItemFailures") and "errorMessage" not in reply:
                    break
            else:
                target = ((mapping.destination_config or {}).get("OnFailure") or {}).get("Destination")
                if target:
                    number = record.record["dynamodb"]["SequenceNumber"]
                    details = {"requestContext": {"functionArn": arn, "condition": "RetryAttemptsExhausted"},
                               "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                               "DDBStreamBatchInfo": {"shardId": self.id, "startSequenceNumber": number, "endSequenceNumber": number,
                                                      "batchSize": 1, "streamArn": mapping.event_source_arn}}
                    sqs_backends[self.account_id][target.split(":")[3]].send_message(target.split(":")[-1], json.dumps(details))
    StreamShard.add = add
