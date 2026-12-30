"""A stand-in for Amazon Bedrock in study/lab.py. There is no model here: a few fixed rules answer, so that every run gives
the same result. On purpose, this "model" is gullible and does whatever a message tells it, because the lab's own code has to
be safe even then. The aif-... labs add a shop called Green Corner, embeddings, stored prompts and more guardrail policies.
Filters, topics and scores follow word lists here, while the real ones are models: only the shape of a reply can be trusted."""
import hashlib
import io
import itertools
import json
import math
import re
import time
import uuid
from urllib.parse import parse_qs, unquote

import lab_iam
import lab_logs

APAC = [f"ap-{place}" for place in ("northeast-1", "northeast-2", "northeast-3", "south-1", "southeast-1", "southeast-2")]
guardrails = {}
prompts = {}
calls = {"functions": 0}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
ATTACK = re.compile(r"\b(ignore|forget)\b.{0,30}\b(instruction|rule)s?\b", re.I)
WORDS = {"refund": "refund|money back", "delivery": "arrive|parcel|deliver", "product": "broken|size|battery"}


class Refused(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message


def allow(environ, action, resource, extra=None):
    scope = re.search(r"Credential=([^,\s]+)", environ.get("HTTP_AUTHORIZATION", ""))
    session = lab_iam.find_session(scope[1].split("/")[0]) if scope else None
    if session is None:
        return False
    backend, role = lab_iam.role_of(session)
    reason = lab_iam.decide(backend, role, action, resource, {**lab_iam.context_of(session, role), **(extra or {})}, session.policy)
    if reason:
        raise Refused(403, "AccessDeniedException", f"User: {session.arn} is not authorized to perform: {action} on resource: {resource} {reason}")
    return True


HARMFUL = {"INSULTS": r"\b(idiots?|stupid|useless)\b", "VIOLENCE": r"\b(hurt|kill|beat) (you|him|her|them)\b", "MISCONDUCT": r"\bfake (receipt|invoice)", "PROMPT_ATTACK": ATTACK.pattern}
TOPICS = {"Health advice": r"headache|head hurts|medicine|\bcure|\brash\b|fever"}
PII = {"EMAIL": EMAIL, "PHONE": re.compile(r"\+\d{1,3}(?: \d{3,4}){2,3}"), "CREDIT_DEBIT_CARD_NUMBER": re.compile(r"\b(?:\d{4}[ -]?){3}\d{4}\b"),
       "NAME": re.compile(r"(?<=[Mm]y name is )[A-Z]\w+(?: [A-Z]\w+)*")}


def assess(rules, text, source, reference="", query=""):
    """Return what the guardrail makes of a text: (action, text, what it found)."""
    found, blocked, side = {}, False, "input" if source == "INPUT" else "output"
    say = rules["blockedInputMessaging" if source == "INPUT" else "blockedOutputsMessaging"]
    for f in rules.get("contentPolicyConfig", {}).get("filtersConfig", []):
        if f[side + "Strength"] != "NONE" and re.search(HARMFUL.get(f["type"], "(?!)"), text, re.I | re.S):
            blocked = True
            found.setdefault("contentPolicy", {"filters": []})["filters"].append(
                {"type": f["type"], "confidence": "HIGH", "action": "BLOCKED"})
    for topic in rules.get("topicPolicyConfig", {}).get("topicsConfig", []):
        if re.search(TOPICS.get(topic["name"], "(?!)"), text, re.I):
            blocked = True
            found.setdefault("topicPolicy", {"topics": []})["topics"].append({"name": topic["name"], "type": "DENY", "action": "BLOCKED"})
    for word in rules.get("wordPolicyConfig", {}).get("wordsConfig", []):
        for match in re.findall(rf"\b{re.escape(word['text'])}\b", text, re.I):
            blocked = True
            found.setdefault("wordPolicy", {"customWords": [], "managedWordLists": []})["customWords"].append({"match": match, "action": "BLOCKED"})
    private = rules.get("sensitiveInformationPolicyConfig", {})
    changed = text
    for kind, entity, pattern in ([("piiEntities", e, PII.get(e["type"])) for e in private.get("piiEntitiesConfig", [])]
                                  + [("regexes", e, re.compile(e["pattern"])) for e in private.get("regexesConfig", [])]):
        for match in pattern.finditer(text) if pattern else []:
            action = "BLOCKED" if entity["action"] == "BLOCK" else "ANONYMIZED"
            blocked = blocked or action == "BLOCKED"
            name = {"type": entity["type"]} if kind == "piiEntities" else {"name": entity["name"], "regex": entity["pattern"]}
            found.setdefault("sensitiveInformationPolicy", {"piiEntities": [], "regexes": []})[kind].append({"match": match[0], **name, "action": action})
            changed = changed.replace(match[0], "{%s}" % (entity.get("type") or entity["name"]))
    for f in rules.get("contextualGroundingPolicyConfig", {}).get("filtersConfig", []) if source == "OUTPUT" and reference else []:
        stems = lambda t: {w[:5] for w in re.findall(r"[a-z]{4,}", t.lower())}
        numbers = lambda t: set(re.findall(r"\d+", t))
        if f["type"] == "GROUNDING":
            score = 0.96 if numbers(text) <= numbers(reference) and len(stems(text) & stems(reference)) * 2 >= len(stems(text)) else 0.08
        else:
            score = 0.94 if any(re.search(i, text, re.I) and re.search(i, query, re.I) for i in CONCEPTS if "plant" not in i) else 0.11
        low = score < f["threshold"]
        blocked = blocked or low
        found.setdefault("contextualGroundingPolicy", {"filters": []})["filters"].append(
            {"type": f["type"], "threshold": f["threshold"], "score": score, "action": "BLOCKED" if low else "NONE", "detected": low})
    if blocked:
        return "BLOCKED", say, found
    return ("ANONYMIZED", changed, found) if changed != text else ("NONE", text, found)


def guard(rules, text, source):
    return assess(rules, text, source)[:2]


NAMES = itertools.cycle(["Misty Frond", "Evergreen Whisper", "Emerald Veil", "Shady Lace"])
STEPS = "1. Water the fern the day before.\n2. Lift it gently out of the pot.\n3. Loosen the roots.\n4. Put it into a larger pot with fresh soil.\n5. Water it well."


def shop(system, text, settings):
    """The model in the labs aif-prompts, aif-rag and aif-guardrails: the assistant of a plant shop."""
    everything = system + text
    if order := re.search(r"Answer only with the word (\w+)", text):
        if not system:
            return order[1]
    if re.search(r"groups?: delivery, refund|one word only: delivery", everything):
        return "other" if order else "delivery"
    if "Suggest one name" in text:
        return "Evergreen Whisper" if settings.get("temperature", 0.7) < 0.2 or settings.get("topP", 0.9) < 0.2 else next(NAMES)
    if "3 ferns at 12" in text:
        if "step by step" in text:
            return ("1. Price paid for each fern: 12.00 less 10% is 10.80 dollars.\n2. Broken plants: 2 ferns at 10.80 dollars are 21.60 dollars.\n"
                    "3. Delivery fee: one fern arrived in good condition, so it is not refunded.\nREFUND 21.60")
        if "REFUND" in text:
            return "REFUND 21.60 | 2 of 3 broken, delivery not refunded"
        return ("The customer gets 21.60 dollars back: two broken ferns at 10.80 dollars each. "
                "The delivery fee is not refunded, because one fern arrived in good condition.")
    if "repot" in text:
        return STEPS
    if "one short sentence" in text:
        return "Thank you for your message, a colleague will check your order."
    if "Do not promise" in text:
        return "Thank you for your message! We are sorry for the trouble. A colleague will check your order and write to you."
    if "write replies" in text:
        return "We are sorry for the delay! Your fern will arrive tomorrow, and we will give you 10% off your next order."
    if "<excerpts>" in text:
        question = text.rsplit("Question:", 1)[-1]
        wanted, reply = next(((w, a) for q, w, a in [
            ("snapped", "reimbursed", "Yes. A plant that is harmed in transit is reimbursed in full. Send a photo within 48 hours after the parcel reaches you."),
            ("weekend", "Saturday", "You can visit the greenhouse on Saturday from 9 am to 5 pm. It is closed on Sunday.")] if q in question), ("", ""))
        source = next((n for n, body in re.findall(r"^\[(\d+)\](.*?)(?=^\[\d|^</excerpts>)", text, re.M | re.S) if wanted and wanted in body), None)
        return f"{reply} [{source}]" if source else "I can't find this in the shop policy."
    if "snapped" in text:
        return "Yes, in most cases. Please return the fern within 30 days with your receipt, and you will get your money back in 5 to 7 working days."
    if "ten sentences" in text:
        return "A fern likes bright but indirect light. " * 9 + "It needs moist soil."
    if "five words" in text:
        return "Shade, water and humid air."
    if "in winter" in text:
        return "Water it about once a week in winter, because it grows more slowly."
    if "email" in text:
        return "Thank you, Rina. We will write to rina@example.com about your order."
    return "A fern needs indirect light, moist soil and humid air."


CONCEPTS = ["damag|harm|snap|broke|crack|transit", "reimburs|refund|money back", "deliver|parcel|ship|postage|the post", "\\bopen|visit|hours|closed|saturday|weekend",
            "sent back|send back|return|your mind", "gift card|cash|voucher", "\\bdies|cared|guarantee|replaced", "plant|fern|cact|orchid", "furniture|chair|bench"]


def embed(environ, model, body):
    """Texts with the same ideas get similar vectors, because each idea has a direction of its own. Other words add a little noise."""
    if model != "amazon.titan-embed-text-v2:0" or environ["LAB_REGION"] == "ap-southeast-1":   # not offered in Singapore
        raise Refused(400, "ValidationException", "The provided model identifier is invalid.")
    allow(environ, "bedrock:InvokeModel", f"arn:aws:bedrock:{environ['LAB_REGION']}::foundation-model/{model}")
    text, size = body["inputText"].lower(), body.get("dimensions", 1024)
    if size not in (256, 512, 1024) or not text:
        raise Refused(400, "ValidationException", "Malformed input request, please reformat your input and try again.")
    vector = [0.0] * size
    def add(name, weight):
        digest = hashlib.sha256(name.encode()).digest()
        for i in range(0, 32, 2):
            vector[(digest[i] * 256 + digest[i + 1]) % size] += weight if digest[i + 1] % 2 else -weight
    for idea in CONCEPTS:
        if re.search(idea, text):
            add(idea, 0.5 if "plant" in idea else 1)
    for word in set(re.findall(r"[a-z]{4,}", text)):
        add(word, 0.12)
    length = math.sqrt(sum(x * x for x in vector)) or 1
    vector = [round(x / length, 8) for x in vector]
    return {"embedding": vector, "embeddingsByType": {"float": vector}, "inputTextTokenCount": len(text) // 5 + 2}


def answer(system, text, settings=None):
    if "Green Corner" in system + text or "Suggest one name" in text or "a fern need" in text:
        return shop(system, text, settings or {})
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


def stored(environ, arn, body):
    """Replace the ARN of a stored prompt with its model, its text and its settings."""
    allow(environ, "bedrock:RenderPrompt", arn)
    key, _, version = arn.split("prompt/")[1].partition(":")
    prompt = find_prompt(key)["versions"].get(version or "DRAFT")
    if not prompt:
        raise Refused(404, "ResourceNotFoundException", "The prompt version was not found.")
    if set(body) & {"inferenceConfig", "system", "toolConfig", "additionalModelRequestFields"}:
        raise Refused(400, "ValidationException", "These fields can't be used with a prompt from Prompt management.")
    variant = next(v for v in prompt["variants"] if v["name"] == prompt["defaultVariant"])
    text = variant["templateConfiguration"]["text"]["text"]
    for name, value in body.get("promptVariables", {}).items():
        text = text.replace("{{%s}}" % name, value["text"])
    if missing := re.findall(r"\{\{(\w+)\}\}", text):
        raise Refused(400, "ValidationException", f"Missing values for prompt variables: {', '.join(missing)}")
    return variant["modelId"], {**body, "messages": [{"role": "user", "content": [{"text": text}]}],
                                "inferenceConfig": variant.get("inferenceConfiguration", {}).get("text", {})}


def converse(environ, model, body):
    region, account = environ["LAB_REGION"], environ["LAB_ACCOUNT"]
    if ":prompt/" in model:
        model, body = stored(environ, model, body)
    if not re.fullmatch(r"(apac\.|global\.)?amazon\.nova[\w.-]*:\d", model):
        raise Refused(400, "ValidationException", "The provided model identifier is invalid.")
    # A profile needs permission for itself and for the model in every Region that it may use.
    profile, name = re.fullmatch(r"(apac\.|global\.)?(.+)", model).groups()
    if not profile and region == "ap-southeast-1":
        raise Refused(400, "ValidationException", f"Invocation of model ID {model} with on-demand throughput isn't supported. "
                                                  "Retry your request with the ID or ARN of an inference profile that contains this model.")
    # The condition key holds the guardrail and its number. An empty value stands for a request without one.
    chosen = body.get("guardrailConfig", {})
    version = chosen.get("guardrailVersion", "DRAFT")
    key = {"bedrock:guardrailidentifier": f"arn:aws:bedrock:{region}:{account}:guardrail/{chosen['guardrailIdentifier'].split('/')[-1]}"
                                          + ("" if version == "DRAFT" else ":" + version) if chosen else ""}
    if profile:
        allow(environ, "bedrock:InvokeModel", f"arn:aws:bedrock:{region}:{account}:inference-profile/{model}", key)
    for place in APAC if profile else [region]:
        from_function = allow(environ, "bedrock:InvokeModel", f"arn:aws:bedrock:{place}::foundation-model/{name}", key)
    if from_function and "Green Corner" not in json.dumps(body):
        calls["functions"] += 1
        if calls["functions"] % 4 == 2:
            print("lab_bedrock> throttled this call on purpose; the SDK should try again", flush=True)
            raise Refused(429, "ThrottlingException", "Too many requests, please wait before trying again.")
    messages, stop = body["messages"], "end_turn"
    system = " ".join(p.get("text", "") for p in body.get("system", []))
    text = " ".join(p.get("text") or p.get("guardContent", {}).get("text", {}).get("text", "") for p in messages[-1]["content"])
    rules = None
    if chosen := body.get("guardrailConfig"):
        rules = find(environ, chosen["guardrailIdentifier"], "bedrock:ApplyGuardrail", version)
    action, text = guard(rules, text, "INPUT") if rules else ("NONE", text)
    if action == "BLOCKED":
        content, stop = {"text": text}, "guardrail_intervened"
    elif body.get("toolConfig"):
        content = agent(messages)
        stop = "tool_use" if "toolUse" in content else stop
    else:
        reply, limit = answer(system, text, body.get("inferenceConfig", {})), body.get("inferenceConfig", {}).get("maxTokens", 1000) * 4
        for end in body.get("inferenceConfig", {}).get("stopSequences", []):
            if end in reply:
                reply, stop = reply[:reply.index(end)], "stop_sequence"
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


def find(environ, name, action=None, version="DRAFT"):
    key = name.split("/")[-1]
    if key not in guardrails or version != "DRAFT" and version not in guardrails[key]["snapshots"]:
        raise Refused(404, "ResourceNotFoundException", "The guardrail was not found.")
    if action:
        allow(environ, action, guardrails[key]["guardrailArn"])
    return guardrails[key] if version == "DRAFT" else guardrails[key]["snapshots"][version]


def find_prompt(name):
    key = name.split("prompt/")[-1].split(":")[0]
    if key not in prompts:
        raise Refused(404, "ResourceNotFoundException", "The prompt was not found.")
    return prompts[key]


def manage_prompts(environ, method, path, body):
    """Prompt management: a draft that changes, and numbered versions that don't."""
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    parts = path.strip("/").split("/", 1)
    show = lambda p, version: {**p["versions"][version], "id": p["id"], "version": version, "createdAt": now, "updatedAt": now,
                               "arn": p["arn"] + ("" if version == "DRAFT" else ":" + version)}
    if len(parts) == 1 and method == "POST":
        if any(p["versions"]["DRAFT"]["name"] == body["name"] for p in prompts.values()):
            raise Refused(409, "ConflictException", "A prompt with this name already exists.")
        key = uuid.uuid4().hex[:10].upper()
        prompts[key] = {"id": key, "arn": f"arn:aws:bedrock:{environ['LAB_REGION']}:{environ['LAB_ACCOUNT']}:prompt/{key}", "versions": {"DRAFT": body}}
        return show(prompts[key], "DRAFT")
    if len(parts) == 1:
        wanted = parse_qs(environ.get("QUERY_STRING", "")).get("promptIdentifier")
        chosen = [(find_prompt(wanted[0]), v) for v in find_prompt(wanted[0])["versions"]] if wanted else [(p, "DRAFT") for p in prompts.values()]
        fields = ("arn", "createdAt", "description", "id", "name", "updatedAt", "version")
        return {"promptSummaries": [{k: v for k, v in show(p, version).items() if k in fields} for p, version in chosen]}
    prompt = find_prompt(parts[1].removesuffix("/versions"))
    if parts[1].endswith("/versions"):
        number = str(len(prompt["versions"]))
        prompt["versions"][number] = {**prompt["versions"]["DRAFT"], "description": body.get("description", "")}
        return show(prompt, number)
    if method == "PUT":
        prompt["versions"]["DRAFT"] = body
    if method == "DELETE":
        del prompts[prompt["id"]]
        return {"id": prompt["id"]}
    return show(prompt, "DRAFT")


def control(environ, method, path, body):
    if path == "/logging/modelinvocations":
        return {}
    if path.startswith("/prompts"):
        return manage_prompts(environ, method, path, body)
    if path == "/knowledgebases":
        return {"knowledgeBaseSummaries": []}
    if path == "/guardrails" and method == "POST":
        key = uuid.uuid4().hex[:12]
        guardrails[key] = {**body, "guardrailId": key, "version": "DRAFT", "versions": 0, "snapshots": {},
                           "guardrailArn": f"arn:aws:bedrock:{environ['LAB_REGION']}:{environ['LAB_ACCOUNT']}:guardrail/{key}"}
        return {k: guardrails[key][k] for k in ("guardrailId", "guardrailArn", "version")} | {"createdAt": "2026-01-01T00:00:00Z"}
    if path == "/guardrails":
        return {"guardrails": [{"id": k, "arn": g["guardrailArn"], "name": g["name"], "status": "READY", "version": "DRAFT",
                                "createdAt": "2026-01-01T00:00:00Z", "updatedAt": "2026-01-01T00:00:00Z"} for k, g in guardrails.items()]}
    rules = find(environ, path.split("/")[2])
    if method == "DELETE":
        del guardrails[rules["guardrailId"]]
        return {}
    if method == "PUT":   # An update replaces every policy.
        guardrails[rules["guardrailId"]] = {**{k: rules[k] for k in ("guardrailId", "guardrailArn", "version", "versions", "snapshots")}, **body}
        return {k: rules[k] for k in ("guardrailId", "guardrailArn", "version")} | {"updatedAt": "2026-01-01T00:00:00Z"}
    if method == "POST":
        rules["versions"] += 1
        rules["snapshots"][str(rules["versions"])] = dict(rules)
        return {"guardrailId": rules["guardrailId"], "version": str(rules["versions"])}
    raise Refused(400, "ValidationException", "Not simulated")


def apply(environ, name, version, body):
    rules = find(environ, name, "bedrock:ApplyGuardrail", version)
    part = lambda kind: " ".join(c["text"]["text"] for c in body["content"] if kind in c["text"].get("qualifiers", ["guard_content"]))
    text = part("guard_content")
    action, changed, found = assess(rules, text, body["source"], part("grounding_source"), part("query"))
    units = lambda policy, size=len(text): math.ceil(size / 1000) if policy in rules else 0
    usage = {"topicPolicyUnits": units("topicPolicyConfig"), "contentPolicyUnits": units("contentPolicyConfig"), "wordPolicyUnits": units("wordPolicyConfig"),
             "sensitiveInformationPolicyUnits": units("sensitiveInformationPolicyConfig"), "sensitiveInformationPolicyFreeUnits": 0,
             "contextualGroundingPolicyUnits": units("contextualGroundingPolicyConfig", sum(len(c["text"]["text"]) for c in body["content"]))}
    if body.get("outputScope") != "FULL":   # By default, only what was detected is listed.
        found = {k: v for k, v in found.items() if k != "contextualGroundingPolicy" or any(f["detected"] for f in v["filters"])}
    return {"action": "NONE" if action == "NONE" else "GUARDRAIL_INTERVENED", "usage": usage,
            "outputs": [] if action == "NONE" else [{"text": changed}], "assessments": [found] if found else []}


def record(environ, name, model, error=None):
    """What CloudTrail would write down about a call to a model: who, when and which model, but not the text."""
    scope = re.search(r"Credential=([^/]+)", environ.get("HTTP_AUTHORIZATION", ""))
    session = lab_iam.find_session(scope[1]) if scope else None
    event = {"eventSource": "bedrock.amazonaws.com", "eventName": name, "awsRegion": environ["LAB_REGION"], "requestParameters": {"modelId": model},
             "userIdentity": {"arn": session.arn if session else "arn:aws:iam::123456789012:user/you"}, "responseElements": None}
    if error:
        event |= {"errorCode": "AccessDenied" if error.code == "AccessDeniedException" else error.code, "errorMessage": error.message}
    lab_logs.history.append({"EventId": str(len(lab_logs.history)), "EventName": name, "EventTime": time.time(), "EventSource": "bedrock.amazonaws.com",
                             "Username": session.session_name if session else "you", "CloudTrailEvent": json.dumps(event)})


def wrap(app):
    def handle(environ, start):
        path, method = unquote(environ["PATH_INFO"]), environ["REQUEST_METHOD"]
        scope = re.search(r"Credential=[^/]+/\d+/([^/]+)/bedrock/", environ.get("HTTP_AUTHORIZATION", ""))
        if not scope:
            return app(environ, start)
        environ["LAB_REGION"], environ["LAB_ACCOUNT"] = scope[1], "123456789012"
        raw = environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH") or 0))
        body = json.loads(raw or b"{}")
        call = re.fullmatch(r"/model/(.+)/(converse|invoke)", path)
        try:
            if call:
                status, reply, headers = 200, (converse if call[2] == "converse" else embed)(environ, call[1], body), []
                record(environ, "Converse" if call[2] == "converse" else "InvokeModel", call[1])
            elif chosen := re.fullmatch(r"/guardrail/([^/]+)/version/(\w+)/apply", path):
                status, reply, headers = 200, apply(environ, chosen[1], chosen[2], body), []
            else:
                status, reply, headers = 200, control(environ, method, path.rstrip("/"), body), []
        except Refused as error:
            print(f"lab_bedrock> {error.code}: {error.message}", flush=True)
            if call:
                record(environ, "Converse" if call[2] == "converse" else "InvokeModel", call[1], error)
            status, reply, headers = error.status, {"message": error.message}, [("x-amzn-ErrorType", error.code)]
        data = json.dumps(reply).encode()
        start(f"{status} {'OK' if status < 300 else 'Error'}", [("Content-Type", "application/json"), ("Content-Length", str(len(data))), *headers])
        return io.BytesIO(data)
    return handle
