# A. Freeze the ground node (docker pause), then release it and time the recovery.
from .. import docker_ctl
from ..results import ResultWriter
from ..yamcs import Yamcs

NAME = "freeze"
HELP = "A: freeze the CryptoLib ground node and measure outage and recovery"


def add_arguments(p):
    p.add_argument("--trials", type=int, default=10)
    p.add_argument("--window", type=int, default=20, help="seconds per measurement window")


def run(args, cfg):
    y, node = Yamcs(cfg), docker_ctl.find(cfg.ground_node)
    out = ResultWriter(cfg, "A_freeze", ["trial", "base_main", "base_bypass", "out_main",
                                         "out_bypass", "recovery_s", "rec_main", "rec_bypass"])
    out.save_metadata(node=node, image=docker_ctl.image(node), trials=args.trials, window_s=args.window)
    for i in range(1, args.trials + 1):
        base = y.rates(args.window)
        docker_ctl.freeze(node)
        outage = y.rates(args.window)
        docker_ctl.unfreeze(node)
        rec_s = y.wait_for_telemetry(60)
        after = y.rates(args.window)
        out.add([i, *base, *outage, "NA" if rec_s is None else rec_s, *after])
