"""Fills gaps in moto's logs for study/lab.py: filter patterns for JSON, metric filters that create metrics,
alarms that react, data protection policies that mask, and CloudTrail's event history."""
import fnmatch
import json
import re
import time

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
MASKS = {"EmailAddress": EMAIL, "CreditCardNumber": re.compile(r"\b(?:\d[ -]?){15}\d\b")}
seen = []      # (time, metric, count) of what metric filters found
history = []   # what CloudTrail would record


def field(data, path):
    for key in path.split("."):
        data = data.get(key) if isinstance(data, dict) else None
    return data


def json_matches(pattern, message):
    """{ $.level = "ERROR" && $.amount > 5 }, with && and || but without brackets inside."""
    try:
        data = json.loads(message)
    except ValueError:
        return False
    if not isinstance(data, dict):
        return False

    def test(text):
        path, sign, wanted = re.fullmatch(r"\s*\(?\s*\$\.([\w.]+)\s*(!=|>=|<=|=|>|<)\s*(.+?)\s*\)?\s*", text).groups()
        found = field(data, path)
        if found is None:
            return False
        if sign in ("=", "!="):
            return fnmatch.fnmatchcase(str(found), wanted.strip('"')) == (sign == "=")
        return {">": float(found) > float(wanted), "<": float(found) < float(wanted),
                ">=": float(found) >= float(wanted), "<=": float(found) <= float(wanted)}[sign]
    return any(all(test(part) for part in choice.split("&&")) for choice in pattern.strip()[1:-1].split("||"))


def install():
    from moto.cloudtrail.responses import CloudTrailResponse
    from moto.cloudwatch.models import cloudwatch_backends
    from moto.core.authorization import ActionAuthenticatorMixin
    from moto.core.responses import ActionResult
    from moto.logs.models import LogsBackend, logs_backends
    from moto.logs.responses import LogsResponse
    from moto.logs.utils import EventMessageFilter
    import lab_iam

    simple = EventMessageFilter.matches
    make = EventMessageFilter.__init__

    def init(self, pattern):
        make(self, pattern)
        self.pattern = pattern
    EventMessageFilter.__init__ = init
    EventMessageFilter.matches = lambda self, message: json_matches(self.pattern, message) if (self.pattern or "").strip().startswith("{") else simple(self, message)

    put = LogsBackend.put_log_events

    def put_log_events(self, log_group_name, log_stream_name, log_events):
        reply = put(self, log_group_name, log_stream_name, log_events)
        policy = getattr(self.groups[log_group_name], "protection", None)
        if policy:   # Only lines that arrive after the policy are masked.
            names = {i.split("/")[-1] for s in policy["Statement"] if "Deidentify" in s["Operation"] for i in s["DataIdentifier"]}
            for event in self.groups[log_group_name].streams[log_stream_name].events[-len(log_events):]:
                event.masked = event.message
                for name in names & set(MASKS):
                    event.masked = MASKS[name].sub(lambda m: "*" * len(m[0]), event.masked)
        metrics = cloudwatch_backends[self.account_id][self.region_name]
        for found in self.filters.get_matching_filters(log_group_name=log_group_name):
            count = sum(EventMessageFilter(found["filterPattern"]).matches(event["message"]) for event in log_events)
            for change in found["metricTransformations"] if count else []:
                seen.append((time.time(), change["metricNamespace"], change["metricName"], count))
                metrics.put_metric_data(change["metricNamespace"], [{"MetricName": change["metricName"], "Value": float(change["metricValue"]) * count}])
                for alarm in metrics.alarms.values():
                    if (alarm.namespace, alarm.metric_name) == (change["metricNamespace"], change["metricName"]) and sum(
                            n for when, *name, n in seen if name == [alarm.namespace, alarm.metric_name] and when > time.time() - alarm.period) > float(alarm.threshold):
                        alarm.update_state("Threshold Crossed", "{}", "ALARM")
        return reply
    LogsBackend.put_log_events = put_log_events

    def group(self):
        return self.logs_backend.groups[self._get_param("logGroupIdentifier").split("log-group:")[-1]]

    def put_data_protection_policy(self):
        group(self).protection = json.loads(self._get_param("policyDocument"))
        return json.dumps({"logGroupIdentifier": self._get_param("logGroupIdentifier"), "policyDocument": self._get_param("policyDocument"),
                           "lastUpdatedTime": int(time.time() * 1000)})
    LogsResponse.put_data_protection_policy = put_data_protection_policy

    read = LogsResponse.filter_log_events

    def filter_log_events(self):
        reply = json.loads(read(self))
        hidden = {str(e.event_id): e.masked for s in self.logs_backend.groups[self._get_param("logGroupName")].streams.values() for e in s.events if hasattr(e, "masked")}
        for event in reply["events"]:
            if not self._get_param("unmask"):
                event["message"] = hidden.get(event["eventId"], event["message"])
        return json.dumps(reply)
    LogsResponse.filter_log_events = filter_log_events

    check = ActionAuthenticatorMixin._authenticate_and_authorize_action

    def recorded(self, *args, **options):
        key = re.search(r"Credential=([^/]+)", self.headers.get("Authorization", ""))
        session = lab_iam.find_session(key[1]) if key else None
        history.append({"EventId": str(len(history)), "EventName": self._get_iam_action(), "EventTime": time.time(),
                        "Username": session.session_name if session else "you"})
        return check(self, *args, **options)
    ActionAuthenticatorMixin._authenticate_and_authorize_action = recorded

    def lookup_events(self):
        events = history[::-1]
        for wanted in self._get_param("LookupAttributes") or []:
            events = [e for e in events if e.get(wanted["AttributeKey"]) == wanted["AttributeValue"]]
        return ActionResult({"Events": events[:self._get_param("MaxResults") or 50]})
    CloudTrailResponse.lookup_events = lookup_events
