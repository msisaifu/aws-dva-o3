"""A small CloudFormation for study/lab.py: change sets that warn about replacement, updates that fail and roll back,
retained resources, exports, drift and the SAM transform. It creates the resources with ordinary API calls to the simulator.
Only the resource types that the labs use are here."""
import datetime
import json
import re
import threading
import uuid

import boto3
import yaml

ACCOUNT = "123456789012"
MAX_CONCURRENCY = 900   # an account's 1,000 minus the 100 that must stay free
REPLACE = {"AWS::DynamoDB::Table": ["KeySchema", "TableName"], "AWS::Lambda::Function": ["FunctionName", "PackageType"],
           "AWS::IAM::Role": ["RoleName", "Path"], "AWS::Logs::LogGroup": ["LogGroupName"], "AWS::S3::Bucket": ["BucketName"]}
stacks, change_sets, detections, port_number = {}, {}, {}, [0]
lock = threading.RLock()
now = lambda: datetime.datetime.now(datetime.timezone.utc)
short = lambda: uuid.uuid4().hex[:12].upper()


class Failed(Exception):
    pass


def client(service, region):
    return boto3.client(service, region_name=region, endpoint_url=f"http://localhost:{port_number[0]}",
                        aws_access_key_id="testing", aws_secret_access_key="testing", aws_session_token="testing")


def parse(text):
    from moto.cloudformation.utils import yaml_tag_constructor
    yaml.add_multi_constructor("", yaml_tag_constructor)
    return json.loads(json.dumps(yaml.load(text, Loader=yaml.Loader), default=str))


# ---------- Resource types ----------

def tags_of(p):
    return p.get("Tags") or []


class Role:
    def make(aws, name, p):
        iam, name = aws("iam"), p.get("RoleName") or name
        arn = iam.create_role(RoleName=name, AssumeRolePolicyDocument=json.dumps(p["AssumeRolePolicyDocument"]))["Role"]["Arn"]
        Role.change(aws, name, p, {})
        return name, {"Arn": arn}

    def change(aws, name, p, old):
        iam = aws("iam")
        for policy in iam.list_role_policies(RoleName=name)["PolicyNames"]:
            iam.delete_role_policy(RoleName=name, PolicyName=policy)
        for policy in iam.list_attached_role_policies(RoleName=name)["AttachedPolicies"]:
            iam.detach_role_policy(RoleName=name, PolicyArn=policy["PolicyArn"])
        for policy in p.get("Policies") or []:
            iam.put_role_policy(RoleName=name, PolicyName=policy["PolicyName"], PolicyDocument=json.dumps(policy["PolicyDocument"]))
        for arn in p.get("ManagedPolicyArns") or []:
            iam.attach_role_policy(RoleName=name, PolicyArn=arn)

    def drop(aws, name):
        Role.change(aws, name, {}, {})
        aws("iam").delete_role(RoleName=name)


class Function:
    KEYS = ("MemorySize", "Timeout", "Handler", "Runtime", "Description", "Environment", "Role")

    def check(p):
        if int(p.get("ReservedConcurrentExecutions") or 0) > MAX_CONCURRENCY:
            raise Failed("Resource handler returned message: \"Specified ReservedConcurrentExecutions for function decreases account's "
                         "UnreservedConcurrentExecution below its minimum value of [100]. (Service: Lambda, Status Code: 400)\"")

    def settings(p):
        s = {k: p[k] for k in Function.KEYS if k in p}
        for key in ("MemorySize", "Timeout"):
            if key in s:
                s[key] = int(s[key])
        if "Environment" in s:
            s["Environment"] = {"Variables": {k: str(v) for k, v in s["Environment"].get("Variables", {}).items()}}
        return s

    def make(aws, name, p):
        Function.check(p)
        name = p.get("FunctionName") or name
        made = aws("lambda").create_function(FunctionName=name, Code=p["Code"], Architectures=p.get("Architectures", ["x86_64"]), **Function.settings(p))
        return name, {"Arn": made["FunctionArn"]}

    def change(aws, name, p, old):
        if p["Code"] != old["Code"]:
            aws("lambda").update_function_code(FunctionName=name, **p["Code"])
        aws("lambda").update_function_configuration(FunctionName=name, **Function.settings(p))
        Function.check(p)

    def drop(aws, name):
        aws("lambda").delete_function(FunctionName=name)

    def real(aws, name):
        return aws("lambda").get_function_configuration(FunctionName=name)


class Version:
    def make(aws, name, p):
        made = aws("lambda").publish_version(FunctionName=p["FunctionName"])
        return made["FunctionArn"], {"Version": made["Version"]}

    def change(aws, name, p, old):
        pass

    def drop(aws, name):   # It goes away with its function.
        pass


class Alias:
    def settings(p):
        return {"FunctionName": p["FunctionName"], "Name": p["Name"], "FunctionVersion": str(p["FunctionVersion"])}

    def make(aws, name, p):
        return aws("lambda").create_alias(**Alias.settings(p))["AliasArn"], {}

    def change(aws, name, p, old):
        aws("lambda").update_alias(**Alias.settings(p))

    def drop(aws, name):
        function, alias = name.split(":")[-2:]
        aws("lambda").delete_alias(FunctionName=function, Name=alias)


class Table:
    def make(aws, name, p):
        name = p.get("TableName") or name
        made = aws("dynamodb").create_table(TableName=name, **{k: p[k] for k in ("AttributeDefinitions", "KeySchema", "BillingMode", "ProvisionedThroughput") if k in p})
        return name, {"Arn": made["TableDescription"]["TableArn"]}

    def change(aws, name, p, old):
        pass

    def drop(aws, name):
        aws("dynamodb").delete_table(TableName=name)


class LogGroup:
    def make(aws, name, p):
        name = p.get("LogGroupName") or name
        aws("logs").create_log_group(logGroupName=name)
        LogGroup.change(aws, name, p, {})
        return name, {"Arn": f"arn:aws:logs:{aws.region}:{ACCOUNT}:log-group:{name}:*"}

    def change(aws, name, p, old):
        if p.get("RetentionInDays"):
            aws("logs").put_retention_policy(logGroupName=name, retentionInDays=int(p["RetentionInDays"]))

    def drop(aws, name):
        aws("logs").delete_log_group(logGroupName=name)


class Alarm:
    def make(aws, name, p):
        name = p.get("AlarmName") or name
        Alarm.change(aws, name, p, {})
        return name, {"Arn": f"arn:aws:cloudwatch:{aws.region}:{ACCOUNT}:alarm:{name}"}

    def change(aws, name, p, old):
        number = {k: (float(p[k]) if k == "Threshold" else int(p[k])) for k in ("Threshold", "Period", "EvaluationPeriods") if k in p}
        aws("cloudwatch").put_metric_alarm(**{**{k: v for k, v in p.items() if k != "AlarmName"}, **number, "AlarmName": name})

    def drop(aws, name):
        aws("cloudwatch").delete_alarms(AlarmNames=[name])


class Bucket:
    def make(aws, name, p):
        name = p.get("BucketName") or name.lower()
        aws("s3").create_bucket(Bucket=name, CreateBucketConfiguration={"LocationConstraint": aws.region})
        return name, {"Arn": f"arn:aws:s3:::{name}", "DomainName": f"{name}.s3.amazonaws.com"}

    def change(aws, name, p, old):
        pass

    def drop(aws, name):
        aws("s3").delete_bucket(Bucket=name)


class Nothing:
    """Accepted, but without an effect in the simulator."""
    def make(aws, name, p):
        return name, {}

    def change(aws, name, p, old):
        pass

    def drop(aws, name):
        pass


TYPES = {"AWS::IAM::Role": Role, "AWS::Lambda::Function": Function, "AWS::Lambda::Version": Version,
         "AWS::Lambda::Alias": Alias, "AWS::DynamoDB::Table": Table, "AWS::Logs::LogGroup": LogGroup,
         "AWS::CloudWatch::Alarm": Alarm, "AWS::S3::Bucket": Bucket, "AWS::S3::BucketPolicy": Nothing, "AWS::CDK::Metadata": Nothing}


# ---------- Values in templates ----------

class Values:
    def __init__(self, template, parameters, stack_name, stack_id, region, made=None):
        self.t, self.region, self.name, self.id, self.made, self.imports = template, region, stack_name, stack_id, made if made is not None else {}, set()
        self.p = {k: parameters.get(k, v.get("Default")) for k, v in (template.get("Parameters") or {}).items()}
        for key, value in self.p.items():
            if value is None:
                raise Failed(f"Parameters: [{key}] must have values")
            allowed = template["Parameters"][key].get("AllowedValues")
            if allowed and str(value) not in map(str, allowed):
                raise Failed(f"Parameter '{key}' must be one of AllowedValues")
        self.c = {k: bool(self(v)) for k, v in (template.get("Conditions") or {}).items()} if template.get("Conditions") else {}

    def ref(self, name):
        fixed = {"AWS::Region": self.region, "AWS::AccountId": ACCOUNT, "AWS::StackName": self.name, "AWS::StackId": self.id,
                 "AWS::Partition": "aws", "AWS::URLSuffix": "amazonaws.com", "AWS::NoValue": NotImplemented}
        if name in fixed:
            return fixed[name]
        if name in self.p:
            return str(self.p[name])
        return self.made[name]["id"] if name in self.made else f"<{name}>"

    def attribute(self, name, attribute):
        return self.made[name]["attributes"].get(attribute) if name in self.made else f"<{name}.{attribute}>"

    def __call__(self, v):
        if isinstance(v, list):
            return [x for x in map(self, v) if x is not NotImplemented]
        if not isinstance(v, dict):
            return v
        if len(v) != 1 or not (next(iter(v)).startswith("Fn::") or next(iter(v)) in ("Ref", "Condition")):
            return {k: x for k, x in ((k, self(x)) for k, x in v.items()) if x is not NotImplemented}
        (kind, a), = v.items()
        kind = kind.replace("Fn::", "")
        if kind == "Ref":
            return self.ref(a)
        if kind == "Condition":
            return self.c[a] if isinstance(a, str) and a in self.c else {"Condition": self(a)} if isinstance(a, dict) else bool(self(self.t["Conditions"][a]))
        if kind == "GetAtt":
            return self.attribute(*(a if isinstance(a, list) else a.split(".", 1)))
        if kind == "Sub":
            text, more = (a[0], self(a[1])) if isinstance(a, list) else (a, {})
            one = lambda m: str(more.get(m[1]) or (self.attribute(*m[1].split(".", 1)) if "." in m[1] else self.ref(m[1])))
            return re.sub(r"\$\{([\w:.]+)\}", one, text)
        if kind == "If":
            return self(a[1] if self.c.get(a[0], False) else a[2])
        if kind == "ImportValue":
            name = self(a)
            self.imports.add(name)
            found = [e for s in stacks.values() for e in s["exports"].items() if e[0] == name and s["region"] == self.region]
            if not found:
                raise Failed(f"No export named {name} found.")
            return found[0][1]
        a = self(a)
        return {"Equals": lambda: str(a[0]) == str(a[1]), "Not": lambda: not a[0], "And": lambda: all(a), "Or": lambda: any(a),
                "Join": lambda: a[0].join(map(str, a[1])), "Select": lambda: a[1][int(a[0])], "Split": lambda: a[1].split(a[0]),
                "FindInMap": lambda: self.t["Mappings"][a[0]][a[1]][a[2]]}[kind]()


def needs(value, names):
    """The resources that a part of a template mentions."""
    found = set()
    if isinstance(value, dict):
        for k, v in value.items():
            if k == "Ref" and v in names:
                found.add(v)
            elif k == "Fn::GetAtt":
                found.add(v[0] if isinstance(v, list) else v.split(".")[0])
            elif k == "Fn::Sub":
                found |= {m.split(".")[0] for m in re.findall(r"\$\{([\w.]+)\}", v if isinstance(v, str) else v[0])} & names
            elif k == "DependsOn":
                found |= {v} if isinstance(v, str) else set(v)
            found |= needs(v, names)
    elif isinstance(value, list):
        for v in value:
            found |= needs(v, names)
    return found


def in_order(resources):
    done, names = [], set(resources)
    while len(done) < len(resources):
        ready = [n for n, r in resources.items() if n not in done and needs(r, names) - {n} <= set(done)]
        if not ready:
            raise Failed("Circular dependency between resources: [" + ", ".join(sorted(names - set(done))) + "]")
        done += ready
    return done


def expand(template, parameters):
    if "Serverless" not in str(template.get("Transform")):
        return template
    from samtranslator.parser.parser import Parser
    from samtranslator.translator.translator import Translator
    from samtranslator.model.exceptions import InvalidDocumentException
    try:
        return Translator({}, Parser()).translate(json.loads(json.dumps(template)), parameters)
    except InvalidDocumentException as error:
        raise Failed("Transform AWS::Serverless-2016-10-31 failed with: " + "; ".join(e.message for e in error.causes))


# ---------- Stacks ----------

def event(stack, name, kind, status, reason=None, physical=None):
    stack["events"].insert(0, {"StackId": stack["id"], "EventId": str(uuid.uuid4()), "StackName": stack["name"], "LogicalResourceId": name,
                               "PhysicalResourceId": physical or "", "ResourceType": kind, "Timestamp": now(), "ResourceStatus": status,
                               **({"ResourceStatusReason": reason} if reason else {})})


def status(stack, value, reason=None):
    stack["status"], stack["reason"] = value, reason
    event(stack, stack["name"], "AWS::CloudFormation::Stack", value, reason, stack["id"])


class Aws:
    def __init__(self, region):
        self.region = region

    def __call__(self, service):
        return client(service, self.region)


def wanted(template, values):
    return {k: r for k, r in template["Resources"].items() if "Condition" not in r or values.c[r["Condition"]]}


def drifted(stack, name, made):
    """The properties of a real resource that no longer have the value from the template."""
    handler = TYPES[made["type"]]
    if not hasattr(handler, "real"):
        return {}
    real = handler.real(Aws(stack["region"]), made["id"])
    return {k: real[k] for k in ("MemorySize", "Timeout") if k in made["p"] and str(real[k]) != str(made["p"][k])}


def plan(stack, template, parameters, revert=False):
    """What a change set shows: every difference, and whether it replaces the resource."""
    values = Values(template, parameters, stack["name"], stack["id"], stack["region"], stack["made"])
    new, changes = wanted(template, values), []
    for name, r in new.items():
        old = stack["made"].get(name)
        entry = {"LogicalResourceId": name, "ResourceType": r["Type"], "Scope": [], "Details": []}
        if old is None:
            changes.append({"Type": "Resource", "ResourceChange": {**entry, "Action": "Add"}})
            continue
        after = values(r.get("Properties") or {})
        differ = sorted(k for k in {*after, *old["p"]} if after.get(k) != old["p"].get(k))
        if revert:
            differ = sorted({*differ, *drifted(stack, name, old)})
        if differ:
            swap = [k for k in differ if k in REPLACE.get(r["Type"], [])]
            details = [{"Target": {"Attribute": "Properties", "Name": k, "RequiresRecreation": ("Conditionally" if k in ("KeySchema", "AttributeDefinitions") else "Always") if k in swap else "Never"},
                        "Evaluation": "Static", "ChangeSource": "DirectModification"} for k in differ]
            changes.append({"Type": "Resource", "ResourceChange": {**entry, "Action": "Modify", "PhysicalResourceId": old["id"],
                            "Replacement": ("Conditional" if set(swap) <= {"KeySchema", "AttributeDefinitions"} else "True") if swap else "False", "Scope": ["Properties"], "Details": details}})
    for name, old in stack["made"].items():
        if name not in new:
            changes.append({"Type": "Resource", "ResourceChange": {"LogicalResourceId": name, "ResourceType": old["type"], "Action": "Remove",
                            "PhysicalResourceId": old["id"], "Scope": [], "Details": []}})
    return changes


def apply(stack, template, parameters, kind, revert=False):
    aws = Aws(stack["region"])
    status(stack, f"{kind}_IN_PROGRESS", "User Initiated")
    before, undo, leftovers, current = dict(stack["made"]), [], [], None
    try:
        values = Values(template, parameters, stack["name"], stack["id"], stack["region"], stack["made"])
        new = wanted(template, values)
        for name in in_order(new):
            r, old = new[name], stack["made"].get(name)
            current, handler = (name, r["Type"], kind if old else "CREATE", old), TYPES.get(r["Type"])
            if handler is None:
                raise Failed(f"The simulator doesn't know {r['Type']}")
            p = values(r.get("Properties") or {})
            swap = old and any(p.get(k) != old["p"].get(k) for k in REPLACE.get(r["Type"], []))
            if old and not swap:
                if p != old["p"] or revert and drifted(stack, name, old):
                    event(stack, name, r["Type"], "UPDATE_IN_PROGRESS", None, old["id"])
                    undo.append(lambda h=handler, o=old, q=p: h.change(aws, o["id"], o["p"], q))
                    handler.change(aws, old["id"], p, old["p"])
                    event(stack, name, r["Type"], "UPDATE_COMPLETE", None, old["id"])
                stack["made"][name] = {**old, "p": p, "json": r}
                continue
            event(stack, name, r["Type"], "CREATE_IN_PROGRESS" if not old else "UPDATE_IN_PROGRESS",
                  "Requested update requires the creation of a new physical resource; hence creating one." if old else None)
            physical, attributes = handler.make(aws, f"{stack['name']}-{name}-{short()}", p)
            undo.append(lambda h=handler, i=physical: h.drop(aws, i))
            stack["made"][name] = {"id": physical, "attributes": attributes, "p": p, "type": r["Type"], "json": r}
            event(stack, name, r["Type"], "CREATE_COMPLETE" if not old else "UPDATE_COMPLETE", None, physical)
            if old:
                leftovers.append((name, old, r.get("UpdateReplacePolicy")))
        current = None
        outputs = {k: o for k, o in (template.get("Outputs") or {}).items() if "Condition" not in o or values.c[o["Condition"]]}
        shown = [{"OutputKey": k, "OutputValue": str(values(o["Value"])), **({"Description": o["Description"]} if "Description" in o else {}),
                  **({"ExportName": values(o["Export"]["Name"])} if "Export" in o else {})} for k, o in outputs.items()]
        gone = {e for e in stack["exports"] if e not in {o.get("ExportName") for o in shown}}
        for export in gone:
            if users := imported_by(export, stack["region"]):
                raise Failed(f"Export {export} cannot be deleted as it is in use by {', '.join(users)}")
    except Exception as error:   # noqa: BLE001  every failure of a resource leads to a rollback
        reason = str(error)
        if current:
            event(stack, current[0], current[1], f"{current[2]}_FAILED", reason, current[3] and current[3]["id"])
        names = f"The following resource(s) failed to {kind.lower()}: [{current[0]}]. " if current else reason
        status(stack, "ROLLBACK_IN_PROGRESS" if kind == "CREATE" else "UPDATE_ROLLBACK_IN_PROGRESS", names)
        for step in reversed(undo):
            step()
        stack["made"].clear()
        stack["made"].update(before if kind == "UPDATE" else {})
        status(stack, "ROLLBACK_COMPLETE" if kind == "CREATE" else "UPDATE_ROLLBACK_COMPLETE")
        print(f"lab_cfn> {stack['name']} rolled back: {reason}", flush=True)
        return
    for name, old in [(n, m) for n, m in stack["made"].items() if n not in new]:
        del stack["made"][name]
        leftovers.append((name, old, old["json"].get("DeletionPolicy")))
    if kind == "UPDATE":
        status(stack, "UPDATE_COMPLETE_CLEANUP_IN_PROGRESS")
    for name, old, policy in leftovers:
        remove(stack, aws, name, old, policy)
    stack.update(template=template, parameters=values.p, outputs=shown, imports=values.imports, updated=now(),
                 exports={o["ExportName"]: o["OutputValue"] for o in shown if "ExportName" in o})
    status(stack, f"{kind}_COMPLETE")


def remove(stack, aws, name, old, policy):
    if str(policy).startswith("Retain"):
        event(stack, name, old["type"], "DELETE_SKIPPED", None, old["id"])
        return
    event(stack, name, old["type"], "DELETE_IN_PROGRESS", None, old["id"])
    TYPES[old["type"]].drop(aws, old["id"])
    event(stack, name, old["type"], "DELETE_COMPLETE", None, old["id"])


def imported_by(export, region):
    return [s["name"] for s in stacks.values() if s["region"] == region and export in s["imports"]]


# ---------- The API ----------

def install(port):
    port_number[0] = port
    from moto.cloudformation.exceptions import ValidationError
    from moto.cloudformation.responses import CloudFormationResponse as Api
    from moto.core.responses import ActionResult, EmptyResult
    from moto.s3.models import s3_backends

    def refuse(message):
        raise ValidationError(message=message)

    def find(api, name=None):
        name = name or api._get_param("StackName")
        for s in stacks.values():
            if name in (s["name"], s["id"]) and s["region"] == api.region:
                return s
        refuse(f"Stack with id {name} does not exist")

    def body(api):
        if url := api._get_param("TemplateURL"):
            bucket, key = re.search(r"https?://(?:s3[^/]*/([^/]+)|[^/]+?)/(.+)", url).groups()
            if "localhost" in url:
                bucket, key = url.split("/", 3)[3].split("/", 1)
            bucket = bucket or re.search(r"https?://([^.]+)\.s3", url)[1]
            return s3_backends[ACCOUNT]["aws"].get_object(bucket, key.split("?")[0]).value.decode()
        return api._get_param("TemplateBody")

    def create_change_set(api):
        name, kind = api._get_param("StackName"), api._get_param("ChangeSetType", "UPDATE")
        existing = next((s for s in stacks.values() if s["name"] == name and s["region"] == api.region), None)
        text = body(api) or (existing or {}).get("text")
        template = parse(text)
        given = {p["ParameterKey"]: existing["parameters"][p["ParameterKey"]] if p.get("UsePreviousValue") else p["ParameterValue"]
                 for p in api._get_param("Parameters", [])}
        if existing and existing["status"] == "ROLLBACK_COMPLETE":
            refuse(f"Stack:{existing['id']} is in ROLLBACK_COMPLETE state and can not be updated.")
        stack = existing
        if stack is None:
            if kind == "UPDATE":
                refuse(f"Stack [{name}] does not exist")
            stack = {"name": name, "region": api.region, "made": {}, "events": [], "exports": {}, "imports": set(), "outputs": [], "parameters": {},
                     "template": {}, "created": now(), "updated": None, "reason": None, "text": text,
                     "id": f"arn:aws:cloudformation:{api.region}:{ACCOUNT}:stack/{name}/{uuid.uuid4()}"}
            stacks[stack["id"]] = stack
            status(stack, "REVIEW_IN_PROGRESS", "User Initiated")
        stack["tags"] = {tag["Key"]: tag["Value"] for tag in api._get_param("Tags", [])} or stack.get("tags", {})
        label = api._get_param("ChangeSetName")
        made = {"id": f"arn:aws:cloudformation:{api.region}:{ACCOUNT}:changeSet/{label}/{uuid.uuid4()}", "name": label, "stack": stack,
                "kind": kind, "text": text, "given": given, "revert": api._get_param("DeploymentMode") == "REVERT_DRIFT", "status": "CREATE_COMPLETE", "reason": None, "changes": [], "created": now()}
        try:
            made["template"] = expand(template, given)
            made["changes"] = plan(stack, made["template"], given, made["revert"])
            old = [stack["template"].get(k) for k in ("Outputs",)]
            if kind == "UPDATE" and not made["changes"] and old == [made["template"].get("Outputs")]:
                raise Failed("The submitted information didn't contain changes. Submit different information to create a change set.")
        except Failed as error:
            made.update(status="FAILED", reason=str(error))
        change_sets[made["id"]] = made
        return ActionResult({"Id": made["id"], "StackId": stack["id"]})

    def chosen(api):
        name = api._get_param("ChangeSetName")
        for c in reversed(change_sets.values()):
            if name == c["id"] or name == c["name"] and api._get_param("StackName") in (c["stack"]["name"], c["stack"]["id"]):
                return c
        refuse(f"ChangeSet [{name}] does not exist")

    def describe_change_set(api):
        c = chosen(api)
        return ActionResult({"ChangeSetName": c["name"], "ChangeSetId": c["id"], "StackId": c["stack"]["id"], "StackName": c["stack"]["name"], "Parameters": {k: str(v) for k, v in c["given"].items()}, "Tags": {},
                             "CreationTime": c["created"], "Status": c["status"], "StatusReason": c["reason"], "Changes": c["changes"],
                             "ExecutionStatus": "AVAILABLE" if c["status"] == "CREATE_COMPLETE" else "UNAVAILABLE", "ChangeSetType": c["kind"]})

    def execute_change_set(api):
        c = chosen(api)
        with lock:
            c["stack"]["text"] = c["text"]
            apply(c["stack"], c["template"], c["given"], c["kind"], c["revert"])
        return EmptyResult()

    def delete_change_set(api):
        del change_sets[chosen(api)["id"]]
        return EmptyResult()

    def shown(s):
        return {"StackId": s["id"], "StackName": s["name"], "CreationTime": s["created"], "LastUpdatedTime": s["updated"], "StackStatus": s["status"],
                "StackStatusReason": s["reason"], "Outputs": s["outputs"], "Capabilities": ["CAPABILITY_IAM"], "DisableRollback": False, "EnableTerminationProtection": False, "Tags": s.get("tags", {}),
                "Parameters": {k: str(v) for k, v in s["parameters"].items()},
                "DriftInformation": {"StackDriftStatus": s.get("drift", "NOT_CHECKED")}}

    def describe_stacks(api):
        name = api._get_param("StackName")
        return ActionResult({"Stacks": [shown(find(api, name))] if name else [shown(s) for s in stacks.values() if s["region"] == api.region]})

    def list_stacks(api):
        return ActionResult({"StackSummaries": [shown(s) for s in stacks.values() if s["region"] == api.region]})

    def delete_stack(api):
        name = api._get_param("StackName")
        s = next((s for s in stacks.values() if name in (s["name"], s["id"]) and s["region"] == api.region), None)
        if s is None:
            return EmptyResult()
        for export in s["exports"]:
            if users := imported_by(export, api.region):
                status(s, "DELETE_FAILED", f"Delete canceled. Cannot delete export {export} as it is in use by {', '.join(users)}.")
                return EmptyResult()
        aws = Aws(api.region)
        for name in reversed(in_order({n: m["json"] for n, m in s["made"].items()})):
            remove(s, aws, name, s["made"][name], s["made"][name]["json"].get("DeletionPolicy"))
        del stacks[s["id"]]
        return EmptyResult()

    def resources(s):
        return [{"StackName": s["name"], "StackId": s["id"], "LogicalResourceId": n, "PhysicalResourceId": m["id"], "ResourceType": m["type"],
                 "Timestamp": now(), "LastUpdatedTimestamp": now(), "ResourceStatus": "CREATE_COMPLETE"} for n, m in s["made"].items()]

    def get_template_summary(api):
        t = parse(body(api) or find(api)["text"])
        return ActionResult({"Parameters": [{"ParameterKey": k, "ParameterType": p["Type"], **({"DefaultValue": str(p["Default"])} if "Default" in p else {})}
                                            for k, p in (t.get("Parameters") or {}).items()], "ResourceTypes": [r["Type"] for r in t["Resources"].values()]})

    def detect_stack_drift(api):
        s, key = find(api), str(uuid.uuid4())
        found = []
        for name, m in s["made"].items():
            differ = [{"PropertyPath": f"/{k}", "ExpectedValue": str(m["p"][k]), "ActualValue": str(v), "DifferenceType": "NOT_EQUAL"}
                      for k, v in drifted(s, name, m).items()]
            found.append({"StackId": s["id"], "LogicalResourceId": name, "PhysicalResourceId": m["id"], "ResourceType": m["type"], "Timestamp": now(),
                          "StackResourceDriftStatus": "MODIFIED" if differ else "IN_SYNC", "PropertyDifferences": differ})
        s["drifts"], s["drift"] = found, "DRIFTED" if any(f["PropertyDifferences"] for f in found) else "IN_SYNC"
        detections[key] = s
        return ActionResult({"StackDriftDetectionId": key})

    def describe_stack_drift_detection_status(api):
        s = detections[api._get_param("StackDriftDetectionId")]
        return ActionResult({"StackId": s["id"], "StackDriftDetectionId": api._get_param("StackDriftDetectionId"), "StackDriftStatus": s["drift"],
                             "DetectionStatus": "DETECTION_COMPLETE", "Timestamp": now(), "DriftedStackResourceCount": sum(bool(f["PropertyDifferences"]) for f in s["drifts"])})

    def describe_stack_resource_drifts(api):
        only = api._get_param("StackResourceDriftStatusFilters", [])
        return ActionResult({"StackResourceDrifts": [f for f in find(api).get("drifts", []) if not only or f["StackResourceDriftStatus"] in only]})

    def list_imports(api):
        name = api._get_param("ExportName")
        users = imported_by(name, api.region)
        return ActionResult({"Imports": users}) if users else refuse(f"Export '{name}' is not imported by any stack.")

    def validate_template(api):
        t = parse(body(api))
        return ActionResult({"Description": t.get("Description"), "Parameters": [{"ParameterKey": k, "NoEcho": False} for k in t.get("Parameters") or {}]})

    def describe_stack_resource(api):
        s, wanted_name = find(api), api._get_param("LogicalResourceId")
        for r in resources(s):
            if r["LogicalResourceId"] == wanted_name:
                return ActionResult({"StackResourceDetail": r})
        refuse(f"Resource {wanted_name} does not exist for stack {s['name']}")

    calls = {"describe_stack_resource": describe_stack_resource, "validate_template": validate_template, "create_change_set": create_change_set, "describe_change_set": describe_change_set, "execute_change_set": execute_change_set,
             "delete_change_set": delete_change_set, "describe_stacks": describe_stacks, "list_stacks": list_stacks, "delete_stack": delete_stack,
             "describe_stack_events": lambda api: ActionResult({"StackEvents": find(api)["events"]}),
             "describe_stack_resources": lambda api: ActionResult({"StackResources": resources(find(api))}),
             "list_stack_resources": lambda api: ActionResult({"StackResourceSummaries": resources(find(api))}),
             "get_template": lambda api: ActionResult({"TemplateBody": find(api)["text"], "StagesAvailable": ["Original"]}),
             "get_template_summary": get_template_summary, "detect_stack_drift": detect_stack_drift,
             "describe_stack_drift_detection_status": describe_stack_drift_detection_status, "list_imports": list_imports,
             "describe_stack_resource_drifts": describe_stack_resource_drifts,
             "list_exports": lambda api: ActionResult({"Exports": [{"ExportingStackId": s["id"], "Name": k, "Value": v} for s in stacks.values()
                                                                   if s["region"] == api.region for k, v in s["exports"].items()]})}
    for name, call in calls.items():
        setattr(Api, name, call)
    Api.RESPONSE_KEY_PATH_TO_TRANSFORMER["DescribeChangeSetOutput.Changes"] = lambda changes: changes
