# C. Crash the ground node (docker kill), restart it with the same settings, time recovery
from .. import docker_ctl
from ..results import ResultWriter
from ..yamcs import Yamcs

NAME = "crash"
HELP = "C: crash and restart the ground node and measure recovery"


def add_arguments(p):
    p.add_argument("--trials", type=int, default=5)
    p.add_argument("--window", type=int, default=20)
    p.add_argument("--down", type=int, default=5, help="seconds the node stays down")
    p.add_argument("--timeout", type=int, default=120, help="seconds to wait for telemetry")


def run(args, cfg):
    y, node = Yamcs(cfg), docker_ctl.find(cfg.ground_node)
    restart = docker_ctl.restart_command(node, cfg.ground_node)
    out = ResultWriter(cfg, "C_crash", ["trial", "base_main", "base_bypass",
                                        "restart_to_telemetry_s", "rec_main", "rec_bypass"])
    out.save_metadata(node=node, restart_args=restart, trials=args.trials, down_s=args.down)
    for i in range(1, args.trials + 1):
        base = y.rates(args.window)
        if not docker_ctl.crash_and_restart(node, restart, args.down):
            print("Restart failed. Check the command saved in results/C_crash_metadata.json")
            return
        rec_s = y.wait_for_telemetry(args.timeout)
        if rec_s is None:
            out.add([i, *base, "NA", 0, 0])
            print(f"No telemetry {args.timeout} s after restart. That is a finding.")
            print("Relaunch NOS3 (cd ~/nos3 && make stop && make launch) before more tests.")
            return
        out.add([i, *base, rec_s, *y.rates(args.window)])
