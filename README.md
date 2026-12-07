# nos3-ground-availability

Measures how ground-node failures and link degradation affect spacecraft telemetry in NASA's NOS3,
and integrates code and results from HoneySat (NDSS 2026) and LEO-Range (USENIX Security 2025).
Graduate Seminar final project, Fall 2026.

## Research questions
- RQ1: How does the unavailability or degradation of a single ground node affect command delivery and telemetry availability?
- RQ2: How well can redundancy and node isolation keep ground-to-flight communication working when ground nodes fail?

## Testbed
NASA NOS3 v1_07_05 (cFS, simulators, 42, CryptoLib, YAMCS) in an Ubuntu ARM64 VM (UTM) on an Apple M1 Pro, Docker.

    Main path   (radio-in): flight software -> Radio Sim -> CryptoLib -> YAMCS
    Bypass path (debug-in): flight software -> YAMCS (skips CryptoLib)

## Experiments
| | Command | What it does |
|---|---|---|
| A | `freeze --trials 10 --window 15` | docker pause CryptoLib, measure loss and recovery |
| B | `probe --rounds 3 --window 15` | freeze each component in turn |
| C | `crash --trials 1 --window 15` | kill CryptoLib, recreate it identically, wait 120 s |
| D | `degrade --levels 0 10 30 50` / `--delay 500` | Linux netem loss/delay on CryptoLib |
| E | `pass --leorange off/los/nlos` | replay a SUCHAI-2 pass over San Antonio with HoneySat's link model and LEO-Range's frame rejection |

## Code from the papers
- `nos3avail/models/honeysat_link.py`: HoneySat reachability logic from github.com/HoneySat/honeysat-api
  (commit 5d7743b, MIT): SatellitePersonality.py L15-27, Sensors/GStoFSCommSensor.py L49-104.
- `tools/tle-CATNR-52192.txt`: HoneySat's SUCHAI-2 TLE. `tools/make_pass_profile.py` follows HoneySat's
  Simulations/OrbitalSimulation.py and produced `nos3avail/models/pass_suchai2_tamusa.csv`.
- `nos3avail/models/leorange_frr.py`: LEO-Range false rejection rates (Sec. 6.3, Fig. 10; 117 m, 2^-20).
  Artifact: doi:10.5281/zenodo.15582835; a table from its frr_analysis.py can be passed with --frr-table.

## How to run
1. `cd ~/nos3 && make launch`, then send /CFS/CMD/TO_ENABLE_OUTPUT in YAMCS.
2. `export RESULTS_DIR=$PWD/results/final && mkdir -p $RESULTS_DIR`
3. `python3 -m nos3avail check`, then any experiment (`--help` for options). D and E need `sudo -v` and `sudo modprobe sch_netem`.
4. `python3 -m nos3avail summary`. After a crash test, relaunch: `cd ~/nos3 && make stop && make launch`.

## Results (results/final)
- A: main path lost ~99% while frozen (10/10); bypass lost 90% on the first freeze, ~33% later; recovery <= 0.2 s.
- B: freezing the Radio Sim stopped both paths in 3/3 rounds; the bypass is not independent.
- C: no telemetry within 120 s after crash + identical restart in 3/3 trials (and the pilot).
- D: 10% loss -> 80% delivered, 30% -> 27%, 50% -> 4%; 500 ms delay -> ~0.
- E: HoneySat link only 95%; + LEO-Range LoS 77%; + LEO-Range NLoS 2% (never re-acquired; manual restart).
Milestone 2 pilot results are in `results/`.
