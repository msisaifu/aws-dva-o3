"""Amazon Cognito for study/lab.py. moto keeps users and signs real tokens. This adds what the labs need besides:
checking a token for an HTTP API, the pre sign-up trigger, and identity pools that hand out a role's credentials."""
import json
import time
import uuid

import lab_iam

SUB, AUD, AMR = (f"cognito-identity.amazonaws.com:{name}" for name in ("sub", "aud", "amr"))


def user_pools():
    from moto.cognitoidp.models import cognitoidp_backends
    return [pool for regions in list(cognitoidp_backends.values()) for backend in list(regions.values()) for pool in backend.user_pools.values()]


def claims_of(token, issuer):
    """The claims of a token that this issuer signed and that hasn't expired, or None."""
    from joserfc import jwt
    pool = next((p for p in user_pools() if issuer == f"https://cognito-idp.{p.region}.amazonaws.com/{p.id}"), None)
    try:
        claims = jwt.decode(token, pool.json_web_key).claims
    except Exception:
        return None
    return claims if claims["iss"] == issuer and claims["exp"] > time.time() else None


def authorise(authorizer, route, headers):
    """What a JWT authoriser does. Returns the claims, or the status of the refusal."""
    token = headers.get(authorizer["identitySource"][0].split("header.")[1].lower(), "").removeprefix("Bearer ")
    settings = authorizer["jwtConfiguration"]
    claims = claims_of(token, settings["issuer"])
    if claims is None or claims.get("aud", claims.get("client_id")) not in settings["audience"]:
        return 401
    scopes = route.get("authorizationScopes")
    if scopes and not set(scopes) & set(claims.get("scope", "").split()):
        return 403
    return {k: "[" + " ".join(v) + "]" if isinstance(v, list) else str(v) for k, v in claims.items()}


def install(gateway):
    from moto.cognitoidentity.models import cognitoidentity_backends
    from moto.cognitoidentity.responses import CognitoIdentityResponse
    from moto.cognitoidp.models import CognitoIdpUserPool, UserStatus
    from moto.cognitoidp.responses import CognitoIdpResponse
    from moto.core.exceptions import JsonRESTError
    from moto.core.responses import ActionResult, EmptyResult
    from moto.sts.models import sts_backends

    def trigger(pool, name, source, user, request, response):
        """Runs a Lambda trigger, if the pool has one and the function lets this pool call it."""
        arn = (pool.extended_config.get("LambdaConfig") or {}).get(name)
        if not arn:
            return response
        try:
            rules = json.loads(gateway.client("lambda").get_policy(FunctionName=arn)["Policy"])["Statement"]
        except Exception:
            rules = []
        allowed = any("cognito-idp.amazonaws.com" in str(rule["Principal"]) and lab_iam.like(
            rule.get("Condition", {}).get("ArnLike", {}).get("AWS:SourceArn", "*"), pool.arn) for rule in rules)
        if not allowed:
            raise JsonRESTError("UnexpectedLambdaException", f"{name} invocation failed due to error AccessDeniedException.")
        event = {"version": "1", "region": pool.region, "userPoolId": pool.id, "userName": user, "triggerSource": source,
                 "callerContext": {"awsSdkVersion": "lab", "clientId": request.pop("clientId")}, "request": request, "response": response}
        reply, failed = gateway.invoke(arn, event)
        if failed:
            raise JsonRESTError("UserLambdaValidationException", f"{name} failed with error {reply.get('errorMessage')}.")
        return reply["response"]

    change = CognitoIdpUserPool.update_extended_config

    def keep_fixed(self, settings):   # UsernameAttributes can't change after the pool is created.
        fixed = {k: v for k, v in getattr(self, "extended_config", {}).items() if k == "UsernameAttributes"}
        change(self, {**settings, **fixed})
    CognitoIdpUserPool.update_extended_config = keep_fixed

    sign_up = CognitoIdpResponse.sign_up

    def sign_up_checked(self):
        client = self._get_param("ClientId")
        pool = next((p for p in user_pools() if client in p.clients), None)
        name = self._get_param("Username")
        attributes = {a["Name"]: a["Value"] for a in self._get_param("UserAttributes", []) or []}
        if pool and "email" in (pool.extended_config.get("UsernameAttributes") or []):
            attributes["email"] = name
        answer = {"autoConfirmUser": False, "autoVerifyEmail": False, "autoVerifyPhone": False}
        if pool and not pool._get_user(name):
            answer = trigger(pool, "PreSignUp", "PreSignUp_SignUp", str(uuid.uuid4()),
                             {"clientId": client, "userAttributes": attributes, "validationData": None}, answer)
        reply = sign_up(self)
        if answer.get("autoConfirmUser"):
            pool._get_user(name).status = UserStatus.CONFIRMED
            reply.result["UserConfirmed"] = True
        return reply
    CognitoIdpResponse.sign_up = sign_up_checked

    def revoke_token(self):
        for pool in user_pools():
            found = pool.refresh_tokens.get(self._get_param("Token"))
            if found:
                pool.refresh_tokens[self._get_param("Token")] = None
                for token in [t for t in pool.access_tokens if claims_of(t, claims_of_issuer(pool))["origin_jti"] == found[2]]:
                    pool.access_tokens.pop(token)
        return EmptyResult()
    claims_of_issuer = lambda pool: f"https://cognito-idp.{pool.region}.amazonaws.com/{pool.id}"
    CognitoIdpResponse.revoke_token = revoke_token

    # ---------- Identity pools ----------
    roles, identities = {}, {}   # pool ID -> its roles; identity ID -> (pool ID, the user's token issuer and sub)

    def find_pool(self, pool_id):
        return cognitoidentity_backends[self.current_account][pool_id.split(":")[0]].identity_pools.get(pool_id)

    def login(self, pool):
        """Who is this? None for a guest."""
        logins = self._get_param("Logins") or {}
        if not logins:
            if not pool.allow_unauthenticated_identities:
                raise JsonRESTError("NotAuthorizedException", "Unauthenticated access is not supported for this identity pool.")
            return None
        provider, token = next(iter(logins.items()))
        claims = claims_of(token, "https://" + provider)
        trusted = [(p["ProviderName"], p["ClientId"]) for p in pool.cognito_identity_providers or []]
        if claims is None or claims["token_use"] != "id" or (provider, claims["aud"]) not in trusted:
            raise JsonRESTError("NotAuthorizedException", "Invalid login token.")
        return provider, claims["sub"]

    def get_id(self):
        pool_id = self._get_param("IdentityPoolId")
        user = login(self, find_pool(self, pool_id))
        known = next((i for i, owner in identities.items() if owner == (pool_id, user)), None) if user else None
        name = known or f"{pool_id.split(':')[0]}:{uuid.uuid4()}"
        identities[name] = (pool_id, user)
        return ActionResult({"IdentityId": name})

    def get_credentials_for_identity(self):
        name = self._get_param("IdentityId")
        pool_id, owner = identities[name]
        user = login(self, find_pool(self, pool_id))
        if user != owner:
            raise JsonRESTError("NotAuthorizedException", "Logins don't match. Please include at least one valid login for this identity or identity pool.")
        kind = "authenticated" if user else "unauthenticated"
        arn = roles.get(pool_id, {}).get(kind)
        if not arn:
            raise JsonRESTError("InvalidIdentityPoolConfigurationException", "Invalid identity pool configuration. Check assigned IAM roles for this pool.")
        session = sts_backends[self.current_account]["aws"].assume_role(pool_id.split(":")[0], "CognitoIdentityCredentials", arn, None, 3600, None)
        _, role = lab_iam.role_of(session)
        context = {AUD: pool_id, AMR: kind, SUB: name}
        trust = role.assume_role_policy_document
        rules = (json.loads(trust) if isinstance(trust, str) else trust)["Statement"]
        if not any(r["Effect"] == "Allow" and r["Principal"].get("Federated") == "cognito-identity.amazonaws.com" and lab_iam.applies(
                {k: v for k, v in r.items() if k != "Principal"}, "sts:AssumeRoleWithWebIdentity", "*", context) for r in lab_iam.as_list(rules)):
            raise JsonRESTError("InvalidIdentityPoolConfigurationException", "Invalid identity pool configuration. Check assigned IAM roles for this pool.")
        session.tags, session.context = {}, context
        return ActionResult({"IdentityId": name, "Credentials": {"AccessKeyId": session.access_key_id, "SecretKey": session.secret_access_key,
                                                                 "SessionToken": session.session_token, "Expiration": session.expiration}})

    def set_identity_pool_roles(self):
        roles[self._get_param("IdentityPoolId")] = self._get_param("Roles")
        return EmptyResult()

    def get_identity_pool_roles(self):
        return ActionResult({"IdentityPoolId": self._get_param("IdentityPoolId"), "Roles": roles.get(self._get_param("IdentityPoolId"), {})})
    for method in (get_id, get_credentials_for_identity, set_identity_pool_roles, get_identity_pool_roles):
        setattr(CognitoIdentityResponse, method.__name__, method)
