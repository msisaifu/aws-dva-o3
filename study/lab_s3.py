"""Fills gaps in moto's S3 for study/lab.py: private buckets, presigned links and notification permissions."""
import datetime
import hashlib
import hmac
import json
import re
import urllib.parse

import lab_iam

SECRETS = {"testing": "testing", "x": "x"}   # the fake credentials of the commands and of the functions


def refused(start, status, code, message):
    body = f'<?xml version="1.0" encoding="UTF-8"?>\n<Error><Code>{code}</Code><Message>{message}</Message></Error>'.encode()
    start(status, [("Content-Type", "application/xml"), ("Content-Length", str(len(body)))])
    return [body]


def signature(environ, query):
    """Signature Version 4 for a link, calculated from the request that really arrived."""
    names = query["X-Amz-SignedHeaders"].split(";")
    header = lambda n: environ.get({"host": "HTTP_HOST", "content-type": "CONTENT_TYPE"}.get(n, "HTTP_" + n.upper().replace("-", "_")), "")
    quote = lambda value: urllib.parse.quote(value, safe="-_.~")
    raw = (environ.get("REQUEST_URI") or environ.get("RAW_URI")).split("?")[0]
    text = "&".join(f"{quote(k)}={quote(v)}" for k, v in sorted(query.items()) if k != "X-Amz-Signature")
    request = "\n".join([environ["REQUEST_METHOD"], raw, text, *(f"{n}:{header(n).strip()}" for n in names), "", ";".join(names), "UNSIGNED-PAYLOAD"])
    user, *scope = query["X-Amz-Credential"].split("/")
    to_sign = "\n".join(["AWS4-HMAC-SHA256", query["X-Amz-Date"], "/".join(scope), hashlib.sha256(request.encode()).hexdigest()])
    key = ("AWS4" + (SECRETS.get(user) or lab_iam.secret_of(user) or "")).encode()
    for part in [*scope, to_sign]:
        key = hmac.new(key, part.encode(), hashlib.sha256).digest()
    return key.hex()


def may_notify(body):
    from moto.awslambda.models import lambda_backends
    for arn in re.findall(r"arn:aws:lambda:[\w:-]+", body):
        region, account = arn.split(":")[3:5]
        policy = getattr(lambda_backends[account][region].get_function(arn), "policy", None)
        if not policy or "s3.amazonaws.com" not in str([vars(s) if hasattr(s, "__dict__") else s for s in policy.statements]):
            return False
    return True


def install():
    """moto ignores conditions in bucket policies. Here every request counts as HTTPS."""
    from moto.s3.models import FakeBucket
    original = FakeBucket.get_permission

    def get_permission(self, action, resource):
        policy = self.policy
        if policy:
            rules = json.loads(policy)
            rules["Statement"] = [s for s in rules["Statement"] if str(s.get("Condition", {}).get("Bool", {}).get("aws:SecureTransport")).lower() != "false"]
            self.policy = json.dumps(rules).encode()
        try:
            return original(self, action, resource)
        finally:
            self.policy = policy
    FakeBucket.get_permission = get_permission


def wrap(app):
    def handle(environ, start):
        host, path, method = environ.get("HTTP_HOST", ""), environ["PATH_INFO"], environ["REQUEST_METHOD"]
        if not re.match(r"[a-z0-9.-]+\.localhost:", host) or method == "OPTIONS" or environ.get("HTTP_AUTHORIZATION"):
            if method == "PUT" and environ.get("QUERY_STRING", "").startswith("notification"):
                import io
                body = environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH") or 0))
                if not may_notify(body.decode()):
                    return refused(start, "400 Bad Request", "InvalidArgument", "Unable to validate the following destination configurations")
                environ["wsgi.input"] = io.BytesIO(body)
            return app(environ, start)
        query = dict(urllib.parse.parse_qsl(environ.get("QUERY_STRING", ""), keep_blank_values=True))
        if "X-Amz-Signature" not in query:
            return refused(start, "403 Forbidden", "AccessDenied", "Access Denied")
        made = datetime.datetime.strptime(query["X-Amz-Date"], "%Y%m%dT%H%M%SZ").replace(tzinfo=datetime.timezone.utc)
        if datetime.datetime.now(datetime.timezone.utc) > made + datetime.timedelta(seconds=int(query["X-Amz-Expires"])):
            return refused(start, "403 Forbidden", "AccessDenied", "Request has expired")
        if signature(environ, query) != query["X-Amz-Signature"]:
            return refused(start, "403 Forbidden", "SignatureDoesNotMatch", "The request signature we calculated does not match the signature you provided.")
        return app(environ, start)
    return handle
