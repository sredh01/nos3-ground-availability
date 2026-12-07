# E. Replay a real satellite pass on the NOS3 link using HoneySat's reachability model.
# optionally we could go with LEO-Range's verification rejecting frames (its false rejection rate).
import csv
import os

from .. import docker_ctl
from ..models import honeysat_link, leorange_frr
from ..results import ResultWriter
from ..yamcs import Yamcs

NAME = "pass"
HELP = "E: replay a satellite pass (HoneySat link model, optional LEO-Range verification)"
DEFAULT_PROFILE = os.path.join(os.path.dirname(__file__), "..", "models", "pass_suchai2_tamusa.csv")


def add_arguments(p):
    p.add_argument("--profile", default=DEFAULT_PROFILE, help="CSV with t_s, elevation_deg")
    p.add_argument("--leorange", choices=["off", "los", "nlos"], default="off",
                   help="add LEO-Range frame rejection for this channel type")
    p.add_argument("--frr-table", help="CSV (channel,band,frr) computed with the LEO-Range artifact")
    p.add_argument("--speed", type=float, default=1.0, help="2 = replay the pass twice as fast")


def read_profile(path):
    with open(path) as f:
        rows = list(csv.reader(line for line in f if not line.startswith("#")))
    return [(float(t), float(e)) for t, e in rows[1:]]


def run(args, cfg):
    y, node = Yamcs(cfg), docker_ctl.find(cfg.ground_node)
    profile = read_profile(args.profile)
    table = leorange_frr.load_table(args.frr_table) if args.frr_table else leorange_frr.PAPER_FRR
    step = (profile[1][0] - profile[0][0]) / args.speed
    out = ResultWriter(cfg, "E_pass", ["leorange", "t_s", "elevation_deg", "p_reach", "reachable",
                                       "loss_pct", "main", "bypass"])
    out.save_metadata(node=node, profile=os.path.basename(args.profile), leorange=args.leorange,
                      frr_table=args.frr_table or "paper Fig. 10", speed=args.speed, step_s=step)
    try:
        for t, el in profile:
            p, ok = honeysat_link.reachability(el)  # HoneySat: is the satellite reachable?
            rej = leorange_frr.frr(args.leorange, el, table)  # LEO-Range: share of frames rejected
            loss = 100 if not ok else round(100 * rej)
            docker_ctl.degrade(node, loss, 0)
            main, bypass = y.rates(step)
            out.add([args.leorange, int(t), el, p, int(ok), loss, main, bypass])
    finally:
        docker_ctl.degrade(node, 0, 0)
        print("   network restored")
