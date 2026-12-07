# D. Degrade the ground node's network (packet loss) and measure both paths at each level
from .. import docker_ctl
from ..results import ResultWriter
from ..yamcs import Yamcs

NAME = "degrade"
HELP = "D: add packet loss to CryptoLib's network and measure telemetry at each level"


def add_arguments(p):
    p.add_argument("--levels", type=int, nargs="+", default=[0, 10, 30, 50],
                   help="packet loss percentages to test")
    p.add_argument("--delay", type=int, default=0, help="extra delay in milliseconds")
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--window", type=int, default=15, help="seconds per measurement window")


def run(args, cfg):
    y, node = Yamcs(cfg), docker_ctl.find(cfg.ground_node)
    out = ResultWriter(cfg, "D_degrade", ["round", "loss_pct", "delay_ms", "main", "bypass"])
    out.save_metadata(node=node, interfaces=docker_ctl.net_interfaces(node), levels=args.levels,
                      delay_ms=args.delay, rounds=args.rounds, window_s=args.window)
    try:
        for r in range(1, args.rounds + 1):
            for loss in args.levels:
                docker_ctl.degrade(node, loss, args.delay)
                main, bypass = y.rates(args.window)
                out.add([r, loss, args.delay, main, bypass])
    finally:
        docker_ctl.degrade(node, 0, 0)  # always put the network back to normal
        print("   network restored")
