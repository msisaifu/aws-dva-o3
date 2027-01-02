"""A small API Gateway for study/lab.py: enough of REST and HTTP APIs to run a lab's requests.

moto stores API Gateway settings but doesn't answer requests. This does both. It follows the AWS
documentation for deployments, stages, authorisers, validation, usage plans and error responses,
and refuses patch operations that AWS lists as unsupported. It is a test tool, not a copy of AWS.
"""
import copy
import datetime
import hashlib
import json
import random
import re
import time
import urllib.parse
import uuid

import boto3
import jsonschema

import lab_cognito
import lab_iam
import lab_waf

IP = "203.0.113.10"  # What checkip.amazonaws.com returns in a test.
ACCOUNT = "123456789012"
PATCHES = {  # From "Patch operations" in the API Gateway API reference.
    "method": [("replace", r"/(authorizationType|authorizerId|apiKeyRequired|operationName|requestValidatorId)"),
               ("add|replace|remove", r"/requestModels/[^/]+"), ("add|replace|remove", r"/requestParameters/[^/]+")],
    "integration": [("replace", r"/(uri|credentials|httpMethod|passthroughBehavior|timeoutInMillis)")],
    "stage": [("replace|remove", r"/variables/[^/]+"), ("add|replace|remove", r"/accessLogSettings/(destinationArn|format)"),
              ("remove", r"/(accessLogSettings|canarySettings)"), ("replace", r"/(deploymentId|description|tracingEnabled)"),
              ("replace", r"/canarySettings/(percentTraffic|deploymentId)"),
              ("replace", r"/[^/]+/[^/]+/(throttling/(rateLimit|burstLimit)|logging/(loglevel|dataTrace)|metrics/enabled)")],
    "plan": [("add|replace", r"/quota/(limit|offset|period)"), ("add|replace", r"/throttle/(rateLimit|burstLimit)"), ("add|remove", r"/apiStages")],
    "account": [("replace", r"/cloudwatchRoleArn")],
}


class Refused(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message


def new_id(size=10):
    return "".join(random.choices("abcdefghijklmnopqrstuvwxyz0123456789", k=size))


def patch(kind, target, body):
    for op in body.get("patchOperations", []):
        path = op["path"]
        if not any(re.fullmatch(ops, op["op"]) and re.fullmatch(allowed, path) for ops, allowed in PATCHES[kind]):
            raise Refused(400, "BadRequestException", f"Invalid patch: {op['op']} {path}")
        keys = [k.replace("~1", "/").replace("~0", "~") for k in path[1:].split("/")]
        if kind == "stage" and len(keys) == 4:
            keys = ["methodSettings", "/".join(keys[:2]), "/".join(keys[2:])]
        if kind == "plan" and keys == ["apiStages"]:
            api, _, stage = op["value"].partition(":")
            target["apiStages"] = [x for x in target.get("apiStages", []) if x != {"apiId": api, "stage": stage}]
            if op["op"] == "add":
                target["apiStages"].append({"apiId": api, "stage": stage})
            continue
        place = target
        for key in keys[:-1]:
            if place.get(key) is None:
                place[key] = {}
            place = place[key]
        if op["op"] == "remove":
            place.pop(keys[-1], None)
        else:
            value = op.get("value", "")
            place[keys[-1]] = {"true": True, "false": False}.get(value, value)


class Gateway:
    def __init__(self, port):
        self.port, self.rest, self.http, self.keys, self.plans, self.account = port, {}, {}, {}, {}, {}
        self.cache = {}

    def client(self, name):
        return boto3.client(name, endpoint_url=f"http://localhost:{self.port}", region_name="ap-southeast-1",
                            aws_access_key_id="x", aws_secret_access_key="x")

    # ---------- Settings: the API that the AWS CLI calls ----------

    def settings(self, method, path, body, query):
        p = [urllib.parse.unquote(x) for x in path.strip("/").split("/")]
        if p[0] == "v2":
            return self.http_settings(method, p[2:], body)
        if p[0] == "account":
            if method == "PATCH":
                patch("account", self.account, body)
            return {k: v for k, v in self.account.items() if v}
        if p[0] == "apikeys":
            if method == "POST":
                key = {"id": new_id(), "value": new_id(40), "enabled": body.get("enabled", False), "name": body.get("name")}
                self.keys[key["id"]] = key
                return key
            return self.simple(self.keys, method, p[1:])
        if p[0] == "usageplans":
            if method == "POST" and len(p) == 1:
                for stage in body.get("apiStages", []):
                    self.find(self.find(self.rest, stage["apiId"])["stages"], stage["stage"])
                plan = {"id": new_id(6), "keys": {}, "used": {}, **body}
                self.plans[plan["id"]] = plan
                return self.shown(plan)
            plan = self.find(self.plans, p[1]) if len(p) > 1 else None
            if len(p) > 2 and method == "POST":
                plan["keys"][body["keyId"]] = self.find(self.keys, body["keyId"])
                return {"id": body["keyId"], "type": body["keyType"]}
            if method == "PATCH":
                patch("plan", plan, body)
                return self.shown(plan)
            if method == "DELETE" and plan.get("apiStages") and len(p) == 2:
                raise Refused(400, "BadRequestException", "Cannot delete usage plan because there are associated API stages")
            return self.simple(self.plans, method, p[1:])
        if len(p) == 1:
            if method == "POST":
                root = {"id": new_id(), "path": "/"}
                api = {"id": new_id(), "name": body["name"], "policy": body.get("policy"), "resources": {root["id"]: root},
                       "models": {}, "requestvalidators": {}, "authorizers": {}, "gatewayresponses": {}, "stages": {}, "deployments": {},
                       "endpointConfiguration": body.get("endpointConfiguration", {"types": ["EDGE"]})}
                if api["policy"]:
                    json.loads(api["policy"])
                self.rest[api["id"]] = api
                return {"id": api["id"], "name": api["name"], "endpointConfiguration": api["endpointConfiguration"]}
            return {"item": [{"id": a["id"], "name": a["name"]} for a in self.rest.values()]}
        api = self.find(self.rest, p[1])
        if len(p) == 2:
            if method == "DELETE":
                del self.rest[p[1]]
                return None
            return {"id": api["id"], "name": api["name"], "policy": api["policy"]}
        kind, rest = p[2], p[3:]
        if kind == "resources":
            return self.resources(api, method, rest, body)
        if kind == "deployments":
            return self.deploy(api, body) if method == "POST" else {"item": [{"id": k} for k in api["deployments"]]}
        if kind == "gatewayresponses":
            if method == "PUT":
                api[kind][rest[0]] = {"responseType": rest[0], **body}
                return api[kind][rest[0]]
            return self.simple(api[kind], method, rest)
        if kind == "stages":
            if rest[1:] == ["cache", "authorizers"]:
                self.cache.clear()
                return None
            if method == "PATCH":
                stage = self.find(api["stages"], rest[0])
                patch("stage", stage, body)
                if stage.get("accessLogSettings") and not self.account.get("cloudwatchRoleArn"):
                    raise Refused(400, "BadRequestException", "CloudWatch Logs role ARN must be set in account settings to enable logging")
                return stage
            return self.simple(api[kind], method, rest)
        if method == "POST" and kind in ("models", "requestvalidators", "authorizers"):
            item = {"id": new_id(6), **body}
            if kind == "models":
                jsonschema.Draft4Validator.check_schema(json.loads(body["schema"]))
            api[kind][item["name"] if kind == "models" else item["id"]] = item
            return item
        return self.simple(api[kind], method, rest)

    def shown(self, plan):
        return {k: v for k, v in plan.items() if k not in ("keys", "used")}

    def find(self, items, key):
        if key not in items:
            raise Refused(404, "NotFoundException", f"Invalid identifier specified: {key}")
        return items[key]

    def simple(self, items, method, rest):
        if not rest:
            return {"item": [self.shown(i) for i in items.values()]}
        item = self.find(items, rest[0])
        if method == "DELETE":
            del items[rest[0]]
            return None
        return self.shown(item)

    def resources(self, api, method, p, body):
        found = api["resources"]
        if not p:
            return {"item": list(found.values())}
        resource = self.find(found, p[0])
        if len(p) == 1:
            if method == "POST":
                path = resource["path"].rstrip("/") + "/" + body["pathPart"]
                if any(r["path"] == path for r in found.values()):
                    raise Refused(409, "ConflictException", "Another resource with the same parent already has this name")
                item = {"id": new_id(6), "parentId": p[0], "pathPart": body["pathPart"], "path": path}
                found[item["id"]] = item
                return item
            return resource
        methods = resource.setdefault("resourceMethods", {})
        verb, rest = p[2], p[3:]
        if not rest:
            if method == "PUT":
                if verb in methods:
                    raise Refused(409, "ConflictException", "Method already exists for this resource")
                if body["authorizationType"] in ("CUSTOM", "COGNITO_USER_POOLS"):
                    self.find(api["authorizers"], body.get("authorizerId"))
                methods[verb] = {"httpMethod": verb, "apiKeyRequired": False, **body}
                return methods[verb]
            item = self.find(methods, verb)
            if method == "PATCH":
                patch("method", item, body)
                if item["authorizationType"] in ("CUSTOM", "COGNITO_USER_POOLS"):
                    self.find(api["authorizers"], item.get("authorizerId"))
                if item.get("requestValidatorId"):
                    self.find(api["requestvalidators"], item["requestValidatorId"])
                for model in (item.get("requestModels") or {}).values():
                    self.find(api["models"], model)
            if method == "DELETE":
                del methods[verb]
                return None
            if method == "POST":
                return self.try_method(api, resource, item, body)
            return item
        item = self.find(methods, verb)
        if rest[0] == "responses":
            item.setdefault("methodResponses", {})[rest[1]] = {"statusCode": rest[1], **body}
            return item["methodResponses"][rest[1]]
        if len(rest) == 1:
            if method == "PUT":
                if body["type"] in ("AWS", "AWS_PROXY") and not re.match(r"arn:aws:apigateway:[a-z0-9-]+:\w+:(path|action)/", body.get("uri", "")):
                    raise Refused(400, "BadRequestException", "Invalid ARN specified in the request")
                if body["type"] != "MOCK" and not body.get("httpMethod"):
                    raise Refused(400, "BadRequestException", "Enumeration value for HttpMethod must be non-empty")
                item["methodIntegration"] = {"passthroughBehavior": "WHEN_NO_MATCH", "timeoutInMillis": 29000, **body}
            if method == "PATCH":
                patch("integration", item["methodIntegration"], body)
            return item["methodIntegration"]
        response = {"statusCode": rest[2], **body}
        declared = self.find(item.get("methodResponses", {}), rest[2]).get("responseParameters") or {}
        for name in body.get("responseParameters") or {}:
            if name not in declared:
                raise Refused(400, "BadRequestException", f"Invalid mapping expression specified: no {name} in the method response")
        self.find(item, "methodIntegration").setdefault("integrationResponses", {})[rest[2]] = response
        return response

    def deploy(self, api, body):
        methods = [m for r in api["resources"].values() for m in r.get("resourceMethods", {}).values()]
        if not methods or any("methodIntegration" not in m for m in methods):
            raise Refused(400, "BadRequestException", "No integration defined for method")
        deployment = {"id": new_id(6), "createdDate": int(time.time())}
        kept = ("resources", "models", "requestvalidators", "authorizers", "gatewayresponses", "policy")
        api["deployments"][deployment["id"]] = copy.deepcopy({k: api[k] for k in kept})
        if name := body.get("stageName"):
            canary = body.get("canarySettings")
            if canary:
                self.find(api["stages"], name)["canarySettings"] = {**canary, "deploymentId": deployment["id"]}
            else:
                stage = api["stages"].setdefault(name, {"stageName": name, "variables": {}})
                stage["deploymentId"] = deployment["id"]
                stage["variables"].update(body.get("variables") or {})
        return deployment

    def try_method(self, api, resource, item, body):
        """test-invoke-method, which works on the settings that aren't deployed yet."""
        request = {"method": item["httpMethod"], "path": body.get("pathWithQueryString") or resource["path"], "headers": body.get("headers") or {},
                   "body": body.get("body"), "id": str(uuid.uuid4()), "signed": False}
        stage = {"stageName": "test-invoke-stage", "variables": body.get("stageVariables") or {}}
        params = self.match(resource["path"], request["path"].split("?")[0]) or {}
        log = []
        status, headers, text = self.integrate(api, api, stage, resource, item, request, params, None, log)
        lines = [f"Execution log for request {request['id']}", f"Starting execution for request: {request['id']}", *log, f"Method completed with status: {status}"]
        return {"status": status, "body": text, "headers": headers, "log": "\n".join(lines), "latency": 5}

    # ---------- Requests: what a client gets back ----------

    @staticmethod
    def match(template, path):
        pattern = re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>[^/]+)", re.escape(template))
        found = re.fullmatch(pattern, path)
        return found.groupdict() if found else None

    def request(self, api_id, path, method, headers, query, body):
        request = {"method": method, "headers": headers, "body": body, "query": query, "id": str(uuid.uuid4()),
                   "signed": headers.get("authorization", "").startswith("AWS4-HMAC-SHA256")}
        if api_id in self.http:
            return self.http_request(self.http[api_id], path, request)
        name, _, rest = path.strip("/").partition("/")
        api = self.rest.get(api_id)
        stage = api and api["stages"].get(name)
        if not stage:
            return 403, {}, '{"message":"Forbidden"}'
        stage = copy.deepcopy(stage)
        canary = stage.get("canarySettings")
        if canary and random.random() * 100 < float(canary["percentTraffic"]):
            stage["deploymentId"] = canary["deploymentId"]
            stage["variables"].update(canary.get("stageVariableOverrides") or {})
        live = api["deployments"][stage["deploymentId"]]
        request["path"] = "/" + rest
        started, info = time.time(), {}
        # AWS WAF comes before every authoriser.
        if lab_waf.blocks(ACCOUNT, "ap-southeast-1", f"arn:aws:apigateway:ap-southeast-1::/restapis/{api_id}/stages/{name}", IP, [*query.values(), body]):
            return self.refuse(live, request, "WAF_FILTERED", 403, "Forbidden", info)
        status, out, text = self.answer(api, live, stage, request, info)
        if settings := stage.get("accessLogSettings"):
            self.access_log(settings, request, info, status, int((time.time() - started) * 1000))
        return status, out, text

    def refuse(self, live, request, kind, status, message, info):
        """A gateway response. A custom one replaces the default completely, headers included."""
        info["error"] = message
        chosen = live["gatewayresponses"].get(kind) or live["gatewayresponses"].get(f"DEFAULT_{status // 100}XX") or {}
        headers = {k.split("header.")[1]: v.strip("'") for k, v in (chosen.get("responseParameters") or {}).items()}
        text = (chosen.get("responseTemplates") or {}).get("application/json", '{"message":$context.error.messageString}')
        for name, value in {"error.messageString": json.dumps(message), "error.message": message, "requestId": request["id"]}.items():
            text = text.replace("$context." + name, value)
        return int(chosen.get("statusCode") or status), {"Content-Type": "application/json", **headers}, text

    def answer(self, api, live, stage, request, info):
        verb, path = request["method"], request["path"]
        # A fixed path wins over one with a parameter.
        for resource in sorted(live["resources"].values(), key=lambda r: r["path"].count("{")):
            params = self.match(resource["path"], path)
            if params is not None and verb in resource.get("resourceMethods", {}):
                break
        else:
            return self.refuse(live, request, "MISSING_AUTHENTICATION_TOKEN", 403, "Missing Authentication Token", info)
        info["resourcePath"] = resource["path"]
        item = resource["resourceMethods"][verb]
        arn = f"arn:aws:execute-api:ap-southeast-1:{ACCOUNT}:{api['id']}/{stage['stageName']}/{verb}{path}"
        allowed = not live["policy"]
        for rule in json.loads(live["policy"] or '{"Statement": []}')["Statement"]:
            tests = {"IpAddress": lambda ip: ip.split("/")[0] == IP, "NotIpAddress": lambda ip: ip.split("/")[0] != IP}
            if all(tests[name](value["aws:SourceIp"]) for name, value in rule.get("Condition", {}).items()):
                if rule["Effect"] == "Deny":
                    return self.refuse(live, request, "ACCESS_DENIED", 403, "User: anonymous is not authorized to perform: execute-api:Invoke with an explicit deny", info)
                allowed = True
        context = None
        if item["authorizationType"] == "AWS_IAM" and not request["signed"]:
            return self.refuse(live, request, "MISSING_AUTHENTICATION_TOKEN", 403, "Missing Authentication Token", info)
        if item["authorizationType"] == "AWS_IAM" and (reason := self.check_signer(request, arn)):
            return self.refuse(live, request, "ACCESS_DENIED", 403, reason, info)
        if item["authorizationType"] == "COGNITO_USER_POOLS":
            context = self.check_token(live["authorizers"][item["authorizerId"]], item, request)
            if not context:
                return self.refuse(live, request, "UNAUTHORIZED", 401, "Unauthorized", info)
        if item["authorizationType"] == "NONE" and not allowed:
            return self.refuse(live, request, "ACCESS_DENIED", 403, "User: anonymous is not authorized to perform: execute-api:Invoke", info)
        if item["authorizationType"] == "CUSTOM":
            context = self.authorise(api, live, stage, resource, item, request, params, arn)
            if isinstance(context, tuple):
                return self.refuse(live, request, *context, info)
        if str(item.get("apiKeyRequired")) == "True":
            key = next((k for k in self.keys.values() if k["value"] == request["headers"].get("x-api-key") and k["enabled"]), None)
            plan = key and next((q for q in self.plans.values() if key["id"] in q["keys"]
                                 and {"apiId": api["id"], "stage": stage["stageName"]} in q.get("apiStages", [])), None)
            if not plan:
                return self.refuse(live, request, "INVALID_API_KEY", 403, "Forbidden", info)
            used = plan["used"][key["id"]] = plan["used"].get(key["id"], 0) + 1
            if used > int(plan.get("quota", {}).get("limit", 1e9)):
                return self.refuse(live, request, "QUOTA_EXCEEDED", 429, "Limit Exceeded", info)
        validator = live["requestvalidators"].get(item.get("requestValidatorId"), {})
        model = (item.get("requestModels") or {}).get(request["headers"].get("content-type", "application/json"))
        if validator.get("validateRequestBody") and model:
            try:
                jsonschema.validate(json.loads(request["body"] or ""), json.loads(live["models"][model]["schema"]), jsonschema.Draft4Validator)
            except (ValueError, jsonschema.ValidationError):
                return self.refuse(live, request, "BAD_REQUEST_BODY", 400, "Invalid request body", info)
        log = []
        status, headers, text = self.integrate(api, live, stage, resource, item, request, params, context, log)
        info["integrationLatency"] = "3"
        if headers is None:
            kind, message = text
            return self.refuse(live, request, kind, status, message, info)
        return status, headers, text

    def event(self, api, stage, resource_path, request, params, context, variables):
        return {"resource": resource_path, "path": request["path"], "httpMethod": request["method"], "headers": dict(request["headers"]),
                "multiValueHeaders": {k: [v] for k, v in request["headers"].items()}, "queryStringParameters": dict(request.get("query") or {}) or None,
                "pathParameters": params or None, "stageVariables": variables or None, "body": request["body"] or None, "isBase64Encoded": False,
                "requestContext": {"requestId": request["id"], "stage": stage, "resourcePath": resource_path, "httpMethod": request["method"],
                                   "apiId": api["id"], "accountId": ACCOUNT, "identity": {"sourceIp": IP, "userArn": request.get("userArn")}, **({"authorizer": context} if context else {})}}

    def check_signer(self, request, arn):
        """May these AWS credentials call the API? Returns the reason if not. Keys that aren't a role's session belong to the administrator."""
        session = lab_iam.find_session(re.search(r"Credential=([^/]+)/", request["headers"]["authorization"])[1])
        if not session:
            request["userArn"] = f"arn:aws:iam::{ACCOUNT}:user/admin"
            return None
        request["userArn"] = session.arn
        backend, role = lab_iam.role_of(session)
        reason = lab_iam.decide(backend, role, "execute-api:Invoke", arn, lab_iam.context_of(session, role))
        return reason and f"User: {session.arn} is not authorized to perform: execute-api:Invoke on resource: {arn} {reason}"

    def check_token(self, chosen, item, request):
        """A Cognito user pool authoriser: an ID token, or an access token if the method asks for scopes."""
        token = request["headers"].get(chosen["identitySource"].split("header.")[1].lower(), "").removeprefix("Bearer ")
        pools = [f"https://cognito-idp.{arn.split(':')[3]}.amazonaws.com/{arn.split('/')[1]}" for arn in chosen["providerARNs"]]
        claims = next(filter(None, (lab_cognito.claims_of(token, issuer) for issuer in pools)), None)
        scopes = item.get("authorizationScopes")
        if not claims or claims["token_use"] != ("access" if scopes else "id"):
            return None
        if scopes and not set(scopes) & set(claims.get("scope", "").split()):
            return None
        return {"claims": {k: ",".join(v) if isinstance(v, list) else str(v) for k, v in claims.items()}}

    def may_invoke(self, arn, source):
        """Does the function's resource-based policy let this API call it?"""
        name, _, qualifier = arn.partition(":function:")[2].partition(":")
        try:
            text = self.client("lambda").get_policy(FunctionName=name, **({"Qualifier": qualifier} if qualifier else {}))["Policy"]
        except Exception:
            return False
        for rule in json.loads(text)["Statement"]:
            wanted = rule.get("Condition", {}).get("ArnLike", {}).get("AWS:SourceArn", "*")
            exact = not qualifier or rule["Resource"].endswith(f":{qualifier}")
            if exact and re.fullmatch(re.escape(wanted).replace(r"\*", ".*"), source):
                return rule["Principal"] == {"Service": "apigateway.amazonaws.com"} or "apigateway" in str(rule["Principal"])
        return False

    def invoke(self, arn, event):
        name, _, qualifier = arn.partition(":function:")[2].partition(":")
        reply = self.client("lambda").invoke(FunctionName=name, Payload=json.dumps(event), **({"Qualifier": qualifier} if qualifier else {}))
        return json.loads(reply["Payload"].read() or "null"), "FunctionError" in reply

    def authorise(self, api, live, stage, resource, item, request, params, arn):
        chosen = live["authorizers"][item["authorizerId"]]
        header = chosen["identitySource"].split("header.")[1].lower()
        value = request["headers"].get(header)
        if not value:
            return "UNAUTHORIZED", 401, "Unauthorized"
        key = (api["id"], stage["stageName"], chosen["id"], value)
        if key not in self.cache:
            function = re.search(r"functions/(.+)/invocations", chosen["authorizerUri"])[1]
            if not self.may_invoke(function, f"arn:aws:execute-api:ap-southeast-1:{ACCOUNT}:{api['id']}/authorizers/{chosen['id']}"):
                return "AUTHORIZER_CONFIGURATION_ERROR", 500, "Internal server error"
            event = {**self.event(api, stage["stageName"], resource["path"], request, params, None, stage["variables"]), "type": "REQUEST", "methodArn": arn}
            reply, failed = self.invoke(function, event)
            if failed:
                return ("UNAUTHORIZED", 401, "Unauthorized") if reply.get("errorMessage") == "Unauthorized" else ("AUTHORIZER_FAILURE", 500, "Internal server error")
            self.cache[key] = reply
        reply = self.cache[key]
        for rule in reply["policyDocument"]["Statement"]:
            covers = re.fullmatch(re.escape(rule["Resource"]).replace(r"\*", ".*"), arn)
            if covers and rule["Effect"] == "Allow" and rule["Action"] == "execute-api:Invoke":
                return {"principalId": reply["principalId"], **reply.get("context", {})}
            if covers:
                return "ACCESS_DENIED", 403, "User is not authorized to access this resource with an explicit deny"
        return "ACCESS_DENIED", 403, "User is not authorized to access this resource"

    def integrate(self, api, live, stage, resource, item, request, params, context, log):
        """Returns status, headers and body, or status, None and (type, message) for a gateway error."""
        how = item["methodIntegration"]
        uri = re.sub(r"\$\{stageVariables\.(\w+)\}", lambda m: stage["variables"].get(m[1], ""), how.get("uri") or "")
        if how["type"] == "AWS_PROXY":
            function = re.search(r"functions/(.+)/invocations", uri)[1].rstrip(":")
            source = f"arn:aws:execute-api:ap-southeast-1:{ACCOUNT}:{api['id']}/{stage['stageName']}/{request['method']}{resource['path']}"
            if not self.may_invoke(function, source):
                log.append("Execution failed due to configuration error: Invalid permissions on Lambda function")
                return 500, None, ("API_CONFIGURATION_ERROR", "Internal server error")
            reply, failed = self.invoke(function, self.event(api, stage["stageName"], resource["path"], request, params, context, stage["variables"]))
            if failed or not isinstance(reply, dict) or "statusCode" not in reply or not isinstance(reply.get("body", ""), str):
                log.append("Execution failed due to configuration error: Malformed Lambda proxy response")
                return 502, None, ("DEFAULT_5XX", "Internal server error")
            return int(reply["statusCode"]), reply.get("headers") or {}, reply.get("body", "")
        template = (how.get("requestTemplates") or {}).get(request["headers"].get("content-type", "application/json"))
        if template is None and how["passthroughBehavior"] == "NEVER":
            return 415, None, ("UNSUPPORTED_MEDIA_TYPE", "Unsupported Media Type")
        if how["type"] == "MOCK":
            backend = str(json.loads(template)["statusCode"])
        else:
            backend = self.call_sqs(how, uri, template, request)
        for response in sorted(how.get("integrationResponses", {}).values(), key=lambda r: not r.get("selectionPattern")):
            if not response.get("selectionPattern") or re.fullmatch(response["selectionPattern"], backend):
                text = (response.get("responseTemplates") or {}).get("application/json", "")
                headers = {k.split("header.")[1]: v.strip("'") for k, v in (response.get("responseParameters") or {}).items()}
                return int(response["statusCode"]), {"Content-Type": "application/json", **headers}, text.replace("$context.requestId", request["id"])
        return 500, None, ("API_CONFIGURATION_ERROR", "Internal server error")

    def call_sqs(self, how, uri, template, request):
        found = re.fullmatch(r"arn:aws:apigateway:[\w-]+:sqs:path/(\d+)/([\w-]+)", uri)
        role = self.client("iam").get_role(RoleName=how["credentials"].split("/")[-1])["Role"]
        if "apigateway.amazonaws.com" not in json.dumps(role["AssumeRolePolicyDocument"]):
            return "403"
        if how.get("requestParameters", {}).get("integration.request.header.Content-Type") != "'application/x-www-form-urlencoded'":
            return "400"
        form = urllib.parse.parse_qs(template.replace("$util.urlEncode($input.body)", urllib.parse.quote_plus(request["body"] or "")))
        if form.get("Action") != ["SendMessage"]:
            return "400"
        try:
            sqs = self.client("sqs")
            sqs.send_message(QueueUrl=sqs.get_queue_url(QueueName=found[2])["QueueUrl"], MessageBody=form["MessageBody"][0])
        except Exception as error:
            print("sqs integration:", error, flush=True)
            return "400"
        return "200"

    def access_log(self, settings, request, info, status, latency):
        values = {"requestId": request["id"], "httpMethod": request["method"], "resourcePath": info.get("resourcePath", "-"), "status": status,
                  "responseLatency": latency, "integrationLatency": info.get("integrationLatency", "-"), "error.message": info.get("error", "-"),
                  "identity.sourceIp": IP, "requestTime": datetime.datetime.now().isoformat()}
        line = re.sub(r"\$context\.([a-zA-Z]+(?:\.[a-zA-Z]+)?)", lambda m: str(values.get(m[1], "-")), settings["format"])
        logs, group = self.client("logs"), settings["destinationArn"].split(":log-group:")[1]
        print("access log>", line, flush=True)
        json.loads(line)
        stream = hashlib.md5(line.encode()).hexdigest()
        logs.create_log_stream(logGroupName=group, logStreamName=stream)
        logs.put_log_events(logGroupName=group, logStreamName=stream, logEvents=[{"timestamp": int(time.time() * 1000), "message": line}])

    # ---------- HTTP APIs ----------

    def http_settings(self, method, p, body):
        if not p:
            if method == "POST":
                api = {"apiId": new_id(), "apiEndpoint": "", "routes": {}, "integrations": {}, "stages": {}, "authorizers": {}, **body}
                api["id"] = api["apiId"]
                api["apiEndpoint"] = f"https://{api['id']}.execute-api.ap-southeast-1.amazonaws.com"
                self.http[api["id"]] = api
                return {k: v for k, v in api.items() if k not in ("routes", "integrations", "stages", "authorizers", "id")}
            return {"items": [{"apiId": a["id"], "name": a["name"]} for a in self.http.values()]}
        api = self.find(self.http, p[0])
        if len(p) == 1:
            del self.http[p[0]]
            return None
        key = {"routes": "routeId", "integrations": "integrationId", "stages": "stageName", "authorizers": "authorizerId"}[p[1]]
        if len(p) == 2 and method == "GET":
            return {"items": list(api[p[1]].values())}
        if len(p) == 3:
            item = self.find(api[p[1]], p[2])
            if method == "DELETE":
                del api[p[1]][p[2]]
                return None
            item.update(body)
            return item
        if p[1] == "integrations" and not body.get("payloadFormatVersion"):
            raise Refused(400, "BadRequestException", "PayloadFormatVersion is a required parameter for the specified integration type.")
        item = {key: new_id(7), **body}
        api[p[1]][item[key]] = item
        return item

    def http_request(self, api, path, request):
        if not any(s.get("autoDeploy") and s["stageName"] == "$default" for s in api["stages"].values()):
            return 404, {}, '{"message":"Not Found"}'
        request["path"], origin = path, request["headers"].get("origin")
        cors = {}
        if origin in api.get("corsConfiguration", {}).get("allowOrigins", []):
            cors = {"access-control-allow-origin": origin}
        if request["method"] == "OPTIONS" and origin:
            return 204, cors, ""
        for route in api["routes"].values():
            verb, _, template = route["routeKey"].partition(" ")
            params = self.match(template, path)
            if verb == request["method"] and params is not None:
                break
        else:
            return 404, cors, '{"message":"Not Found"}'
        if route.get("authorizationType") == "AWS_IAM" and not request["signed"]:
            return 403, cors, '{"message":"Forbidden"}'
        claims = None
        if route.get("authorizationType") == "JWT":
            claims = lab_cognito.authorise(api["authorizers"][route["authorizerId"]], route, request["headers"])
            if isinstance(claims, int):
                return claims, cors, json.dumps({"message": {401: "Unauthorized", 403: "Forbidden"}[claims]})
        how = api["integrations"][route["target"].split("/")[1]]
        source = f"arn:aws:execute-api:ap-southeast-1:{ACCOUNT}:{api['id']}/$default/{verb}{template}"
        if not self.may_invoke(how["integrationUri"], source):
            return 500, cors, '{"message":"Internal Server Error"}'
        event = self.event(api, "$default", template, request, params, None, None)
        if how["payloadFormatVersion"] == "2.0":
            event = {"version": "2.0", "routeKey": route["routeKey"], "rawPath": path, "rawQueryString": urllib.parse.urlencode(request["query"] or {}),
                     "headers": dict(request["headers"]), "requestContext": {
                         "accountId": ACCOUNT, "apiId": api["id"], "requestId": request["id"], "routeKey": route["routeKey"], "stage": "$default",
                         "http": {"method": verb, "path": path, "protocol": "HTTP/1.1", "sourceIp": IP, "userAgent": "lab"},
                         **({"authorizer": {"jwt": {"claims": claims, "scopes": route.get("authorizationScopes")}}} if claims else {})},
                     "isBase64Encoded": False, **({"body": request["body"]} if request["body"] else {}),
                     **({"pathParameters": params} if params else {}), **({"queryStringParameters": request["query"]} if request["query"] else {})}
        reply, failed = self.invoke(how["integrationUri"], event)
        if failed:
            return 500, cors, '{"message":"Internal Server Error"}'
        headers = {k: v for k, v in (reply.get("headers") or {}).items() if not k.lower().startswith("access-control") or not api.get("corsConfiguration")}
        return int(reply["statusCode"]), {**headers, **cors}, reply.get("body", "")

    # ---------- Web server ----------

    def wrap(self, app):
        """Answer API Gateway's calls and the lab's requests. Everything else goes to moto."""
        def handle(environ, start):
            path, method = environ["PATH_INFO"], environ["REQUEST_METHOD"]
            ours = re.match(r"/(restapis|apikeys|usageplans|account$|v2/apis|_lab/)", path)
            if not ours:
                if path.endswith("/invocations"):  # moto looks for "qualifier", but AWS clients send "Qualifier".
                    environ["QUERY_STRING"] = environ.get("QUERY_STRING", "").replace("Qualifier=", "qualifier=")
                return app(environ, start)
            body = environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH") or 0)).decode()
            query = dict(urllib.parse.parse_qsl(environ.get("QUERY_STRING", "")))
            try:
                if path.startswith("/_lab/"):
                    headers = {k[5:].lower().replace("_", "-"): v for k, v in environ.items() if k.startswith("HTTP_")}
                    if environ.get("CONTENT_TYPE"):
                        headers["content-type"] = environ["CONTENT_TYPE"]
                    _, _, api_id, rest = path.split("/", 3)
                    status, out, text = self.request(api_id, "/" + rest, method, headers, query, body)
                else:
                    raw = environ.get("REQUEST_URI") or environ.get("RAW_URI") or path
                    reply = self.settings(method, raw.split("?")[0], json.loads(body or "{}"), query)
                    status, out, text = (202 if reply is None else 200), {"Content-Type": "application/json"}, "" if reply is None else json.dumps(reply)
            except Refused as error:
                status, text = error.status, json.dumps({"message": error.message})
                out = {"Content-Type": "application/json", "x-amzn-ErrorType": error.code}
            data = text.encode()
            out = {k: str(v) for k, v in out.items() if k.lower() != "content-length"}
            start(f"{status} Lab", [*out.items(), ("Content-Length", str(len(data)))])
            return [data]
        return handle
