# Use command line below to use application/experiment.
# Command line: python3 -m nos3avail <check|freeze|probe|crash|summary> [options]
import argparse

from . import docker_ctl, experiments
from .config import Config
from .results import summarize
from .yamcs import Yamcs


def check(args, cfg):
    node = docker_ctl.find(cfg.ground_node)
    print("ground node:", node or "NOT FOUND (start NOS3: cd ~/nos3 && make launch)")
    main, bypass = Yamcs(cfg).rates(5)
    print(f"{cfg.main_link} {main}/s   {cfg.bypass_link} {bypass}/s")
    
    if main == 0:
        print("No telemetry. In YAMCS send /CFS/CMD/TO_ENABLE_OUTPUT, then check again.")


def main():
    cfg = Config()
    p = argparse.ArgumentParser(prog="nos3avail", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="is NOS3 up and is telemetry flowing?").set_defaults(fn=check)

    for exp in experiments.ALL:
        sp = sub.add_parser(exp.NAME, help=exp.HELP)
        exp.add_arguments(sp)
        sp.set_defaults(fn=exp.run)
    
    sub.add_parser("summary", help="mean and spread of every results file").set_defaults(
        fn=lambda a, c: summarize(c.results_dir))
    
    args = p.parse_args()
    args.fn(args, cfg)


if __name__ == "__main__":
    main()
