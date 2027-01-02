#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13,<3.14"
# dependencies = ["moto[server,all]>=5.2", "boto3", "jsonschema", "jsonata-python", "aws-sam-translator"]
# ///
"""Run a lab's commands, in Python, Node.js and Rust, against a local AWS simulator.

    uv run study/lab.py lambda                    all three languages, in zsh
    uv run study/lab.py lambda --code rust --shell bash

The exit code is 1 if a run stops early: it took too long, or its simulator didn't start or broke down.
Errors inside a lab don't count, because many are there on purpose. Read them in the results.

Nothing reaches AWS: the credentials are fake, sam deploy is skipped (in the iac lab it deploys to
the simulator), cdk only runs synth, and curl reaches only the small API Gateway in lab_gateway.py.
The eks lab uses a real Kubernetes API server, which lab_kube.py downloads and checks the first time.
Needs the AWS CLI, Node.js and uv. Tools for the tests are kept in ~/.cache/dva-lab:
- node/ holds the AWS SDK:  npm install @aws-sdk/client-dynamodb @aws-sdk/lib-dynamodb
                            @aws-sdk/client-s3 @aws-sdk/s3-request-presigner
                            @aws-sdk/client-kms @aws-sdk/client-secrets-manager
- cargo/ and rustup/ hold Rust, installed by rustup-init with CARGO_HOME and RUSTUP_HOME set
  to those folders and the options --no-modify-path --profile minimal -t aarch64-unknown-linux-gnu
"""
import argparse
import http.server
import io
import json
import os
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import zipfile
from pathlib import Path

import lab_docker

LABS = Path(__file__).resolve().parent / "labs"
PROJECTS = LABS.with_name("projects")   # in Node.js only
CACHE = Path.home() / ".cache" / "dva-lab"
CODES = ["python", "node", "rust"]


# ---------- Running the lab's functions ----------

PYTHON = """
import importlib, json, logging, os, sys, uuid
class Context:
    aws_request_id = str(uuid.uuid4())
    memory_limit_in_mb = os.environ["AWS_LAMBDA_FUNCTION_MEMORY_SIZE"]
    function_version = os.environ["AWS_LAMBDA_FUNCTION_VERSION"]
    get_remaining_time_in_millis = lambda self: 2900
logging.basicConfig(level=20, stream=sys.stdout, format="LOG %(message)s")
module, name = os.environ["_HANDLER"].split(".")
try:
    reply = {"ok": getattr(importlib.import_module(module), name)(json.loads(sys.stdin.read()), Context())}
except Exception as error:
    reply = {"error": {"errorMessage": str(error), "errorType": type(error).__name__}}
print("@@" + json.dumps(reply))
"""
NODE = """
import { randomUUID } from "node:crypto";
import { readFileSync } from "node:fs";
const [file, name] = process.env._HANDLER.split(".");
const context = { awsRequestId: randomUUID(), memoryLimitInMB: process.env.AWS_LAMBDA_FUNCTION_MEMORY_SIZE,
  functionVersion: process.env.AWS_LAMBDA_FUNCTION_VERSION, getRemainingTimeInMillis: () => 2900 };
console.error = console.warn = console.log;   // Lambda keeps both in the same log
let reply;
try { reply = { ok: await (await import(`./${file}.mjs`))[name](JSON.parse(readFileSync(0, "utf8")), context) ?? null }; }
catch (error) { reply = { error: { errorType: error.name, errorMessage: error.message } }; }
console.log("@@" + JSON.stringify(reply));
"""


def run_script(command, event, env, folder, timeout):
    done = subprocess.run(command, input=json.dumps(event), text=True, capture_output=True, env=env, cwd=folder, timeout=timeout)
    logs, _, reply = done.stdout.rpartition("@@")
    return (json.loads(reply) if reply else {"error": {"errorMessage": done.stderr[-600:]}}), logs


def run_binary(program, event, env, folder, timeout):
    """A small Lambda Runtime API, which compiled functions ask for their events."""
    reply, finished = {}, threading.Event()

    class Api(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args): pass

        def do_GET(self):
            if reply or getattr(self.server, "sent", False):
                finished.wait(5)
                return
            self.server.sent = True
            body = json.dumps(event).encode()
            self.send_response(200)
            for name, value in {"Lambda-Runtime-Aws-Request-Id": str(uuid.uuid4()), "Content-Length": len(body),
                                "Lambda-Runtime-Deadline-Ms": int(time.time() * 1000) + 2900,
                                "Lambda-Runtime-Invoked-Function-Arn": "arn:aws:lambda:ap-southeast-1:123456789012:function:lab",
                                "Content-Type": "application/json"}.items():
                self.send_header(name, str(value))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.headers.get("Transfer-Encoding") == "chunked":
                while size := int(self.rfile.readline(), 16):
                    body += self.rfile.read(size)
                    self.rfile.readline()
            reply["ok" if self.path.endswith("/response") else "error"] = json.loads(body)
            self.send_response(202)
            self.send_header("Content-Length", "0")
            self.end_headers()
            finished.set()

    api = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Api)
    api.daemon_threads = True
    threading.Thread(target=api.serve_forever, daemon=True).start()
    env = {**env, "AWS_LAMBDA_RUNTIME_API": f"127.0.0.1:{api.server_port}"}
    process = subprocess.Popen([program], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, cwd=folder, text=True)
    limit = time.monotonic() + timeout
    while not finished.wait(0.02) and process.poll() is None and time.monotonic() < limit:
        pass
    late = not finished.is_set() and process.poll() is None
    process.kill()
    logs = process.communicate()[0]
    api.shutdown()
    if late:
        raise subprocess.TimeoutExpired(program, timeout)
    return reply or {"error": {"errorMessage": logs[-600:]}}, logs


def small_requests(app):
    """Lambda refuses a request of more than 6 MB. moto accepts any size."""
    def handle(environ, start):
        if environ["PATH_INFO"].endswith("/invocations") and int(environ.get("CONTENT_LENGTH") or 0) > 6291456:
            environ["wsgi.input"].read(int(environ["CONTENT_LENGTH"]))
            body = json.dumps({"Type": "User", "Message": "Request must be smaller than 6291456 bytes for the InvokeFunction operation"}).encode()
            start("413 Payload Too Large", [("Content-Type", "application/json"), ("x-amzn-ErrorType", "RequestEntityTooLargeException"), ("Content-Length", str(len(body)))])
            return [body]
        return app(environ, start)
    return handle


def serve(port):
    os.environ["MOTO_DISABLE_GLOBAL_CORS"] = "true"   # buckets answer with their own CORS rules
    import lab_iam
    import lab_vpc
    import moto.awslambda.models as models

    def invoke(self, event=None):
        self.logs_backend.ensure_log_group(self.logs_group_name)
        role = lab_iam.credentials_for(self.role, self.function_name)
        base = CACHE / "node" / "run"
        base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as temp:
            task, layer = Path(temp) / "task", Path(temp) / "opt"
            zipfile.ZipFile(io.BytesIO(self.code_bytes)).extractall(task)
            for item in self.layers or []:
                found = models.lambda_backends[self.account_id][self.region].layers_versions_by_arn(item["Arn"])
                zipfile.ZipFile(io.BytesIO(found.code_bytes)).extractall(layer)
            env = {"PATH": os.environ["PATH"], "_HANDLER": self.handler, "PYTHONPATH": f"{task}:{layer}/python",
                   "AWS_LAMBDA_FUNCTION_NAME": self.function_name, "AWS_LAMBDA_FUNCTION_MEMORY_SIZE": str(self.memory_size),
                   "AWS_LAMBDA_FUNCTION_VERSION": str(self.version), "AWS_REGION": self.region, "AWS_DEFAULT_REGION": self.region,
                   "AWS_LAMBDA_LOG_GROUP_NAME": self.logs_group_name, "AWS_LAMBDA_LOG_STREAM_NAME": "lab",
                   "AWS_LAMBDA_LOG_FORMAT": "JSON", "AWS_LAMBDA_LOG_LEVEL": "INFO",
                   "AWS_ACCESS_KEY_ID": role.access_key_id, "AWS_SECRET_ACCESS_KEY": role.secret_access_key,
                   "AWS_SESSION_TOKEN": role.session_token, "AWS_ENDPOINT_URL": f"http://localhost:{port}",
               **self.environment_vars, **lab_vpc.paths(self, role.access_key_id, port)}
            limit = int(self.timeout)
            try:
                if (task / "bootstrap").exists():
                    (task / "bootstrap").chmod(0o755)
                    # /opt isn't writable here, so the test build of the Rust code reads this folder instead.
                    shared = CACHE / "rust-opt"
                    if layer.exists():
                        shutil.copytree(layer, shared, dirs_exist_ok=True)
                    reply, logs = run_binary(task / "bootstrap", event, env, task, limit)
                elif list(task.glob("*.mjs")):
                    for file in task.glob("*.mjs"):
                        text = file.read_text().replace('"/opt/', f'"{layer}/')
                        # This client speaks HTTP/2 by default, which the simulator doesn't.
                        if "new BedrockRuntimeClient({" in text:
                            text = 'import { NodeHttpHandler } from "@smithy/node-http-handler";\n' + text.replace(
                                "new BedrockRuntimeClient({", "new BedrockRuntimeClient({ requestHandler: new NodeHttpHandler(),")
                        file.write_text(text)
                    (task / "_run.mjs").write_text(NODE)
                    reply, logs = run_script(["node", "_run.mjs"], event, env, task, limit)
                else:
                    reply, logs = run_script([sys.executable, "-c", PYTHON], event, env, task, limit)
            except subprocess.TimeoutExpired:
                reply, logs = {"error": {"errorMessage": f"Task timed out after {limit:.2f} seconds"}}, ""
        self.save_logs(logs + "REPORT")
        print("\n".join("function log> " + line for line in logs.splitlines()), flush=True)
        return json.dumps(reply.get("ok", reply.get("error"))), "error" in reply, logs

    models.LambdaFunction._invoke_lambda = invoke
    import moto.server
    import lab_aiservices
    import lab_bedrock
    import lab_cfn
    import lab_dynamodb
    import lab_messaging
    import lab_kube
    import lab_pipeline
    import lab_s3
    import lab_cognito
    import lab_containers
    import lab_logs
    from lab_gateway import Gateway
    lab_dynamodb.install()
    lab_s3.install()
    lab_messaging.install()
    lab_iam.install()
    lab_logs.install()
    lab_vpc.install()
    lab_cfn.install(port)
    lab_kube.install(os.environ["LAB_HOME"])
    lab_pipeline.install(port, os.environ["LAB_HOME"])
    gateway = Gateway(port)
    lab_cognito.install(gateway)
    lab_containers.install(gateway, os.environ["LAB_HOME"])
    start = moto.server.run_simple
    moto.server.run_simple = lambda host, number, app, **options: start(host, number, small_requests(gateway.wrap(lab_bedrock.wrap(lab_aiservices.wrap(lab_s3.wrap(app))))), **options)
    from moto.server import main as moto_main
    moto_main(["-p", str(port)])


# ---------- Turning the lab into a script ----------

def script_for(text, code):
    """Keep one language's parts, and return the commands and files as one shell script."""
    text = re.sub(r"^::: ?(\w+)\n(.*?)^:::$", lambda m: m[2] if m[1] == code else "", text, flags=re.M | re.S)
    out, title = ["set +e"], ""
    for found in re.finditer(r"^#{2,3} ([^\n]+)$|^```(\w+)\n(.*?)^```$", text, re.M | re.S):
        if found[1]:
            title = found[1]
            continue
        before = text[:found.start()].rstrip().split("\n\n")[-1]
        if file := re.search(r"Save this as `([^`]+)`", before):
            out.append(f"mkdir -p \"$(dirname '{file[1]}')\"\ncat > '{file[1]}' <<'LAB_EOF'\n{found[3]}LAB_EOF")
        elif found[2] == "bash":
            out.append(f"echo\necho {shlex.quote('#### ' + title)}\n{found[3]}")
    return "\n".join(out) + "\n"


LIMIT = 600  # seconds for one language

SHIMS = {
    # Long waits aren't needed here, except a few seconds for queues. Short ones may be waiting for a link to expire.
    "sleep": 'if [ "$1" -le 6 ]; then exec /bin/sleep "$1"; fi\nexec /bin/sleep "${LAB_WAIT:-0}"',
    # Requests to an API go to lab_gateway.py. The signature isn't checked, only whether there is one.
    "curl": f"""args=()
for arg in "$@"; do
  case "$arg" in
    https://checkip.amazonaws.com*) echo 203.0.113.10; exit;;
    https://*.execute-api.*.amazonaws.com*) found=yes
      arg=$(printf %s "$arg" | sed -E "s|https://([a-z0-9]+)[.]execute-api[.][^/]+|$AWS_ENDPOINT_URL/_lab/\\1|");;
    https://*.s3.*.amazonaws.com/*) found=yes
      arg=$(printf %s "$arg" | sed -E "s|https://([a-z0-9-]+)[.]s3[.][^/]+|${{AWS_ENDPOINT_URL/localhost/\\1.localhost}}|");;
    http://localhost:8080*|http://[0-9]*:8080*) found=yes; host=${{arg#http://}}; host=${{host%%:*}}
      port=$(awk -v h="$host" '$1==h{{p=$2}}END{{print p+0}}' "$HOME/addresses"); arg="http://localhost:$port${{arg#http://$host:8080}}";;
    http://*localhost:*) found=yes;;
  esac
  args+=("$arg")
done
[ -n "$found" ] || {{ echo "(web request skipped) API_URL=$API_URL"; exit; }}
exec {shutil.which('curl')} "${{args[@]}}\"""",
    # Containers run as ordinary programs, because Docker may not be here. See lab_docker.py.
    "docker": f'LAB_CACHE="{CACHE}" exec "{sys.executable}" "{Path(__file__).with_name("lab_docker.py")}" "$@"',
    # A real Kubernetes API server, and everything around it in small. See lab_kube.py.
    "eksctl": f'LAB_CACHE="{CACHE}" exec "{sys.executable}" "{Path(__file__).with_name("lab_kube.py")}" eksctl "$@"',
    "kubectl": f'if [ "$1" = port-forward ]; then LAB_CACHE="{CACHE}" exec "{sys.executable}" "{Path(__file__).with_name("lab_kube.py")}" forward "$2" "$3"; fi\nexec "{CACHE}/kube/kubectl" "$@"',
    # Older versions of the AWS CLI don't know Amazon Bedrock's newer commands.
    # A sign-in to IAM Identity Center needs a browser.
    "aws": f"""if [[ "$1" = sso || " $* " = *" --profile dva-lab-staff "* ]]; then echo "(skipped: needs a sign-in in the browser) aws $*"; exit; fi
if [[ "$1" = bedrock* || "$1" = codepipeline || "$1" = eks || " $* " = *" --deployment-mode "* ]]; then AWS_DEFAULT_REGION="$AWS_REGION" exec uvx -q --from awscli aws "$@"; fi\nexec {shutil.which('aws')} "$@\"""",
    "sam": 'if [ "$1" = validate ] || [ "$1 $2" = "local generate-event" ] || [[ -n "$LAB_SAM" && "$1" = de* ]]; then exec uvx -q --python 3.13 --from aws-sam-cli sam "$@"; fi\necho "(skipped) sam $*"',
    # The CDK can write a template here, but not deploy it.
    "npx": f"""if [[ " $* " = *" cdk "* && " $* " != *" synth "* ]]; then echo "(skipped) npx $*"; exit; fi\nexec {shutil.which('npx')} "$@\"""",
    # The cargo program here already knows "lambda".
    "pip3": f"""if [[ "$*" = *cargo-lambda* ]]; then echo "(skipped) pip3 $*"; exit; fi\nexec {shutil.which('pip3')} "$@\"""",
    # The real build makes Linux programs. Tests need programs that run on this computer.
    "cargo": f"""set -e
export CARGO_HOME="{CACHE}/cargo" RUSTUP_HOME="{CACHE}/rustup" CARGO_TARGET_DIR="{CACHE}/target"
rm -rf .lab-build && mkdir .lab-build && cp -R Cargo.toml src .lab-build/ && cp -R Cargo.lock tests contract .lab-build/ 2>/dev/null || true
perl -pi -e 's|"/opt/|"{CACHE}/rust-opt/|g' $(find .lab-build/src -name '*.rs')
if [ "$1" = test ]; then cp *.json .lab-build/ 2>/dev/null || true; cd .lab-build && exec "$CARGO_HOME/bin/cargo" "$@"; fi
(cd .lab-build && "$CARGO_HOME/bin/cargo" build --quiet 2>&1)
cp .lab-build/Cargo.lock . && rm -rf target/lambda
for file in src/bin/*.rs; do name=$(basename "$file" .rs)
  mkdir -p "target/lambda/$name" && cp "$CARGO_TARGET_DIR/debug/$name" "target/lambda/$name/bootstrap"
  (cd "target/lambda/$name" && zip -q bootstrap.zip bootstrap)
done""",
}


def free_port():
    with socket.socket() as probe:
        probe.bind(("localhost", 0))
        return probe.getsockname()[1]


def source(topic):
    return (PROJECTS if topic.startswith("week-") else LABS) / f"{topic}.md"


def run(topic, code, shell):
    port = free_port()
    home = CACHE / "runs" / f"{topic}-{code}-{shell}"
    shutil.rmtree(home, ignore_errors=True)
    shims = home / "shims"
    shims.mkdir(parents=True)
    for name, body in SHIMS.items():
        (shims / name).write_text(f"#!/bin/bash\n{body}\n")
        (shims / name).chmod(0o755)
    script, output = home / "lab.sh", home / "output.txt"
    text = script_for(source(topic).read_text(encoding="utf-8"), code)
    if topic.startswith("aif-"):  # These programs run outside Lambda. This client speaks HTTP/2 by default, which the simulator doesn't.
        text = text.replace("import { BedrockRuntimeClient", 'import { NodeHttpHandler } from "@smithy/node-http-handler";\nimport { BedrockRuntimeClient').replace(
            "new BedrockRuntimeClient({", "new BedrockRuntimeClient({ requestHandler: new NodeHttpHandler(),")
    script.write_text(text)
    env = {"PATH": f"{shims}:{os.environ['PATH']}", "HOME": str(home), "AWS_ACCESS_KEY_ID": "testing",
           "AWS_SECRET_ACCESS_KEY": "testing", "AWS_SESSION_TOKEN": "testing", "AWS_MAX_ATTEMPTS": "1",
           "AWS_ENDPOINT_URL": f"http://localhost:{port}", "UV_CACHE_DIR": str(Path.home() / ".cache" / "uv"),
           "UV_PYTHON_INSTALL_DIR": str(Path.home() / ".local/share/uv/python"), "SAM_CLI_TELEMETRY": "0", "LAB_SAM": "yes" if topic in ("iac", "week-3-releases") else "",
           "LAB_WAIT": "3" if topic in ("lambda", "messaging", "containers", "ci-cd", "eks") or topic.startswith("week-") else "0"}
    with open(home / "simulator.txt", "w") as log:
        server = subprocess.Popen([sys.executable, __file__, "--serve", str(port)], stdout=log, stderr=subprocess.STDOUT,
                                  env={**os.environ, "MOTO_IAM_LOAD_MANAGED_POLICIES": "true", "LAB_HOME": str(home), "LAB_LATER": "2" if topic == "week-4-duplicates" else "0"})
        try:
            for _ in range(600):
                if server.poll() is not None:
                    raise RuntimeError(f"the simulator didn't start; see {home / 'simulator.txt'}")
                try:
                    socket.create_connection(("localhost", port), 1).close()
                    break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError(f"the simulator didn't answer; see {home / 'simulator.txt'}")
            with open(output, "w") as out:
                subprocess.run([shell, str(script)], cwd=home, env=env, stdout=out, stderr=subprocess.STDOUT, timeout=LIMIT)
            # Without this, a run could use the simulator of another run that had the same port.
            if server.poll() is not None:
                raise RuntimeError(f"the simulator stopped during the run; see {home / 'simulator.txt'}")
        finally:
            server.terminate()
            lab_docker.stop_all(home)
    return output


def summary(output):
    """The lines worth reading: step titles, what functions returned, and every error."""
    keep = re.compile(r'^####|^HTTP |^x-version|^access-control|^\{"|rror|usage:|not found|no matches|skipped|\[sam|valid SAM|Unknown|^"|panicked')
    return "\n".join(line[:260] for line in output.read_text().splitlines() if keep.search(line))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("topic", nargs="?")
    parser.add_argument("--code", choices=CODES, action="append", help="one language; the default is every language of the lab")
    parser.add_argument("--shell", choices=["zsh", "bash"], default="zsh")
    parser.add_argument("--serve", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.serve:
        return serve(args.serve)
    if not args.topic or not source(args.topic).exists():
        parser.error("name a lab in study/labs, such as lambda, or a project in study/projects, such as week-1-tickets")
    text = source(args.topic).read_text(encoding="utf-8")
    codes, results, stopped = args.code or [code for code in CODES if f"::: {code}" in text] or ["node"], {}, []

    def work(code):
        try:
            results[code] = summary(run(args.topic, code, args.shell))
        except Exception as error:
            results[code] = f"STOPPED: {error}"
            stopped.append(code)
    threads = [threading.Thread(target=work, args=(code,)) for code in codes]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    for code in codes:
        print(f"\n================ {code}\n{results[code]}")
    print(f"\nFull output: {CACHE / 'runs'}")
    if stopped:
        sys.exit(f"Stopped early: {', '.join(stopped)}")


if __name__ == "__main__":
    main()
