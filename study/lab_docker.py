"""Stands in for the docker command in study/lab.py, which may run where Docker isn't.

"docker build" reads the Dockerfile and checks what it copies, but doesn't make an image: "docker run" and
Amazon ECS (lab_containers.py) start the same app as an ordinary program. So the app, its settings and its roles
are tested, and the Dockerfile's own commands aren't."""
import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

CACHE = Path(os.environ.get("LAB_CACHE", Path.home() / ".cache" / "dva-lab"))


@contextmanager
def state(home):
    """Images and containers. Used by several programs, so one at a time."""
    file = Path(home) / "docker.json"
    with open(Path(home) / "docker.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = json.loads(file.read_text()) if file.exists() else {"images": {}, "containers": {}, "pids": []}
        yield data
        file.write_text(json.dumps(data))


def start(home, image, env, name):
    """Start an image's app. Returns the process and its port."""
    with socket.socket() as free:
        free.bind(("localhost", 0))
        port = free.getsockname()[1]
    program = image["cmd"]
    if program[0] == "python":
        program = [sys.executable, *program[1:]]
    elif program[0].startswith("/"):
        program = [str(Path(image["dir"]) / Path(program[0]).name), *program[1:]]
    log = open(Path(home) / f"{name}.log", "ab")
    process = subprocess.Popen(program, cwd=image["dir"], stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                               env={"PATH": os.environ["PATH"], "PYTHONUNBUFFERED": "1", **image["env"], **env, "PORT": str(port)})
    with state(home) as data:
        data["pids"].append(process.pid)
    return process, port


def address(home, host, port):
    """Tell the curl stand-in where a container's address leads."""
    with open(Path(home) / "addresses", "a") as file:
        file.write(f"{host} {port}\n")


def stop_all(home):
    """Stop what this run started."""
    if (Path(home) / "docker.json").exists():
        with state(home) as data:
            for pid in data["pids"]:
                try:
                    os.killpg(pid, signal.SIGKILL)
                except OSError:
                    pass
            data["pids"] = []


def read_dockerfile(folder, given):
    text = re.sub(r"\\\n\s*", " ", (folder / "Dockerfile").read_text())
    ignored = (folder / ".dockerignore").read_text().split() if (folder / ".dockerignore").exists() else []
    stages, image = [], {}
    for line in text.splitlines():
        word, _, rest = line.strip().partition(" ")
        if word == "FROM":
            image = {"env": {}, "user": "root", "cmd": [], "args": {}}
            stages.append(rest.split(" AS ")[-1])
        elif word == "ARG":
            key, _, default = rest.partition("=")
            image["args"][key] = given.get(key, default)
        elif word == "ENV":
            key, _, value = rest.partition("=")
            image["env"][key] = re.sub(r"\$\{?(\w+)\}?", lambda m: image["args"].get(m[1], ""), value)
        elif word == "USER":
            image["user"] = rest
        elif word == "CMD":
            image["cmd"] = json.loads(rest)
        elif word == "COPY":
            source = re.match(r"--from=(\S+)", rest)
            if source and source[1] not in stages:
                sys.exit(f"ERROR: failed to solve: {source[1]}: not found")
            if not source:
                for name in rest.split()[:-1]:
                    if name in ignored or not list(folder.glob(name)):
                        sys.exit(f'ERROR: failed to calculate checksum: "/{name}": not found')
    image["lines"] = [line.strip() for line in text.splitlines() if line.strip()]
    return image


def options(args, flags):
    """Split arguments into options and the rest. The names in flags take no value."""
    found, rest = [], []
    while args:
        arg = args.pop(0)
        if not arg.startswith("-") or rest:
            rest.append(arg)
        elif "=" in arg:
            found.append(tuple(arg.split("=", 1)))
        else:
            found.append((arg, None if arg in flags else args.pop(0)))
    return found, rest


def main(command, *args):
    home, args = Path(os.environ["HOME"]), list(args)
    if command == "build":
        found, (context,) = options(args, ["-q"])
        folder = Path(context).resolve()
        given = dict(value.split("=", 1) for name, value in found if name == "--build-arg")
        image = read_dockerfile(folder, given)
        parts = [path for path in sorted(folder.rglob("*")) if path.suffix in (".py", ".mjs", ".rs", ".toml", ".txt") or path.name in ("Dockerfile", "package.json")]
        parts = [path for path in parts if not {"target", "node_modules"} & set(path.relative_to(folder).parts)]
        digest = hashlib.sha256(b"".join(path.read_bytes() for path in parts) + json.dumps(given).encode()).hexdigest()
        target = home / "images" / digest
        if not target.exists():
            for path in parts:
                (target / path.relative_to(folder)).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(path, target / path.relative_to(folder))
            if (folder / "package.json").exists():
                (target / "node_modules").symlink_to(CACHE / "node" / "node_modules")
            if (folder / "Cargo.toml").exists():
                env = {**os.environ, "CARGO_HOME": str(CACHE / "cargo"), "RUSTUP_HOME": str(CACHE / "rustup"), "CARGO_TARGET_DIR": str(CACHE / "target")}
                built = subprocess.run([str(CACHE / "cargo/bin/cargo"), "build", "--quiet"], cwd=target, env=env)
                if built.returncode:
                    sys.exit("ERROR: failed to solve: cargo build didn't finish")
                name = Path(image["cmd"][0]).name
                shutil.copy(CACHE / "target/debug" / name, target / name)
        image.update(dir=str(target), digest=f"sha256:{digest}")
        with state(home) as data:
            for name, value in found:
                if name in ("-t", "--tag"):
                    data["images"][value] = image
        print(f"built sha256:{digest[:12]}")
    elif command == "run":
        found, (ref, *_) = options(args, ["--rm", "-d"])
        with state(home) as data:
            image = data["images"].get(ref)
        if not image:
            sys.exit(f"Unable to find image '{ref}' locally")
        env = {name: os.environ.get(name, "") for option, name in found if option in ("-e", "--env")}
        found = dict(found)
        if "--entrypoint" in found:
            print(f"({found['--entrypoint']} in the image) USER {image['user']}")
            return
        process, port = start(home, image, env, found["--name"])
        address(home, "localhost", port)
        with state(home) as data:
            data["containers"][found["--name"]] = process.pid
        print(image["digest"][7:19])
    elif command in ("stop", "rm", "logs"):
        name = args[-1]
        with state(home) as data:
            pid = data["containers"].get(name)
        if pid is None:
            sys.exit(f"Error response from daemon: No such container: {name}")
        if command == "logs":
            print((home / f"{name}.log").read_text(), end="")
            return
        for number in (signal.SIGTERM,) + (signal.SIGKILL,) * (command == "rm"):
            try:
                os.killpg(pid, number)
            except OSError:
                break
            time.sleep(1)
        if command == "rm":
            with state(home) as data:
                del data["containers"][name]
        print(name)
    elif command == "tag":
        with state(home) as data:
            data["images"][args[1]] = data["images"][args[0]]
    elif command == "history":
        with state(home) as data:
            print("\n".join(reversed(data["images"][args[-1]]["lines"])))
    elif command == "login":
        print("Login Succeeded" if sys.stdin.read().strip() else "Error: no password")
    elif command == "push":
        import boto3
        with state(home) as data:
            image = data["images"][args[-1]]
        repository, tag = args[-1].split("/", 1)[1].rsplit(":", 1)
        manifest = {"schemaVersion": 2, "mediaType": "application/vnd.docker.distribution.manifest.v2+json", "layers": [{"size": 1, "digest": image["digest"]}],
                    "config": {"mediaType": "application/vnd.docker.container.image.v1+json", "size": 7023, "digest": image["digest"]}}
        ecr = boto3.client("ecr", region_name=os.environ["AWS_REGION"])
        try:
            ecr.put_image(repositoryName=repository, imageTag=tag, imageManifest=json.dumps(manifest))
        except ecr.exceptions.ImageAlreadyExistsException:
            there = ecr.batch_get_image(repositoryName=repository, imageIds=[{"imageTag": tag}])["images"][0]["imageManifest"]
            if json.loads(there)["config"]["digest"] != image["digest"]:
                sys.exit(f"tag invalid: The image tag '{tag}' already exists in the '{repository}' repository and cannot be overwritten because the tag is immutable.")
        with state(home) as data:
            data["images"][f"pushed:{args[-1]}"] = image
        print(f"{tag}: digest: {image['digest']}")
    elif command == "rmi":
        print("removed")
    else:
        sys.exit(f"docker {command}: not in this stand-in")


if __name__ == "__main__":
    main(*sys.argv[1:])
