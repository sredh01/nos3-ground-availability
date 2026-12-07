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


# Network degradation (packet loss / delay) with Linux netem section 

def _in_netns(name, *cmd):
    # Run a command inside the container's network, using the VM's own tools
    # This needs sudo command
    pid = docker("inspect", "-f", "{{.State.Pid}}", name).stdout.strip()
    return subprocess.run(["sudo", "-n", "nsenter", "-t", pid, "-n", *cmd],
                          capture_output=True, text=True)


def net_interfaces(name):
    # Network cards inside the container ("eth0"), skipping loopback
    r = _in_netns(name, "ip", "-o", "link", "show")
    if r.returncode != 0:
        raise RuntimeError("Could not enter the container's network. Run `sudo -v` first, then retry.")
    names = [line.split(":")[1].strip().split("@")[0] for line in r.stdout.splitlines()]
    return [n for n in names if n != "lo"]


def degrade(name, loss_pct=0, delay_ms=0):
    # Make the container's outgoing traffic lossy and/or slow; 0 and 0 means a clean network
    for dev in net_interfaces(name):
        _in_netns(name, "tc", "qdisc", "del", "dev", dev, "root")  # clear any old rule
        if loss_pct or delay_ms:
            r = _in_netns(name, "tc", "qdisc", "add", "dev", dev, "root", "netem",
                          "loss", f"{loss_pct}%", "delay", f"{delay_ms}ms")
            if r.returncode != 0:
                raise RuntimeError(f"tc failed on {dev}: {r.stderr.strip()}")
