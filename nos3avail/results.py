# Saving results (CSV + run metadata) and then summarizing them
import csv
import json
import os
import platform
import statistics
import subprocess
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ResultWriter:
    # Appends rows to results/<name>.csv and records how the run was made

    def __init__(self, cfg, name, header):
        os.makedirs(cfg.results_dir, exist_ok=True)
        self.path = os.path.join(cfg.results_dir, f"{name}.csv")
        self.header = ["timestamp_utc"] + header
        self.cfg, self.name = cfg, name

    def add(self, row):
        new = not os.path.exists(self.path)
        with open(self.path, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(self.header)
            w.writerow([now()] + list(row))
        print("  ", dict(zip(self.header[1:], row)))

    def save_metadata(self, **extra):
        # Store versions and settings next to the data, so the run is able to be reproduced
        def sh(*cmd):
            try:
                return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
            except OSError:
                return ""
        meta = {"experiment": self.name, "started_utc": now(),
                "nos3_version": sh("git", "-C", self.cfg.nos3_dir, "describe", "--tags", "--always"),
                "docker_version": sh("docker", "--version"),
                "host": platform.platform(), **extra}
        with open(os.path.join(self.cfg.results_dir, f"{self.name}_metadata.json"), "a") as f:
            f.write(json.dumps(meta) + "\n")


def summarize(results_dir):
    # Print mean and standard dev of every numeric column in every CSV

    for name in sorted(f for f in os.listdir(results_dir) if f.endswith(".csv")):
        with open(os.path.join(results_dir, name)) as f:
            rows = list(csv.DictReader(f))
        if not rows:
            continue
        print(f"\n{name}  ({len(rows)} rows)")
        for col in rows[0]:
            vals = []
            for r in rows:
                try:
                    vals.append(float(r[col]))
                except ValueError:
                    pass
            if col not in ("trial", "round") and vals:
                sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
                print(f"  {col:24s} mean {statistics.mean(vals):7.2f}  sd {sd:6.2f}  n {len(vals)}")
        print("  raw:")
        for r in rows:
            print("   ", ",".join(r.values()))
