# Fault injection through Docker: freeze, crash and restart NOS3 containers
import json
import subprocess
import time


def docker(*args):
    return subprocess.run(["docker", *args], capture_output=True, text=True)


def find(pattern):
    # Name of the first running container whose name contains `pattern`, or Non
    names = docker("ps", "--format", "{{.Names}}").stdout.split()
    return next((n for n in names if pattern in n), None)


def freeze(name):
    docker("pause", name)


def unfreeze(name):
    docker("unpause", name)


def image(name):
    return docker("inspect", "-f", "{{.Config.Image}}", name).stdout.strip()


def restart_command(name, required_alias):
    # Rebuild `docker run` arguments for a running container from `docker inspect`
    # NOS3 starts containers with --rm, so a killed container is removed and must be recreated
    info = json.loads(docker("inspect", name).stdout)[0]
    cfg, host = info["Config"], info["HostConfig"]
    args = ["run", "-dit", "--rm", "--name", name]

    if cfg.get("Hostname"):
        args += ["-h", cfg["Hostname"]]
    if cfg.get("User"):
        args += ["-u", cfg["User"]]
    if cfg.get("WorkingDir"):
        args += ["-w", cfg["WorkingDir"]]
    for e in cfg.get("Env") or []:
        args += ["-e", e]
    for b in host.get("Binds") or []:
        args += ["-v", b]
    net, netinfo = next(iter(info["NetworkSettings"]["Networks"].items()))
    
    # drop the container-ID aliases that Docker adds and keep the real ones
    aliases = [a for a in (netinfo.get("Aliases") or [])
               if not all(c in "0123456789abcdef" for c in a)]
    
    if required_alias not in aliases:
        aliases.append(required_alias)
    args += ["--network", net]
    
    for a in aliases:
        args += ["--network-alias", a]
    return args + [cfg["Image"]] + (cfg.get("Cmd") or [])


def crash_and_restart(name, restart_args, down_seconds):
    #Kill the container (like a process crash), wait, then start a fresh copy
    docker("kill", name)
    time.sleep(down_seconds)
    docker("rm", "-f", name)
    return docker(*restart_args).returncode == 0
