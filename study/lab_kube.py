"""Kubernetes for study/lab.py. The API server is the real one: the test build of the Kubernetes project, without Docker
(see download). The rest is small and lives here: a scheduler, the controllers for Deployments, Services and namespaces, and a
kubelet that runs each pod's app as an ordinary program (lab_docker.py). Waiting times are ten times shorter.

    lab_kube.py eksctl create|delete cluster ...     lab_kube.py forward service/NAME 8080:80     lab_kube.py serve"""
import datetime
import hashlib
import http.server
import json
import math
import os
import platform
import random
import re
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import tarfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import lab_docker

HOME = Path(os.environ.get("HOME", "."))
TOOLS = lab_docker.CACHE / "kube"
VERSION, TOKEN, REGION = "v1.37.0", "lab-admin-token", "ap-southeast-2"
ACCOUNT, NODE_ROLE = "123456789012", "eksctl-dva-lab-nodegroup-NodeInstanceRole"
FAST = 10
stamp = lambda: datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def download():
    """The API server, etcd and kubectl from the Kubernetes project, with their published checksum."""
    if (TOOLS / "kube-apiserver").exists():
        return
    base = "https://raw.githubusercontent.com/kubernetes-sigs/controller-tools/HEAD/envtest-releases.yaml"
    system = f"{platform.system().lower()}-{'arm64' if platform.machine() in ('arm64', 'aarch64') else 'amd64'}"
    name = f"envtest-{VERSION}-{system}.tar.gz"
    index = urllib.request.urlopen(base).read().decode()
    wanted = re.search(re.escape(name) + r":\s+hash: ([0-9a-f]{128})", index)[1]
    data = urllib.request.urlopen(f"https://github.com/kubernetes-sigs/controller-tools/releases/download/envtest-{VERSION}/{name}").read()
    if hashlib.sha512(data).hexdigest() != wanted:
        sys.exit("The download of the Kubernetes API server is damaged")
    TOOLS.mkdir(parents=True, exist_ok=True)
    (TOOLS / name).write_bytes(data)
    with tarfile.open(TOOLS / name) as archive:
        for item in archive.getmembers():
            if item.isfile():
                item.name = Path(item.name).name
                archive.extract(item, TOOLS, filter="data")


# ---------- Talking to the API server ----------

class Api:
    def __init__(self):
        self.port = int((HOME / "kube" / "port").read_text())
        self.tls = ssl._create_unverified_context()

    def __call__(self, method, path, body=None, kind="application/json"):
        request = urllib.request.Request(f"https://127.0.0.1:{self.port}{path}", method=method, data=json.dumps(body).encode() if body is not None else None,
                                         headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": kind})
        with urllib.request.urlopen(request, context=self.tls, timeout=20) as reply:
            return json.loads(reply.read())

    def items(self, path):
        return self("GET", path)["items"]

    def status(self, path, status):
        return self("PATCH", path + "/status", {"status": status}, "application/merge-patch+json")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def spawn(command, log, **options):
    process = subprocess.Popen(command, stdout=open(log, "ab"), stderr=subprocess.STDOUT, start_new_session=True, **options)
    with lab_docker.state(HOME) as data:
        data["pids"].append(process.pid)
    return process


def create_cluster(text):
    import yaml
    config = yaml.safe_load(text)
    name, group = config["metadata"]["name"], config["managedNodeGroups"][0]
    download()
    folder = HOME / "kube"
    folder.mkdir()
    etcd, peer, port = free_port(), free_port(), free_port()
    (folder / "tokens.csv").write_text(f'{TOKEN},admin,admin,"system:masters"\n')
    subprocess.run(["openssl", "genrsa", "-out", folder / "sa.key", "2048"], check=True, capture_output=True)
    (folder / "port").write_text(str(port))
    spawn([TOOLS / "etcd", "--data-dir", folder / "etcd", "--listen-client-urls", f"http://127.0.0.1:{etcd}", "--advertise-client-urls", f"http://127.0.0.1:{etcd}",
           "--listen-peer-urls", f"http://127.0.0.1:{peer}", "--initial-advertise-peer-urls", f"http://127.0.0.1:{peer}", "--initial-cluster", f"default=http://127.0.0.1:{peer}",
           "--unsafe-no-fsync"], folder / "etcd.log")
    spawn([TOOLS / "kube-apiserver", f"--etcd-servers=http://127.0.0.1:{etcd}", f"--secure-port={port}", "--bind-address=127.0.0.1", f"--cert-dir={folder / 'certs'}",
           f"--token-auth-file={folder / 'tokens.csv'}", "--authorization-mode=RBAC", "--service-account-issuer=https://lab", f"--service-account-key-file={folder / 'sa.key'}",
           f"--service-account-signing-key-file={folder / 'sa.key'}", "--service-cluster-ip-range=10.100.0.0/16", "--kubelet-preferred-address-types=InternalIP"], folder / "api.log")
    api = Api()
    for _ in range(300):
        try:
            api("GET", "/api/v1/namespaces/default")
            break
        except OSError:
            time.sleep(0.2)
    kubelet = free_port()
    (folder / "kubelet").write_text(str(kubelet))
    for number in range(group["desiredCapacity"]):
        node = f"ip-192-168-{number + 10}-{random.randint(10, 250)}.{REGION}.compute.internal"
        api("POST", "/api/v1/nodes", {"kind": "Node", "metadata": {"name": node, "labels": {"kubernetes.io/arch": "arm64", "kubernetes.io/os": "linux", "node.kubernetes.io/instance-type": group["instanceType"]}}})
        space = {"cpu": "1930m", "memory": "1467Mi", "pods": "11"}
        api.status(f"/api/v1/nodes/{node}", {"capacity": space, "allocatable": space, "addresses": [{"type": "InternalIP", "address": "127.0.0.1"}],
                   "conditions": [{"type": "Ready", "status": "True", "reason": "KubeletReady", "lastHeartbeatTime": stamp(), "lastTransitionTime": stamp()}],
                   "daemonEndpoints": {"kubeletEndpoint": {"Port": kubelet}}, "nodeInfo": {"kubeletVersion": f"{VERSION}-eks-lab", "osImage": "Amazon Linux 2023", "architecture": "arm64",
                   "containerRuntimeVersion": "containerd://2.1", "kernelVersion": "6.12", "kubeProxyVersion": "", "machineID": "", "systemUUID": "", "bootID": "", "operatingSystem": "linux"}})
    # The built-in roles collect their rules from smaller ones. A controller does that, too.
    rbac = "/apis/rbac.authorization.k8s.io/v1/clusterroles"
    roles = []
    while not {"view", "edit", "admin", "system:aggregate-to-view"} <= {r["metadata"]["name"] for r in roles}:
        roles = api.items(rbac)
        time.sleep(0.2)
    for name in ("view", "edit", "admin"):
        rules = [rule for r in roles if (r["metadata"].get("labels") or {}).get(f"rbac.authorization.k8s.io/aggregate-to-{name}") == "true" for rule in r.get("rules") or []]
        api("PATCH", f"{rbac}/{name}", {"rules": rules}, "application/merge-patch+json")
    import boto3
    iam = boto3.client("iam", region_name=REGION)
    iam.create_role(RoleName=NODE_ROLE, AssumeRolePolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"Service": "ec2.amazonaws.com"}, "Action": "sts:AssumeRole"}]}))
    boto3.client("eks", region_name=REGION).create_cluster(name=name, version=config["metadata"]["version"], roleArn=f"arn:aws:iam::{ACCOUNT}:role/{NODE_ROLE}", resourcesVpcConfig={})
    (HOME / ".kube").mkdir(exist_ok=True)
    (HOME / ".kube" / "config").write_text(json.dumps({"apiVersion": "v1", "kind": "Config", "current-context": name,
        "clusters": [{"name": name, "cluster": {"server": f"https://127.0.0.1:{port}", "insecure-skip-tls-verify": True}}],
        "users": [{"name": "you", "user": {"token": TOKEN}}], "contexts": [{"name": name, "context": {"cluster": name, "user": "you"}}]}))
    spawn([sys.executable, __file__, "serve"], folder / "controllers.log", env=os.environ)
    print(f'[✔]  EKS cluster "{name}" in "{REGION}" region is ready')


def delete_cluster(name):
    import boto3
    lab_docker.stop_all(HOME)
    boto3.client("eks", region_name=REGION).delete_cluster(name=name)
    boto3.client("iam", region_name=REGION).delete_role(RoleName=NODE_ROLE)
    shutil.rmtree(HOME / "kube")
    print("[✔]  all cluster resources were deleted")


# ---------- Controllers, scheduler and kubelet ----------

def amount(text):
    text, units = str(text), {"m": 0.001, "Ki": 2**10, "Mi": 2**20, "Gi": 2**30, "": 1}
    number, unit = re.fullmatch(r"([\d.]+)(\D*)", text).groups()
    return float(number) * units[unit]


def digest(value):
    letters = "bcdfghjklmnpqrstvwxz2456789"
    number = int(hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest(), 16)
    return "".join(letters[number // len(letters) ** i % len(letters)] for i in range(9))


tail = lambda: "".join(random.choice("bcdfghjklmnpqrstvwxz2456789") for _ in range(5))
matches = lambda selector, labels: bool(selector) and all((labels or {}).get(k) == v for k, v in selector.items())
condition = lambda kind, good, reason, message="": {"type": kind, "status": "True" if good else "False", "reason": reason, "message": message, "lastTransitionTime": stamp(), "lastUpdateTime": stamp()}
is_ready = lambda pod: any(c["type"] == "Ready" and c["status"] == "True" for c in pod.get("status", {}).get("conditions", [])) and "deletionTimestamp" not in pod["metadata"]


class Cluster:
    def __init__(self):
        self.api, self.local, self.progress, self.events = Api(), {}, {}, {}
        self.kubelet = int((HOME / "kube" / "kubelet").read_text())

    def event(self, pod, kind, reason, message):
        meta = pod["metadata"]
        key = (meta["uid"], reason, message)
        base = f"/api/v1/namespaces/{meta['namespace']}/events"
        try:
            if key in self.events:
                self.events[key][1] += 1
                self.api("PATCH", f"{base}/{self.events[key][0]}", {"count": self.events[key][1], "lastTimestamp": stamp()}, "application/merge-patch+json")
                return
            made = self.api("POST", base, {"metadata": {"name": f"{meta['name']}.{tail()}{tail()}", "namespace": meta["namespace"]}, "type": kind, "reason": reason, "message": message, "count": 1,
                            "involvedObject": {"kind": "Pod", "namespace": meta["namespace"], "name": meta["name"], "uid": meta["uid"], "apiVersion": "v1"},
                            "firstTimestamp": stamp(), "lastTimestamp": stamp(), "source": {"component": "kubelet"}})
            self.events[key] = [made["metadata"]["name"], 1]
        except urllib.error.HTTPError:
            pass   # The namespace is being deleted.

    def turn(self):
        api = self.api
        spaces = api.items("/api/v1/namespaces")
        for space in spaces:
            self.namespace(space)
        deployments, sets, pods = api.items("/apis/apps/v1/deployments"), api.items("/apis/apps/v1/replicasets"), api.items("/api/v1/pods")
        for deployment in deployments:
            self.deployment(deployment, sets, pods)
        uids = {d["metadata"]["uid"] for d in deployments}
        sets = api.items("/apis/apps/v1/replicasets")
        for one in list(sets):
            if one["metadata"].get("ownerReferences", [{"uid": None}])[0]["uid"] not in uids:
                api("DELETE", f"/apis/apps/v1/namespaces/{one['metadata']['namespace']}/replicasets/{one['metadata']['name']}")
                sets.remove(one)
        for one in sets:
            self.replica_set(one, pods)
        owners = {s["metadata"]["uid"] for s in sets}
        pods = api.items("/api/v1/pods")
        for pod in pods:
            owner = pod["metadata"].get("ownerReferences")
            if owner and owner[0]["uid"] not in owners and "deletionTimestamp" not in pod["metadata"]:
                self.remove(pod)
            else:
                self.pod(pod, pods)
        for service in api.items("/api/v1/services"):
            self.service(service, pods)

    def remove(self, pod):
        self.api("DELETE", f"/api/v1/namespaces/{pod['metadata']['namespace']}/pods/{pod['metadata']['name']}")

    def namespace(self, space):
        name, api = space["metadata"]["name"], self.api
        if space["status"]["phase"] == "Terminating":
            for path in ("/apis/apps/v1", "deployments"), ("/api/v1", "pods"), ("/api/v1", "services"), ("/api/v1", "configmaps"), ("/api/v1", "serviceaccounts"), ("/api/v1", "events"), \
                    ("/apis/rbac.authorization.k8s.io/v1", "rolebindings"), ("/apis/discovery.k8s.io/v1", "endpointslices"):
                for item in api.items(f"{path[0]}/namespaces/{name}/{path[1]}"):
                    if "deletionTimestamp" not in item["metadata"]:
                        api("DELETE", f"{path[0]}/namespaces/{name}/{path[1]}/{item['metadata']['name']}")
            if not api.items(f"/api/v1/namespaces/{name}/pods"):
                space["spec"]["finalizers"] = []
                api("PUT", f"/api/v1/namespaces/{name}/finalize", space)
            return
        try:
            api("GET", f"/api/v1/namespaces/{name}/serviceaccounts/default")
        except urllib.error.HTTPError:
            api("POST", f"/api/v1/namespaces/{name}/serviceaccounts", {"metadata": {"name": "default"}})

    def deployment(self, d, sets, pods):
        api, meta, spec, space = self.api, d["metadata"], d["spec"], d["metadata"]["namespace"]
        path, wanted = f"/apis/apps/v1/namespaces/{space}", spec["replicas"]
        mine = [s for s in sets if s["metadata"].get("ownerReferences", [{"uid": None}])[0]["uid"] == meta["uid"]]
        mark = digest(spec["template"])
        revision = lambda s: int(s["metadata"]["annotations"]["deployment.kubernetes.io/revision"])
        new = next((s for s in mine if s["metadata"]["labels"]["pod-template-hash"] == mark), None)
        latest = max(map(revision, mine), default=0)
        if new is None:
            template = json.loads(json.dumps(spec["template"]))
            template["metadata"].setdefault("labels", {})["pod-template-hash"] = mark
            new = api("POST", f"{path}/replicasets", {"metadata": {"name": f"{meta['name']}-{mark}", "labels": template["metadata"]["labels"], "annotations": {"deployment.kubernetes.io/revision": str(latest + 1)},
                      "ownerReferences": [{"apiVersion": "apps/v1", "kind": "Deployment", "name": meta["name"], "uid": meta["uid"], "controller": True}]},
                      "spec": {"replicas": 0, "selector": {"matchLabels": {**spec["selector"]["matchLabels"], "pod-template-hash": mark}}, "template": template}})
            mine.append(new)
            self.progress[meta["uid"]] = (time.time(), 0)
        elif revision(new) < latest:   # An undo: the old set gets the newest number.
            new = api("PATCH", f"{path}/replicasets/{new['metadata']['name']}", {"metadata": {"annotations": {"deployment.kubernetes.io/revision": str(latest + 1)}}}, "application/merge-patch+json")
            self.progress[meta["uid"]] = (time.time(), 0)
        count = lambda s, test=lambda p: "deletionTimestamp" not in p["metadata"]: sum(test(p) for p in pods if p["metadata"].get("ownerReferences", [{"uid": None}])[0]["uid"] == s["metadata"]["uid"])
        scale = lambda s, n: api("PATCH", f"{path}/replicasets/{s['metadata']['name']}", {"spec": {"replicas": n}}, "application/merge-patch+json")
        old = [s for s in mine if s["metadata"]["uid"] != new["metadata"]["uid"]]
        rules = spec["strategy"].get("rollingUpdate", {})
        share = lambda v, up: (math.ceil if up else math.floor)(wanted * int(v[:-1]) / 100) if isinstance(v, str) else v
        surge, missing = share(rules.get("maxSurge", "25%"), True), share(rules.get("maxUnavailable", "25%"), False)
        have, total = new["spec"]["replicas"], sum(s["spec"]["replicas"] for s in mine if s is not new and s["metadata"]["uid"] != new["metadata"]["uid"]) + new["spec"]["replicas"]
        goal = min(wanted, have + max(0, wanted + surge - total)) if have < wanted else wanted
        if goal != have:
            scale(new, goal)
        spare = sum(count(s, is_ready) for s in mine) - (wanted - missing)
        for s in old:
            size, good = s["spec"]["replicas"], count(s, is_ready)
            bad = size - good
            less = min(size, bad + max(0, min(spare, good)))
            if size and less:
                spare -= max(0, less - bad)
                scale(s, size - less)
        ready, updated = sum(count(s, is_ready) for s in mine), count(new)
        fresh = count(new, is_ready)
        since, best = self.progress.setdefault(meta["uid"], (time.time(), 0))
        if fresh > best:
            since, best = self.progress[meta["uid"]] = (time.time(), fresh)
        done = fresh == wanted and not sum(s["spec"]["replicas"] for s in old)
        if done:
            self.progress[meta["uid"]] = (time.time(), 0)
        late = not done and time.time() - since > spec.get("progressDeadlineSeconds", 600) / FAST
        going = condition("Progressing", not late, "ProgressDeadlineExceeded" if late else "NewReplicaSetAvailable" if done else "ReplicaSetUpdated",
                          f'ReplicaSet "{new["metadata"]["name"]}" ' + ("has timed out progressing." if late else "has successfully progressed." if done else "is progressing."))
        enough = ready >= wanted - missing
        status = {"observedGeneration": meta["generation"], "replicas": sum(count(s) for s in mine), "updatedReplicas": updated, "readyReplicas": ready, "availableReplicas": ready,
                  "unavailableReplicas": max(0, wanted - ready) or None, "conditions": [condition("Available", enough, "MinimumReplicasAvailable" if enough else "MinimumReplicasUnavailable"), going]}
        short = lambda s: json.dumps([s.get(k) for k in ("observedGeneration", "replicas", "updatedReplicas", "readyReplicas")] + [(c["type"], c["status"], c["reason"]) for c in s.get("conditions", [])])
        if short(status) != short(d.get("status", {})):
            api.status(f"{path}/deployments/{meta['name']}", status)
        if meta.get("annotations", {}).get("deployment.kubernetes.io/revision") != new["metadata"]["annotations"]["deployment.kubernetes.io/revision"]:
            api("PATCH", f"{path}/deployments/{meta['name']}", {"metadata": {"annotations": {"deployment.kubernetes.io/revision": new["metadata"]["annotations"]["deployment.kubernetes.io/revision"]}}}, "application/merge-patch+json")

    def replica_set(self, s, pods):
        meta, space = s["metadata"], s["metadata"]["namespace"]
        mine = [p for p in pods if p["metadata"].get("ownerReferences", [{"uid": None}])[0]["uid"] == meta["uid"] and "deletionTimestamp" not in p["metadata"]]
        for _ in range(s["spec"]["replicas"] - len(mine)):
            template = s["spec"]["template"]
            self.api("POST", f"/api/v1/namespaces/{space}/pods", {"metadata": {**template["metadata"], "name": f"{meta['name']}-{tail()}",
                     "ownerReferences": [{"apiVersion": "apps/v1", "kind": "ReplicaSet", "name": meta["name"], "uid": meta["uid"], "controller": True}]}, "spec": template["spec"]})
        for pod in sorted(mine, key=is_ready)[:max(0, len(mine) - s["spec"]["replicas"])]:
            self.remove(pod)
        ready = sum(map(is_ready, mine))
        if (s.get("status", {}).get("replicas", 0), s.get("status", {}).get("readyReplicas", 0)) != (len(mine), ready):
            self.api.status(f"/apis/apps/v1/namespaces/{space}/replicasets/{meta['name']}", {"replicas": len(mine), "readyReplicas": ready, "availableReplicas": ready, "observedGeneration": meta["generation"]})

    def service(self, service, pods):
        selector, meta = service["spec"].get("selector"), service["metadata"]
        if not selector:
            return
        chosen = [p for p in pods if p["metadata"]["namespace"] == meta["namespace"] and matches(selector, p["metadata"].get("labels")) and p.get("status", {}).get("podIP")]
        ends = [{"addresses": [p["status"]["podIP"]], "conditions": {"ready": is_ready(p), "serving": is_ready(p), "terminating": "deletionTimestamp" in p["metadata"]},
                 "targetRef": {"kind": "Pod", "name": p["metadata"]["name"], "namespace": meta["namespace"]}} for p in sorted(chosen, key=lambda p: p["metadata"]["name"])]
        ports = [{"name": p.get("name", ""), "port": p["targetPort"] if isinstance(p["targetPort"], int) else 8080, "protocol": "TCP"} for p in service["spec"]["ports"]]
        base = f"/apis/discovery.k8s.io/v1/namespaces/{meta['namespace']}/endpointslices"
        name = f"{meta['name']}-{digest(meta['uid'])[:5]}"
        body = {"metadata": {"name": name, "labels": {"kubernetes.io/service-name": meta["name"]}, "ownerReferences": [{"apiVersion": "v1", "kind": "Service", "name": meta["name"], "uid": meta["uid"]}]},
                "addressType": "IPv4", "endpoints": ends, "ports": ports}
        try:
            there = self.api("GET", f"{base}/{name}")
            if json.dumps(there.get("endpoints") or [], sort_keys=True) != json.dumps(ends, sort_keys=True):
                self.api("PUT", f"{base}/{name}", {**body, "metadata": {**body["metadata"], "resourceVersion": there["metadata"]["resourceVersion"]}})
        except urllib.error.HTTPError:
            self.api("POST", base, body)

    # ---------- The kubelet ----------

    def env_of(self, pod, container):
        """The container's settings, or the reason why it can't be created."""
        env, space = {}, pod["metadata"]["namespace"]

        def read(kind, name):
            try:
                return self.api("GET", f"/api/v1/namespaces/{space}/{kind}s/{name}").get("data") or {}
            except urllib.error.HTTPError:
                raise LookupError(f'{kind} "{name}" not found') from None
        for source in container.get("envFrom", []):
            env.update(read("configmap", source["configMapRef"]["name"]))
        for item in container.get("env", []):
            if "valueFrom" in item:
                (kind, place), = ((k, v) for k, v in item["valueFrom"].items() if k in ("configMapKeyRef", "secretKeyRef"))
                kind = {"configMapKeyRef": "configmap", "secretKeyRef": "secret"}[kind]
                data = read(kind, place["name"])
                if place["key"] not in data:
                    raise LookupError(f"couldn't find key {place['key']} in {'ConfigMap' if kind == 'configmap' else 'Secret'} {space}/{place['name']}")
                env[item["name"]] = data[place["key"]]
            else:
                env[item["name"]] = item.get("value", "")
        return env

    def credentials(self, pod):
        """The role of the service account, if EKS Pod Identity knows one, or the node's role."""
        file = HOME / "pod-identity.json"
        known = json.loads(file.read_text()) if file.exists() else []
        role = next((a["roleArn"] for a in known if (a["namespace"], a["serviceAccount"]) == (pod["metadata"]["namespace"], pod["spec"].get("serviceAccountName", "default"))),
                    f"arn:aws:iam::{ACCOUNT}:role/{NODE_ROLE}")
        request = urllib.request.Request(os.environ["AWS_ENDPOINT_URL"] + "/clusters/lab/pod-credentials", data=json.dumps({"roleArn": role}).encode(), headers={
            "Content-Type": "application/json", "Authorization": f"AWS4-HMAC-SHA256 Credential=testing/20260101/{REGION}/eks/aws4_request, SignedHeaders=host, Signature=lab"})
        c = json.loads(urllib.request.urlopen(request).read())
        return {"AWS_ACCESS_KEY_ID": c["AccessKeyId"], "AWS_SECRET_ACCESS_KEY": c["SecretAccessKey"], "AWS_SESSION_TOKEN": c["SessionToken"], "AWS_REGION": REGION,
                "AWS_ENDPOINT_URL": os.environ["AWS_ENDPOINT_URL"], "AWS_MAX_ATTEMPTS": "1"}

    def pod(self, pod, pods):
        meta, spec, path = pod["metadata"], pod["spec"], f"/api/v1/namespaces/{pod['metadata']['namespace']}/pods/{pod['metadata']['name']}"
        state = self.local.setdefault(meta["uid"], {"tries": 0, "process": None, "last": None, "wait": 0, "ready": False, "bad": 0, "name": f"{meta['namespace']}-{meta['name']}", "conditions": {}})
        container = spec["containers"][0]
        if "deletionTimestamp" in meta:
            if state["process"] and state["process"].poll() is None:
                if "stopping" not in state:
                    state["stopping"] = time.time()
                    self.event(pod, "Normal", "Killing", f"Stopping container {container['name']}")
                    os.killpg(state["process"].pid, signal.SIGTERM)
                    return
                if time.time() - state["stopping"] < 3:
                    return
                os.killpg(state["process"].pid, signal.SIGKILL)
            self.api("DELETE", path + "?gracePeriodSeconds=0")
            return
        if not spec.get("nodeName"):
            need = amount(container.get("resources", {}).get("requests", {}).get("cpu", 0))
            nodes = [n["metadata"]["name"] for n in self.api.items("/api/v1/nodes")]
            used = {n: sum(amount(p["spec"]["containers"][0].get("resources", {}).get("requests", {}).get("cpu", 0)) for p in pods if p["spec"].get("nodeName") == n) for n in nodes}
            fits = [n for n in nodes if used[n] + need <= 1.93]
            if fits:
                node = min(fits, key=used.get)
                self.api("POST", path + "/binding", {"apiVersion": "v1", "kind": "Binding", "metadata": {"name": meta["name"]}, "target": {"kind": "Node", "name": node}})
                spec["nodeName"] = node
                self.event(pod, "Normal", "Scheduled", f"Successfully assigned {meta['namespace']}/{meta['name']} to {node}")
            else:
                text = f"0/{len(nodes)} nodes are available: {len(nodes)} Insufficient cpu. preemption: 0/{len(nodes)} nodes are available: {len(nodes)} No preemption victims found for incoming pod."
                if not pod["status"].get("conditions"):
                    self.api.status(path, {"phase": "Pending", "conditions": [condition("PodScheduled", False, "Unschedulable", text)]})
                    self.event(pod, "Warning", "FailedScheduling", text)
            return
        waiting = running = None
        process = state["process"]
        if process and process.poll() is None:
            waiting, running = self.watch(pod, container, state)
        elif process:   # It ended.
            code = process.returncode if process.returncode >= 0 else 128 - process.returncode
            state["last"] = {"exitCode": code, "reason": "OOMKilled" if state.pop("memory", False) else "Error" if code else "Completed", "startedAt": state["start"], "finishedAt": stamp()}
            delay = min(300, 10 * 2 ** (state["tries"] - 1))
            state.update(process=None, ready=False, wait=time.time() + delay / FAST)
            state["delay"] = delay
            waiting = {"reason": "CrashLoopBackOff", "message": f"back-off {delay}s restarting failed container={container['name']} pod={meta['name']}_{meta['namespace']}({meta['uid']})"}
            self.event(pod, "Warning", "BackOff", f"Back-off restarting failed container {container['name']} in pod {meta['name']}_{meta['namespace']}({meta['uid']})")
        elif time.time() < state["wait"]:
            waiting = {"reason": "CrashLoopBackOff", "message": f"back-off {state['delay']}s restarting failed container={container['name']} pod={meta['name']}_{meta['namespace']}({meta['uid']})"}
        else:
            with lab_docker.state(HOME) as data:
                image = data["images"].get(f"pushed:{container['image']}")
            try:
                env = self.env_of(pod, container)
            except LookupError as problem:
                env, error = None, str(problem)
            if not image:
                error = f'failed to pull and unpack image "{container["image"]}": failed to resolve reference "{container["image"]}": {container["image"]}: not found'
                state["pulls"] = state.get("pulls", 0) + 1
                waiting = {"reason": "ErrImagePull", "message": error} if state["pulls"] < 4 else {"reason": "ImagePullBackOff", "message": f'Back-off pulling image "{container["image"]}": ErrImagePull: {error}'}
                if state["pulls"] in (1, 4):
                    self.event(pod, "Normal", "Pulling", f'Pulling image "{container["image"]}"')
                    self.event(pod, "Warning", "Failed", f'Failed to pull image "{container["image"]}": {error}')
                    self.event(pod, "Warning", "Failed", "Error: " + waiting["reason"])
            elif env is None:
                waiting = {"reason": "CreateContainerConfigError", "message": error}
                if not state.get("told"):
                    state["told"] = True
                    self.event(pod, "Warning", "Failed", f"Error: {error}")
            else:
                name = state["name"]
                log = HOME / f"{name}.log"
                if log.exists():
                    log.replace(HOME / f"{name}.previous.log")
                state["process"], state["port"] = lab_docker.start(HOME, image, {**self.credentials(pod), **env}, name)
                state["tries"] += 1
                state.update(start=stamp(), began=time.time(), bad=0, alive=0)
                self.event(pod, "Normal", "Started", f"Container started: {container['name']}")
                running = {"startedAt": state["start"]}
        ready = bool(running and state["ready"])
        status = {"name": container["name"], "image": container["image"], "imageID": "", "ready": ready, "started": bool(running), "restartCount": max(0, state["tries"] - 1),
                  "state": {"running": running} if running else {"waiting": waiting}, **({"lastState": {"terminated": state["last"]}} if state["last"] else {})}
        ip = state.setdefault("ip", f"192.168.{random.randint(10, 60)}.{random.randint(2, 250)}")
        full = {"phase": "Running" if state["tries"] else "Pending", "podIP": ip, "podIPs": [{"ip": ip}], "hostIP": "127.0.0.1", "hostIPs": [{"ip": "127.0.0.1"}], "startTime": meta["creationTimestamp"], "containerStatuses": [status],
                "conditions": [condition("PodScheduled", True, ""), condition("Initialized", True, ""), condition("ContainersReady", ready, "" if ready else "ContainersNotReady"),
                               condition("Ready", ready, "" if ready else "ContainersNotReady", "" if ready else f"containers with unready status: [{container['name']}]")]}
        short = json.dumps([status, full["phase"]])
        if state.get("shown") != short:
            state["shown"] = short
            self.api("PATCH", path + "/status", {"status": full}, "application/merge-patch+json")

    def watch(self, pod, container, state):
        """Memory limit and probes of a running container."""
        limit = container.get("resources", {}).get("limits", {}).get("memory")
        if limit:
            used = subprocess.run(["ps", "-o", "rss=", "-p", str(state["process"].pid)], capture_output=True, text=True).stdout.strip()
            if used and int(used) * 1024 > amount(limit):
                state["memory"] = True
                os.killpg(state["process"].pid, signal.SIGKILL)
                state["process"].wait()
        listens = {p["containerPort"] for p in container.get("ports", [])} or {8080}

        def probe(rule):
            port = rule["httpGet"]["port"]
            if isinstance(port, str):
                port = next((p["containerPort"] for p in container.get("ports", []) if p.get("name") == port), 0)
            try:
                if port not in listens:
                    raise OSError(f'Get "http://{state.get("ip")}:{port}{rule["httpGet"]["path"]}": dial tcp {state.get("ip")}:{port}: connect: connection refused')
                urllib.request.urlopen(f"http://127.0.0.1:{state['port']}{rule['httpGet']['path']}", timeout=2)
            except urllib.error.HTTPError as error:
                return f"HTTP probe failed with statuscode: {error.code}"
            except OSError as error:
                return str(error)
        if rule := container.get("readinessProbe"):
            problem = probe(rule)
            state["ready"] = not problem
            if problem and time.time() - state["began"] > 2:
                self.event(pod, "Warning", "Unhealthy", f"Readiness probe failed: {problem}") if state["bad"] % 10 == 0 else None
                state["bad"] += 1
        else:
            state["ready"] = True
        if (rule := container.get("livenessProbe")) and time.time() - state["began"] > 3 and (problem := probe(rule)):
            state["alive"] += 1
            self.event(pod, "Warning", "Unhealthy", f"Liveness probe failed: {problem}")
            if state["alive"] >= rule.get("failureThreshold", 3):
                self.event(pod, "Normal", "Killing", f"Container {container['name']} failed liveness probe, will be restarted")
                os.killpg(state["process"].pid, signal.SIGTERM)
        return None, {"startedAt": state["start"]}


def serve():
    cluster = Cluster()

    class Logs(http.server.BaseHTTPRequestHandler):
        """kubectl logs: the API server asks the kubelet."""
        def log_message(self, *args): pass

        def do_GET(self):
            url = urllib.parse.urlparse(self.path)
            _, _, space, pod, _ = url.path.split("/")
            asked = urllib.parse.parse_qs(url.query)
            file = HOME / f"{space}-{pod}{'.previous' if 'previous' in asked else ''}.log"
            data = file.read_bytes() if file.exists() else b""
            if "tailLines" in asked:
                data = b"".join(data.splitlines(True)[-int(asked["tailLines"][0]):])
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", cluster.kubelet), Logs)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(HOME / "kube/certs/apiserver.crt", HOME / "kube/certs/apiserver.key")
    server.socket = tls.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    while True:
        try:
            cluster.turn()
            (HOME / "kube" / "pods.json").write_text(json.dumps({s["name"]: s.get("port") for s in cluster.local.values()}))
        except urllib.error.HTTPError as error:
            text = error.read().decode()
            if error.code not in (404, 409):
                print("lab_kube>", error, error.url, text[:600], flush=True)
        except Exception as error:   # noqa: BLE001  one bad moment must not stop the cluster
            print("lab_kube>", repr(error)[:600], flush=True)
        time.sleep(0.25)


def forward(target, ports):
    """kubectl port-forward: connects to one running pod, ready ones first, and not through the Service."""
    api, name = Api(), target.split("/")[1]
    space = subprocess.run([TOOLS / "kubectl", "config", "view", "--minify", "-o", "jsonpath={..namespace}"], capture_output=True, text=True).stdout or "default"
    service = api("GET", f"/api/v1/namespaces/{space}/services/{name}")
    found = [p for p in api.items(f"/api/v1/namespaces/{space}/pods") if matches(service["spec"]["selector"], p["metadata"].get("labels")) and p["status"].get("phase") == "Running"]
    if not found:
        time.sleep(3)
        sys.exit("error: timed out waiting for the condition")
    pod = sorted(found, key=lambda p: not is_ready(p))[0]
    port = json.loads((HOME / "kube" / "pods.json").read_text())[f"{space}-{pod['metadata']['name']}"]
    lab_docker.address(HOME, "localhost", port)
    print("Forwarding from 127.0.0.1:8080 -> 8080", flush=True)
    time.sleep(120)


def install(home):
    """Pod Identity associations, which moto doesn't know, and access entries."""
    from moto.core.responses import ActionResult
    from moto.eks import urls
    from moto.eks.responses import EKSResponse
    file = Path(home) / "pod-identity.json"
    read = lambda: json.loads(file.read_text()) if file.exists() else []

    def associations(request, full_url, headers):
        from moto.iam.models import iam_backends
        cluster = full_url.split("/clusters/")[1].split("/")[0]
        reply = lambda data, code=200: (code, {"Content-Type": "application/json"}, json.dumps(data))
        if request.method == "GET":
            return reply({"associations": read()})
        if request.method == "DELETE":
            key = full_url.rstrip("/").split("/")[-1].split("?")[0]
            file.write_text(json.dumps([a for a in read() if a["associationId"] != key]))
            return reply({"association": {"associationId": key}})
        body = json.loads(request.get_data())
        role = next((r for r in iam_backends[ACCOUNT]["aws"].roles.values() if r.arn == body["roleArn"]), None)
        trust = json.loads(role.assume_role_policy_document)["Statement"][0] if role else {}
        if trust.get("Principal", {}).get("Service") != "pods.eks.amazonaws.com" or not {"sts:AssumeRole", "sts:TagSession"} <= set(trust.get("Action", [])):
            return reply({"message": "Trust policy of the role doesn't allow pods.eks.amazonaws.com to use sts:AssumeRole and sts:TagSession"}, 400)
        made = {"clusterName": cluster, "namespace": body["namespace"], "serviceAccount": body["serviceAccount"], "roleArn": body["roleArn"], "associationId": "a-" + tail() + tail() + tail()}
        file.write_text(json.dumps([*read(), made]))
        return reply({"association": made})
    def credentials(request, full_url, headers):
        import lab_iam
        s = lab_iam.credentials_for(json.loads(request.get_data())["roleArn"], "eks-pod")
        return 200, {"Content-Type": "application/json"}, json.dumps({"AccessKeyId": s.access_key_id, "SecretAccessKey": s.secret_access_key, "SessionToken": s.session_token})
    urls.url_paths["{0}/clusters/lab/pod-credentials$"] = credentials
    urls.url_paths["{0}/clusters/(?P<name>[^/]+)/pod-identity-associations$"] = associations
    urls.url_paths["{0}/clusters/(?P<name>[^/]+)/pod-identity-associations/(?P<key>[^/]+)$"] = associations


if __name__ == "__main__":
    command, args = sys.argv[1], sys.argv[2:]
    if command == "serve":
        serve()
    elif command == "forward":
        forward(args[0], args[1])
    elif command == "eksctl" and args[:2] == ["create", "cluster"]:
        create_cluster(Path(args[args.index("-f") + 1]).read_text())
    elif command == "eksctl" and args[:2] == ["delete", "cluster"]:
        delete_cluster(args[args.index("--name") + 1])
    else:
        sys.exit(f"{command} {' '.join(args)}: not in this stand-in")
