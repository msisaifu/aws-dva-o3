"""Networks for study/lab.py. A function in a VPC reaches a service only if its route table, the endpoints and their
security groups allow it. Everything else leads to an address that never answers, so the function meets a real timeout.
Endpoint policies and the policies of secrets are checked too."""
import ipaddress
import json
import re

import lab_iam

NOWHERE = "192.0.2.1"   # Reserved for documentation: nothing ever answers there.
NAMES = {"dynamodb": "DYNAMODB", "secretsmanager": "SECRETS_MANAGER", "bedrock-runtime": "BEDROCK_RUNTIME", "s3": "S3"}
via = {}   # a function's access key -> {service: the endpoint that its requests use}


def route_table(ec2, subnet_id):
    subnet = ec2.get_subnet(subnet_id)
    tables = [t for t in ec2.route_tables.values() if t.vpc_id == subnet.vpc_id]
    return next((t for t in tables if subnet_id in t._associations.values()), next(t for t in tables if t.main_association_id))


def https_allowed(ec2, endpoint, function_groups, subnet):
    for group in endpoint.groups:
        for rule in ec2.get_security_group_from_id(group["GroupId"]).ingress_rules:
            if rule.ip_protocol not in ("-1", "tcp") or rule.ip_protocol == "tcp" and not int(rule.from_port) <= 443 <= int(rule.to_port):
                continue
            if rule.source_group.get("GroupId") in function_groups:
                return True
            cidr = rule.ip_range.get("CidrIp")
            if cidr and ipaddress.ip_network(subnet.cidr_block).subnet_of(ipaddress.ip_network(cidr)):
                return True
    return False


def paths(function, key, port):
    """Settings that lead the function's requests where its network would."""
    from moto.ec2.models import ec2_backends
    here, via[key] = f"http://localhost:{port}", {}
    given = function.environment_vars.get("PUBLIC_HOST")
    config = function.vpc_config
    if not config or not config.get("SubnetIds"):
        return {"PUBLIC_HOST": f"localhost:{port}"} if given else {}
    ec2 = ec2_backends[function.account_id][function.region]
    subnet = ec2.get_subnet(config["SubnetIds"][0])
    table = route_table(ec2, subnet.id)
    internet = any(r.nat_gateway for r in table.routes if r.destination_cidr_block == "0.0.0.0/0")
    env = {"AWS_ENDPOINT_URL": here if internet else f"http://{NOWHERE}"}
    if given:
        env["PUBLIC_HOST"] = f"localhost:{port}" if internet else f"{NOWHERE}:443"
    for endpoint in ec2.vpc_end_points.values():
        service = endpoint.service_name.split(".")[-1]
        if endpoint.state != "available" or endpoint.vpc_id != subnet.vpc_id or service not in NAMES:
            continue
        gateway = (endpoint.vpc_endpoint_type or "Gateway").lower() == "gateway"
        if gateway and table.id not in endpoint.route_table_ids or not gateway and not endpoint.private_dns_enabled:
            continue
        # With private DNS, the service's name leads to the endpoint, even if its security group then refuses.
        works = gateway or https_allowed(ec2, endpoint, config["SecurityGroupIds"], subnet)
        env[f"AWS_ENDPOINT_URL_{NAMES[service]}"] = here if works else f"http://{NOWHERE}"
        via[key][service] = endpoint
    print(f"lab_vpc> {function.function_name}: {env}", flush=True)
    return env


def install():
    from moto.awslambda.models import LambdaFunction
    from moto.awslambda.exceptions import InvalidParameterValueException
    from moto.core.authorization import ActionAuthenticatorMixin
    from moto.core.exceptions import JsonRESTError
    from moto.secretsmanager.models import secretsmanager_backends
    check = ActionAuthenticatorMixin._authenticate_and_authorize_action

    def refuse(message):
        print("lab_vpc> " + message, flush=True)
        raise JsonRESTError("AccessDeniedException", message)

    def checked(self, request_class, resource="*"):
        check(self, request_class, resource)
        scope = re.search(r"Credential=([^,\s]+)", self.headers.get("Authorization", ""))
        if not scope:
            return
        key, _, region, service, _ = scope[1].split("/")
        if service not in ("dynamodb", "secretsmanager"):
            return
        session, action = lab_iam.find_session(key), f"{service}:{self._get_iam_action()}"
        who = session.arn if session else "arn:aws:iam::123456789012:user/you"
        endpoint, target = via.get(key, {}).get(service), lab_iam.resource_of(service, self, self.current_account, region)
        context = {"aws:sourcevpce": endpoint.id} if endpoint else {}
        plain = lambda text: [{**s, "Principal": None} for s in lab_iam.as_list(json.loads(text)["Statement"])]
        if endpoint:
            found = lab_iam.effects([{"Statement": plain(endpoint.policy_document)}], action, target, context)
            if "Deny" in found or "Allow" not in found:
                refuse(f"User: {who} is not authorized to perform: {action} on resource: {target} because no VPC endpoint policy allows the {action} action")
        if service == "secretsmanager":
            name = lab_iam.body_of(self).get("SecretId")
            store = secretsmanager_backends[self.current_account][region]
            policy = getattr(store.secrets.get(name), "policy", None) if name else None
            if policy and "Deny" in lab_iam.effects([{"Statement": plain(policy)}], action, target, context):
                refuse(f"User: {who} is not authorized to perform: {action} on resource: {target} with an explicit deny in a resource-based policy")
    ActionAuthenticatorMixin._authenticate_and_authorize_action = checked

    update = LambdaFunction.update_configuration

    def update_configuration(self, config_updates):
        if (config_updates.get("VpcConfig") or {}).get("SubnetIds") and not lab_iam.service_can(self.role, "ec2:CreateNetworkInterface", "*"):
            raise InvalidParameterValueException("The provided execution role does not have permissions to call CreateNetworkInterface on EC2")
        return update(self, config_updates)
    LambdaFunction.update_configuration = update_configuration

    # AWS drops a subnet's route table association together with the subnet, and names the VPC of the function's subnets.
    from moto.ec2.models import EC2Backend, ec2_backends
    delete = EC2Backend.delete_subnet

    def delete_subnet(self, subnet_id):
        for table in self.route_tables.values():
            for key in [k for k, v in table._associations.items() if v == subnet_id]:
                del table._associations[key]
        return delete(self, subnet_id)
    EC2Backend.delete_subnet = delete_subnet

    def vpc_config(self):
        config = dict(self._vpc_config or {})
        if config.get("SubnetIds"):
            config["VpcId"] = ec2_backends[self.account_id][self.region].get_subnet(config["SubnetIds"][0]).vpc_id
        return config or None
    LambdaFunction.vpc_config = property(vpc_config)
