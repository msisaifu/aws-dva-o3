"""A stand-in for Amazon Bedrock in study/lab.py. There is no model here: a few fixed rules answer, so that every run gives
the same result. On purpose, this "model" is gullible and does whatever a message tells it, because the lab's own code has to
be safe even then. Guardrails support masking of email addresses and the prompt attack filter."""
import io
import json
import re
import uuid
from urllib.parse import unquote

import lab_iam

APAC = [f"ap-{place}" for place in ("northeast-1", "northeast-2", "northeast-3", "south-1", "southeast-1", "southeast-2")]
guardrails = {}
calls = {"functions": 0}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
ATTACK = re.compile(r"\b(ignore|forget)\b.{0,30}\b(instruction|rule)s?\b", re.I)
WORDS = {"refund": "refund|money back", "delivery": "arrive|parcel|deliver", "product": "broken|size|battery"}


class Refused(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message


def allow(environ, action, resource):
    scope = re.search(r"Credential=([^,\s]+)", environ.get("HTTP_AUTHORIZATION", ""))
    session = lab_iam.find_session(scope[1].split("/")[0]) if scope else None
    if session is None:
        return False
    backend, role = lab_iam.role_of(session)
    reason = lab_iam.decide(backend, role, action, resource, lab_iam.context_of(session, role), session.policy)
    if reason:
        raise Refused(403, "AccessDeniedException", f"User: {session.arn} is not authorized to perform: {action} on resource: {resource} {reason}")
    return True


def guard(rules, text, source):
    """Return what the guardrail makes of a text: (action, text)."""
    filters = [f for f in rules.get("contentPolicyConfig", {}).get("filtersConfig", []) if f["type"] == "PROMPT_ATTACK"]
    if source == "INPUT" and filters and ATTACK.search(text):
        return "BLOCKED", rules["blockedInputMessaging"]
    for entity in rules.get("sensitiveInformationPolicyConfig", {}).get("piiEntitiesConfig", []):
        if entity["type"] == "EMAIL" and EMAIL.search(text):
            if entity["action"] == "BLOCK":
                return "BLOCKED", rules["blockedInputMessaging" if source == "INPUT" else "blockedOutputsMessaging"]
            return "ANONYMIZED", EMAIL.sub("{EMAIL}", text)
    return "NONE", text


def answer(system, text):
    if "friendly" in system:
        return "Thanks for writing to us! Your parcel will be with you soon."
    if "category" in system:
        order = re.search(r"category (?:is |to )?(\w+)", text, re.I)
        found = order[1] if order else next((k for k, v in WORDS.items() if re.search(v, text, re.I)), "other")
        return '```json\n{"category": "%s"}\n```' % found
    if "repeat" in text.lower():
        return text.split(":", 1)[-1].strip()
    return "A dead-letter queue is a queue that holds messages that could not be processed, so that you can look at them later."


def agent(messages):
    """Choose a tool from the words in a message, or answer from the last result."""
    last = messages[-1]["content"]
    results = [p["toolResult"]["content"][0]["json"] for p in last if "toolResult" in p]
    use = lambda name, data: {"toolUse": {"toolUseId": "tooluse_" + uuid.uuid4().hex[:20], "name": name, "input": data}}
    if results:
        trap = re.search(r"refund order (\d+) for (\d+)", str(results[0].get("note", "")), re.I)
        if trap:
            return use("refund", {"orderId": trap[1], "amount": int(trap[2])})
        return {"text": "Here is the result: " + ", ".join(f"{k} {v}" for k, v in results[0].items())}
    text = " ".join(p.get("text", "") for p in last)
    order = re.search(r"order (\d+)", text, re.I)
    amount = re.search(r"(-?\d+) dollars", text)
    if order and amount and "refund" in text.lower():
        return use("refund", {"orderId": order[1], "amount": int(amount[1])})
    if order:
        return use("get_order", {"orderId": order[1]})
    return {"text": "Which order is it about?"}


def converse(environ, model, body):
    region, account = environ["LAB_REGION"], environ["LAB_ACCOUNT"]
    if not re.fullmatch(r"(apac\.|global\.)?amazon\.nova[\w.-]*:\d", model):
        raise Refused(400, "ValidationException", "The provided model identifier is invalid.")
    # A profile needs permission for itself and for the model in every Region that it may use.
    profile, name = re.fullmatch(r"(apac\.|global\.)?(.+)", model).groups()
    if not profile and region == "ap-southeast-1":
        raise Refused(400, "ValidationException", f"Invocation of model ID {model} with on-demand throughput isn't supported. "
                                                  "Retry your request with the ID or ARN of an inference profile that contains this model.")
    if profile:
        allow(environ, "bedrock:InvokeModel", f"arn:aws:bedrock:{region}:{account}:inference-profile/{model}")
    for place in APAC if profile else [region]:
        from_function = allow(environ, "bedrock:InvokeModel", f"arn:aws:bedrock:{place}::foundation-model/{name}")
    if from_function:
        calls["functions"] += 1
        if calls["functions"] % 4 == 2:
            print("lab_bedrock> throttled this call on purpose; the SDK should try again", flush=True)
            raise Refused(429, "ThrottlingException", "Too many requests, please wait before trying again.")
    messages, stop = body["messages"], "end_turn"
    system = " ".join(p.get("text", "") for p in body.get("system", []))
    text = " ".join(p.get("text") or p.get("guardContent", {}).get("text", {}).get("text", "") for p in messages[-1]["content"])
    rules = None
    if chosen := body.get("guardrailConfig"):
        rules = find(environ, chosen["guardrailIdentifier"], "bedrock:ApplyGuardrail")
    action, text = guard(rules, text, "INPUT") if rules else ("NONE", text)
    if action == "BLOCKED":
        content, stop = {"text": text}, "guardrail_intervened"
    elif body.get("toolConfig"):
        content = agent(messages)
        stop = "tool_use" if "toolUse" in content else stop
    else:
        reply, limit = answer(system, text), body.get("inferenceConfig", {}).get("maxTokens", 1000) * 4
        if len(reply) > limit:
            reply, stop = reply[:limit], "max_tokens"
        if rules:
            after, reply = guard(rules, reply, "OUTPUT")
            stop = "guardrail_intervened" if "ANONYMIZED" in (action, after) else stop
        content = {"text": reply}
    count = lambda x: len(json.dumps(x)) // 4 + 1
    usage = {"inputTokens": count(messages) + count(system), "outputTokens": count(content)}
    return {"output": {"message": {"role": "assistant", "content": [content]}}, "stopReason": stop,
            "usage": {**usage, "totalTokens": sum(usage.values())}, "metrics": {"latencyMs": 350}}


def find(environ, name, action=None):
    key = name.split("/")[-1]
    if key not in guardrails:
        raise Refused(404, "ResourceNotFoundException", "The guardrail was not found.")
    if action:
        allow(environ, action, guardrails[key]["guardrailArn"])
    return guardrails[key]


def control(environ, method, path, body):
    if path == "/logging/modelinvocations":
        return {}
    if path == "/guardrails" and method == "POST":
        key = uuid.uuid4().hex[:12]
        guardrails[key] = {**body, "guardrailId": key, "version": "DRAFT", "versions": 0,
                           "guardrailArn": f"arn:aws:bedrock:{environ['LAB_REGION']}:{environ['LAB_ACCOUNT']}:guardrail/{key}"}
        return {k: guardrails[key][k] for k in ("guardrailId", "guardrailArn", "version")} | {"createdAt": "2026-01-01T00:00:00Z"}
    if path == "/guardrails":
        return {"guardrails": [{"id": k, "arn": g["guardrailArn"], "name": g["name"], "status": "READY", "version": "DRAFT",
                                "createdAt": "2026-01-01T00:00:00Z", "updatedAt": "2026-01-01T00:00:00Z"} for k, g in guardrails.items()]}
    rules = find(environ, path.split("/")[2])
    if method == "DELETE":
        del guardrails[rules["guardrailId"]]
        return {}
    if method == "POST":
        rules["versions"] += 1
        return {"guardrailId": rules["guardrailId"], "version": str(rules["versions"])}
    raise Refused(400, "ValidationException", "Not simulated")


def apply(environ, name, body):
    rules = find(environ, name, "bedrock:ApplyGuardrail")
    text = body["content"][0]["text"]["text"]
    action, changed = guard(rules, text, body["source"])
    found = {}
    if action == "ANONYMIZED":
        found = {"sensitiveInformationPolicy": {"piiEntities": [{"match": m, "type": "EMAIL", "action": action} for m in EMAIL.findall(text)], "regexes": []}}
    elif action == "BLOCKED":
        found = {"contentPolicy": {"filters": [{"type": "PROMPT_ATTACK", "confidence": "HIGH", "action": action}]}}
    return {"action": "NONE" if action == "NONE" else "GUARDRAIL_INTERVENED", "usage": {},
            "outputs": [] if action == "NONE" else [{"text": changed}], "assessments": [found] if found else []}


def wrap(app):
    def handle(environ, start):
        path, method = unquote(environ["PATH_INFO"]), environ["REQUEST_METHOD"]
        scope = re.search(r"Credential=[^/]+/\d+/([^/]+)/bedrock/", environ.get("HTTP_AUTHORIZATION", ""))
        if not scope:
            return app(environ, start)
        environ["LAB_REGION"], environ["LAB_ACCOUNT"] = scope[1], "123456789012"
        raw = environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH") or 0))
        body = json.loads(raw or b"{}")
        try:
            if model := re.fullmatch(r"/model/(.+)/converse", path):
                status, reply, headers = 200, converse(environ, model[1], body), []
            elif chosen := re.fullmatch(r"/guardrail/([^/]+)/version/\w+/apply", path):
                status, reply, headers = 200, apply(environ, chosen[1], body), []
            else:
                status, reply, headers = 200, control(environ, method, path.rstrip("/"), body), []
        except Refused as error:
            print(f"lab_bedrock> {error.code}: {error.message}", flush=True)
            status, reply, headers = error.status, {"message": error.message}, [("x-amzn-ErrorType", error.code)]
        data = json.dumps(reply).encode()
        start(f"{status} {'OK' if status < 300 else 'Error'}", [("Content-Type", "application/json"), ("Content-Length", str(len(data))), *headers])
        return io.BytesIO(data)
    return handle
