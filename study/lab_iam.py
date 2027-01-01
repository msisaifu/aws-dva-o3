"""IAM for study/lab.py. moto accepts every request, so this checks requests made with a role's credentials:
explicit denies, identity policies, permissions boundaries, session policies, tags, conditions and trust policies.
The credentials that the lab's commands use stand for an administrator. Functions use their own role.
The resource is checked where RESOURCES knows how to find it, and the action everywhere."""
import base64
import fnmatch
import json
import re

NAMES = {"lambda:Invoke": "lambda:InvokeFunction", "s3:GetBucketCORS": "s3:GetBucketCors",
         "apigateway:PostToConnection": "execute-api:ManageConnections"}


def as_list(value):
    return value if isinstance(value, list) else [value]


def like(pattern, value):
    return fnmatch.fnmatchcase(value, re.sub(r"\[", "[[]", pattern))


def fill(text, context):
    return re.sub(r"\$\{([^}]+)\}", lambda m: str(context.get(m[1].lower(), "\0")), text)


def condition_met(operator, key, wanted, context):
    operator, optional = re.subn(r"IfExists$", "", operator)
    operator, every = re.subn(r"^ForAllValues:", "", operator)
    operator = re.sub(r"^ForAnyValue:", "", operator)
    found = context.get(key.lower())
    if operator == "Null":
        return (found is None) == (str(as_list(wanted)[0]).lower() == "true")
    if found is None:
        if key.lower().split(":")[0] not in ("aws", "sts", "iam", "kms", "dynamodb") and key.lower() != "s3:prefix":
            print(f"lab_iam> condition not checked: {operator} {key}", flush=True)
            return True
        return bool(optional or every or "Not" in operator)
    wanted = [fill(str(w), context) for w in as_list(wanted)]
    negative = "Not" in operator
    if operator.replace("Not", "") in ("StringLike", "ArnLike", "ArnEquals"):
        test = like
    elif operator == "StringEqualsIgnoreCase" or operator == "Bool":
        test = lambda w, f: w.lower() == f.lower()
    elif operator.startswith("Numeric"):
        test = {"NumericLessThan": lambda w, f: float(f) < float(w), "NumericLessThanEquals": lambda w, f: float(f) <= float(w),
                "NumericEquals": lambda w, f: float(f) == float(w)}[operator]
    else:
        test = lambda w, f: w == f
    results = [any(test(w, str(f)) for w in wanted) != negative for f in as_list(found)]
    return all(results) if every or negative else any(results)


def applies(statement, action, resource, context):
    def listed(key, value, change=lambda x: x):
        return any(like(change(fill(p, context)), change(value)) for p in as_list(statement[key]))
    lower = str.lower
    if "Action" in statement and not listed("Action", action, lower) or "NotAction" in statement and listed("NotAction", action, lower):
        return False
    if resource != "*":
        if "Resource" in statement and not listed("Resource", resource) or "NotResource" in statement and listed("NotResource", resource):
            return False
    return all(condition_met(op, key, wanted, context) for op, keys in statement.get("Condition", {}).items() for key, wanted in keys.items())


def effects(documents, action, resource, context):
    return {s["Effect"] for d in documents for s in as_list(d["Statement"]) if applies(s, action, resource, context)}


def documents_of(backend, role):
    """The role's inline and attached policies, and its boundary."""
    read = lambda text: json.loads(text) if isinstance(text, str) else text
    attached = lambda arn: read(backend.get_policy(arn).default_version.document if hasattr(backend.get_policy(arn), "default_version")
                                else next(v.document for v in backend.get_policy(arn).versions if v.is_default))
    policies = [read(text) for text in role.policies.values()] + [attached(arn) for arn in role.managed_policies]
    boundary = [attached(role.permissions_boundary_arn)] if role.permissions_boundary_arn else None
    return policies, boundary


def decide(backend, role, action, resource, context, session_policy=None):
    """Returns None when allowed, and otherwise the reason in the words that AWS uses."""
    policies, boundary = documents_of(backend, role)
    layers = [("identity-based", policies), ("permissions boundary", boundary), ("session", [json.loads(session_policy)] if session_policy else None)]
    results = [(name, effects(documents, action, resource, context)) for name, documents in layers if documents is not None]
    article = lambda name: ("an " if name[0] == "i" else "a ") + name + ("" if name.endswith("boundary") else " policy")
    for name, found in results:
        if "Deny" in found:
            return f"with an explicit deny in {article(name)}"
    for name, found in results:
        if "Allow" not in found:
            return f"because no {name}{'' if name.endswith('boundary') else ' policy'} allows the {action} action"
    return None


def find_session(key):
    from moto.sts.models import sts_backends
    for regions in list(sts_backends.values()):
        for backend in list(regions.values()):
            for session in backend.assumed_roles:
                if session.access_key_id == key:
                    return session
    return None


def secret_of(key):
    session = find_session(key)
    return session.secret_access_key if session else None


def credentials_for(role_arn, name):
    """Temporary credentials for a service that uses a role, such as Lambda. The trust policy must allow the service."""
    from moto.sts.models import sts_backends
    account = role_arn.split(":")[4]
    backend = sts_backends[account]["aws"]
    for session in backend.assumed_roles:
        if session.role_arn == role_arn and session.session_name == name and getattr(session, "service", False):
            return session
    session = backend.assume_role("ap-southeast-1", name, role_arn, None, 3600, None)
    session.service, session.tags = True, {}
    return session


def role_of(session):
    from moto.iam.models import iam_backends
    backend = iam_backends[session.account_id]["aws"]
    return backend, next((r for r in backend.roles.values() if r.arn == session.role_arn), None)


def context_of(session, role):
    tags = {t["Key"]: t["Value"] for t in as_list(role.tags if isinstance(role.tags, list) else list(role.tags.values()))} if role.tags else {}
    tags.update(getattr(session, "tags", {}) or {})
    return {**{f"aws:principaltag/{k}".lower(): v for k, v in tags.items()}, "aws:securetransport": "true",
            "aws:principalarn": role.arn, "aws:principalaccount": session.account_id, **getattr(session, "context", {})}


def body_of(response):
    try:
        return response.body if isinstance(response.body, dict) else json.loads(response.body or "{}")
    except (TypeError, ValueError):
        return {}


def transaction(response, account, region):
    """A transaction has no permission of its own: each item needs the permission for what it does."""
    for item in body_of(response).get("TransactItems", []):
        for kind, request in item.items():
            action = {"Put": "PutItem", "Update": "UpdateItem", "Delete": "DeleteItem", "Get": "GetItem", "ConditionCheck": "ConditionCheckItem"}[kind]
            yield f"dynamodb:{action}", f"arn:aws:dynamodb:{region}:{account}:table/{request['TableName'].split('/')[-1]}"


def resource_of(service, response, account, region):
    body = body_of(response)
    arn = lambda kind, name: name if str(name).startswith("arn:") else f"arn:aws:{service}:{region}:{account}:{kind}{name}"
    if service == "dynamodb" and "TableName" in body:
        return arn("table/", body["TableName"]) + (f"/index/{body['IndexName']}" if body.get("IndexName") else "")
    if service == "events" and body.get("Entries"):
        return arn("event-bus/", body["Entries"][0].get("EventBusName", "default"))
    if service == "states":
        return body.get("stateMachineArn") or body.get("executionArn") or "*"
    if service == "ssm" and "Name" in body:
        return arn("parameter/", body["Name"].lstrip("/"))
    if service == "ssm" and "Path" in body:
        return arn("parameter/", body["Path"].strip("/"))
    if service == "secretsmanager" and "SecretId" in body:
        from moto.secretsmanager.models import secretsmanager_backends
        secret = secretsmanager_backends[account][region].secrets.get(body["SecretId"])
        return secret.arn if secret else arn("secret:", body["SecretId"])
    if service == "codebuild" and "projectName" in body:
        return arn("project/", body["projectName"])
    if service == "cloudwatch" and response._get_iam_action() == "DescribeAlarms":
        return arn("alarm:", "any")
    if service == "sns":
        return response._get_param("TopicArn") or "*"
    if service == "lambda" and (found := re.search(r"/functions/([^/?]+)", response.uri or "")):
        return arn("function:", found[1].replace("%3A", ":"))
    return "*"


def leading_keys(body, account, region):
    """The partition keys that a request names, for dynamodb:LeadingKeys. A Scan names none."""
    from moto.dynamodb.models import dynamodb_backends
    table = dynamodb_backends[account][region].tables.get(str(body.get("TableName", "")).split("/")[-1])
    if table is None:
        return None
    values, found = body.get("ExpressionAttributeValues") or {}, []
    for item in (body.get("Key"), body.get("Item")):
        if item and table.hash_key_attr in item:
            found += item[table.hash_key_attr].values()
    if match := re.match(r"\s*\(?\s*(?:#?\w+)\s*=\s*(:\w+)", body.get("KeyConditionExpression") or ""):
        found += values.get(match[1], {}).values()
    return found or None


def find_key(account, region, name):
    """A KMS key from its ID, ARN or alias."""
    from moto.kms.models import kms_backends
    backend = kms_backends[account][region]
    try:
        return backend.keys.get(backend.any_id_to_key_id(name))
    except Exception:
        return None


def decide_key(backend, role, action, key, context, session_policy=None):
    """A key needs its own policy to allow the role, or to allow the account and leave the rest to IAM. A grant works too."""
    named = whole = False
    for s in as_list(json.loads(key.policy)["Statement"]):
        principals = as_list(s["Principal"].get("AWS", [])) if isinstance(s["Principal"], dict) else [s["Principal"]]
        mine, account = role.arn in principals or "*" in principals, any(p.endswith(":root") for p in principals)
        if (mine or account) and applies({k: v for k, v in s.items() if k != "Principal"}, action, key.arn, context):
            if s["Effect"] == "Deny":
                return "with an explicit deny in a resource-based policy"
            named, whole = named or mine, whole or account
    granted = any(g.grantee_principal == role.arn and action.split(":")[1] in g.operations for g in key.grants.values())
    if named or granted:
        return None
    if whole:
        return decide(backend, role, action, key.arn, context, session_policy)
    return f"because no resource-based policy allows the {action} action"


def keys_needed(response, action, resource, account, region):
    """The KMS permissions that a request needs besides its own: (action, key, service)."""
    body, name = body_of(response), None
    if action in ("s3:GetObject", "s3:PutObject"):
        from moto.s3.models import s3_backends
        bucket, _, path = resource.split(":::")[1].partition("/")
        store = s3_backends[account]["aws"]
        if action == "s3:GetObject":
            item = store.get_object(bucket, path)
            name = item.kms_key_id if item and item.encryption == "aws:kms" else None
        else:
            rule = ((store.get_bucket(bucket).encryption or {}).get("Rule") or {}).get("ApplyServerSideEncryptionByDefault", {})
            name = response.headers.get("x-amz-server-side-encryption-aws-kms-key-id") or rule.get("KMSMasterKeyID")
        wanted = ["kms:Decrypt" if action == "s3:GetObject" else "kms:GenerateDataKey"]
    elif action in ("secretsmanager:GetSecretValue", "secretsmanager:PutSecretValue"):
        from moto.secretsmanager.models import secretsmanager_backends
        secret = secretsmanager_backends[account][region].secrets.get(body["SecretId"])
        name = getattr(secret, "kms_key_id", None)
        wanted = ["kms:Decrypt"] + (["kms:GenerateDataKey"] if action.endswith("PutSecretValue") else [])
    elif action == "ssm:GetParameter" and body.get("WithDecryption"):
        from moto.ssm.models import ssm_backends
        name, wanted = getattr(ssm_backends[account][region].get_parameter(body["Name"]), "keyid", None), ["kms:Decrypt"]
    key = find_key(account, region, name) if name else None
    return [(k, key, action.split(":")[0]) for k in wanted] if key else []


def service_can(role_arn, action, resource):
    """For services that act with a role by themselves, such as Lambda reading a queue."""
    session = credentials_for(role_arn, "service")
    backend, role = role_of(session)
    return role is not None and decide(backend, role, action, resource, context_of(session, role)) is None


def install():
    from moto.core.authorization import ActionAuthenticatorMixin
    from moto.core.exceptions import AccessDeniedError, JsonRESTError
    from moto.core.responses import ActionResult
    from moto.iam.models import iam_backends
    from moto.iam.responses import IamResponse
    from moto.s3.exceptions import S3ClientError
    from moto.sts.exceptions import STSClientError, STSValidationError
    from moto.sts.responses import TokenResponse

    def refuse(response, service, message):
        if service == "s3":
            error = S3ClientError("AccessDenied", message)
        elif response.headers.get("X-Amz-Target") or service in ("lambda", "apigateway", "execute-api"):
            error = JsonRESTError("AccessDeniedException", message)
            error.code = 403 if service in ("lambda", "execute-api") else 400
        elif service == "sts":
            error = STSClientError("AccessDenied", message)
        else:
            error = AccessDeniedError(user_arn="", action="")
            error.description = error.description.replace("User:  is not authorized to perform: ", message)
        raise error

    def caller(response):
        scope = re.search(r"Credential=([^,\s]+)", response.headers.get("Authorization", "")) \
            or re.search(r"X-Amz-Credential=([^&]+)", response.uri or "")
        parts = scope[1].replace("%2F", "/").split("/") if scope else ["", "", "", ""]
        return find_session(parts[0]), parts

    def check(self, request_class, resource="*"):
        session, parts = caller(self)
        if session is None:
            return
        service, region = parts[3].replace("monitoring", "cloudwatch"), parts[2]
        action = f"{service}:{self._get_iam_action()}"
        action = NAMES.get(action, action)
        if action == "sts:GetCallerIdentity" or action == "sts:AssumeRole":
            return
        backend, role = role_of(session)
        if role is None:
            refuse(self, service, "The security token included in the request is invalid")
        if resource == "*":
            resource = resource_of(service, self, session.account_id, region)
        context = {**context_of(session, role), "aws:requestedregion": region}
        if action == "s3:ListBucket":
            context["s3:prefix"] = self.querystring.get("prefix", [""])[0]
        body = body_of(self)
        if service == "dynamodb":
            context["dynamodb:leadingkeys"] = leading_keys(body, session.account_id, region)
        if service == "kms":
            context.update({f"kms:encryptioncontext:{k}".lower(): v for k, v in (body.get("EncryptionContext") or {}).items()})
            name = body.get("KeyId") or (base64.b64decode(body["CiphertextBlob"])[:36].decode("ascii", "replace") if "CiphertextBlob" in body else None)
            key = find_key(session.account_id, region, name) if name else None
            if key:
                reason = decide_key(backend, role, action, key, context, session.policy)
                if reason:
                    message = f"User: {session.arn} is not authorized to perform: {action} on resource: {key.arn} {reason}"
                    print("lab_iam> " + message, flush=True)
                    refuse(self, service, message)
                return
        wanted = list(transaction(self, session.account_id, region)) if action.startswith("dynamodb:Transact") else [(action, resource)]
        for action, resource in wanted:
            reason = decide(backend, role, action, resource, context, session.policy)
            if not reason:
                continue
            message = f'User: {session.arn} is not authorized to perform: {action} on resource: "{resource}" {reason}'
            print("lab_iam> " + message, flush=True)
            refuse(self, service, message)
        for needed, key, via in keys_needed(self, action, resource, session.account_id, region):
            reason = decide_key(backend, role, needed, key, {**context, "kms:viaservice": f"{via}.{region}.amazonaws.com"}, session.policy)
            if reason:
                message = f"User: {session.arn} is not authorized to perform: {needed} on resource: {key.arn} {reason}"
                print("lab_iam> " + message, flush=True)
                refuse(self, service, message)
    ActionAuthenticatorMixin._authenticate_and_authorize_action = check

    assume = TokenResponse.assume_role

    def assume_checked(self):
        target, tags = self._get_param("RoleArn"), {t["Key"]: t["Value"] for t in self._get_param("Tags", []) or []}
        session, _ = caller(self)
        backend = iam_backends[target.split(":")[4]]["aws"]
        role = next((r for r in backend.roles.values() if r.arn == target), None)
        who = session.arn if session else f"arn:aws:iam::{self.current_account}:user/you"
        actions = ["sts:AssumeRole"] + (["sts:TagSession"] if tags else [])
        context = {**{f"aws:requesttag/{k}".lower(): v for k, v in tags.items()}, "aws:tagkeys": list(tags) or None,
                   "aws:principalarn": session.role_arn if session else who, "aws:principalaccount": self.current_account}
        if self._get_param("ExternalId"):
            context["sts:externalid"] = self._get_param("ExternalId")

        def trusted(action):
            direct = whole = False
            trust = role.assume_role_policy_document
            for s in as_list((json.loads(trust) if isinstance(trust, str) else trust)["Statement"]):
                principals = as_list(s.get("Principal", {}).get("AWS", [])) if isinstance(s.get("Principal"), dict) else [s.get("Principal")]
                named = session and session.role_arn in principals
                account = any(p in (self.current_account, f"arn:aws:iam::{self.current_account}:root") for p in principals)
                if (named or account) and applies({k: v for k, v in s.items() if k != "Principal"}, action, target, context):
                    if s["Effect"] == "Deny":
                        return False
                    direct, whole = direct or named, whole or account
            if direct or whole and not session:
                return True
            mine, own = role_of(session) if session else (None, None)
            return whole and decide(mine, own, action, target, {**context, **context_of(session, own)}, session.policy) is None
        for action in actions:
            if role is None or not trusted(action):
                refuse(self, "sts", f"User: {who} is not authorized to perform: {action} on resource: {target}")
        seconds = int(self._get_param("DurationSeconds") or 3600)
        if session and seconds > 3600:
            raise STSValidationError("The requested DurationSeconds exceeds the 1 hour session limit for roles assumed by role chaining")
        if seconds > int(role.max_session_duration or 3600):
            raise STSValidationError("The requested DurationSeconds exceeds the MaxSessionDuration set for this role.")
        reply = assume(self)
        reply.result["Credentials"].tags = tags
        return reply
    TokenResponse.assume_role = assume_checked

    def answers(self, evaluate):
        context = {"aws:securetransport": "true"}
        for entry in self._get_param("ContextEntries", []) or []:
            context[entry["ContextKeyName"].lower()] = entry["ContextKeyValues"]
        results = []
        for resource in self._get_param("ResourceArns", []) or ["*"]:
            for action in self._get_param("ActionNames", []):
                reason = evaluate(action, resource, context)
                results.append({"EvalActionName": action, "EvalResourceName": resource, "MatchedStatements": [], "MissingContextValues": [],
                                "EvalDecision": "allowed" if reason is None else "explicitDeny" if "explicit" in reason else "implicitDeny"})
        return ActionResult({"EvaluationResults": results, "IsTruncated": False})

    def simulate_principal_policy(self):
        role = next(r for r in self.backend.roles.values() if r.arn == self._get_param("PolicySourceArn"))
        return answers(self, lambda action, resource, context: decide(self.backend, role, action, resource, context))

    def simulate_custom_policy(self):
        documents = [json.loads(text) for text in self._get_param("PolicyInputList")]

        def evaluate(action, resource, context):
            found = effects(documents, action, resource, context)
            return "explicit" if "Deny" in found else None if "Allow" in found else "implicit"
        return answers(self, evaluate)
    IamResponse.simulate_principal_policy = simulate_principal_policy
    IamResponse.simulate_custom_policy = simulate_custom_policy
