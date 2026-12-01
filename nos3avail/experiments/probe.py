# B. Coupling probe: freeze one component at a time to see which paths depend on it
import time
from .. import docker_ctl
from ..results import ResultWriter
from ..yamcs import Yamcs

NAME = "probe"
HELP = "B: freeze each component in turn to find hidden dependencies"


def add_arguments(p):
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--window", type=int, default=20)
    p.add_argument("--settle", type=int, default=10, help="seconds to wait between components")


def run(args, cfg):
    y = Yamcs(cfg)
    out = ResultWriter(cfg, "B_probe", ["round", "component", "base_main", "base_bypass",
                                        "frozen_main", "frozen_bypass"])
    out.save_metadata(targets=cfg.probe_targets, rounds=args.rounds, window_s=args.window)
    for r in range(1, args.rounds + 1):
        for pattern in cfg.probe_targets:
            c = docker_ctl.find(pattern)
            if not c:
                print("   no container matching", pattern)
                continue
            base = y.rates(args.window)
            docker_ctl.freeze(c)
            frozen = y.rates(args.window)
            docker_ctl.unfreeze(c)
            out.add([r, c, *base, *frozen])
            time.sleep(args.settle)
