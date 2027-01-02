"""AWS WAF for study/lab.py. moto stores web ACLs. This decides what one of them does with a request to a REST API.

It knows IP sets, rate-based rules, and a small part of the managed SQL injection group: enough to see each of them block.
"""
import ipaddress
import re
import time

SQL = re.compile(r"('|\d)\s*(or|and)\s+('?\w+'?)\s*=\s*('?\w+'?)|union\s+select|;\s*drop\s+table", re.I)
seen = {}  # (web ACL, rule, IP address) -> times of the requests


def matches(acl, rule, backend, ip, texts):
    kind, settings = next(iter(rule.statement.items()))
    if kind == "IPSetReferenceStatement":
        return any(ipaddress.ip_address(ip) in ipaddress.ip_network(a) for a in backend.ip_sets[settings["ARN"]].addresses)
    if kind == "ManagedRuleGroupStatement":
        return settings["Name"] == "AWSManagedRulesSQLiRuleSet" and any(SQL.search(text or "") for text in texts)
    if kind == "RateBasedStatement":
        now, key = time.time(), (acl.arn, rule.name, ip)
        seen[key] = [t for t in seen.get(key, []) if t > now - settings.get("EvaluationWindowSec", 300)] + [now]
        return len(seen[key]) > settings["Limit"]
    raise NotImplementedError(f"lab_waf.py doesn't know {kind}")


def blocks(account, region, resource, ip, texts):
    """Would the web ACL of this resource block the request?"""
    from moto.wafv2.models import wafv2_backends
    backend = wafv2_backends[account][region]
    acl = backend.get_web_acl_for_resource(resource)
    if not acl:
        return False
    for rule in sorted(acl.rules, key=lambda r: r.priority):
        if matches(acl, rule, backend, ip, texts):
            action = rule.action or {"Block": {}}
            if "Block" in action or "Allow" in action:
                return "Block" in action
    return "Block" in acl.default_action
