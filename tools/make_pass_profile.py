# Compute a satellite pass (elevation vs. time) over a ground station, the way HoneySat's
# OrbitalSimulation does (skyfield + TLE + topocentric alt/az), and save it as CSV for nos3avail.

# Default: HoneySat's bundled SUCHAI-2 TLE (NORAD 52192), ground station at TAMUSA, San Antonio.
# How to Use: python3 make_pass_profile.py [tle_file] [out_csv] [lat] [lon] [step_s]

import csv, sys
from datetime import timedelta
from skyfield.api import EarthSatellite, load, wgs84

tle_file = sys.argv[1] if len(sys.argv) > 1 else "tle-CATNR-52192.txt"
out = sys.argv[2] if len(sys.argv) > 2 else "pass_profile.csv"
lat = float(sys.argv[3]) if len(sys.argv) > 3 else 29.30  # TAMUSA, San Antonio
lon = float(sys.argv[4]) if len(sys.argv) > 4 else -98.53
step = int(sys.argv[5]) if len(sys.argv) > 5 else 10

name, l1, l2 = [l.strip() for l in open(tle_file) if l.strip()][:3]
ts = load.timescale()
sat = EarthSatellite(l1, l2, name, ts)
gs = wgs84.latlon(lat, lon)  # HoneySat uses Topos(latitude_degrees=..., longitude_degrees=...)
t0 = sat.epoch
t1 = ts.tt_jd(t0.tt + 3.0)
times, events = sat.find_events(gs, t0, t1, altitude_degrees=5.0)   # 0 rise, 1 culminate, 2 set
passes, cur = [], {}

for t, e in zip(times, events):
    if e == 0: cur = {"rise": t}
    elif e == 1 and "rise" in cur: cur["peak"] = t
    elif e == 2 and "peak" in cur:
        cur["set"] = t
        cur["max_el"] = (sat - gs).at(cur["peak"]).altaz()[0].degrees
        passes.append(cur); cur = {}

best = max(passes, key=lambda p: p["max_el"])
start = best["rise"].utc_datetime() - timedelta(seconds=60)
end = best["set"].utc_datetime() + timedelta(seconds=60)
rows, t = [], start

while t <= end:
    el = (sat - gs).at(ts.from_datetime(t)).altaz()[0].degrees
    rows.append([int((t - start).total_seconds()), round(el, 2)])
    t += timedelta(seconds=step)

with open(out, "w", newline="") as f:
    f.write(f"# {name} over ({lat},{lon}); pass {best['rise'].utc_iso()} .. {best['set'].utc_iso()}, max elevation {best['max_el']:.1f} deg\n")
    w = csv.writer(f)
    w.writerow(["t_s", "elevation_deg"])
    w.writerows(rows)

print(f"{len(passes)} passes found; using max elevation {best['max_el']:.1f} deg, {len(rows)} steps of {step} s -> {out}")
