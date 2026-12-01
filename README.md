# nos3-ground-availability

Measures how ground-node failures affect spacecraft telemetry in NASA's NOS3
(NASA Operational Simulator for Small Satellites). Graduate Seminar project, Fall 2026.

## Research questions
- **RQ1:** How does the unavailability or degradation of a single ground node affect
  command delivery and telemetry availability?
- **RQ2:** How well can redundancy and node isolation keep ground-to-flight
  communication working when ground nodes fail?

## Testbed
- NASA NOS3 v1_07_05 (cFS flight software, hardware simulators, 42 dynamics, CryptoLib, YAMCS)
- Ubuntu ARM64 VM (UTM) on an Apple M1 Pro MacBook, Docker
- Ground software: YAMCS (http://localhost:8090, instance `nos3`)

Two telemetry paths are measured:

    Main path   (YAMCS link radio-in):  flight software -> Radio Sim -> CryptoLib -> YAMCS
    Bypass path (YAMCS link debug-in):  flight software -> YAMCS (skips CryptoLib)

CryptoLib (NASA's CCSDS SDLS security library) is the ground node under test.

## How it works
- Faults are injected with Docker: `docker pause` (freeze) or `docker kill` plus a
  restart with the same settings (crash).
- YAMCS counts every packet it receives per link. The tool reads those counters through
  the YAMCS REST API (`/api/links/nos3/<link>`) and converts them to packets per second.
- Each trial compares a baseline window, a fault window, and a recovery window.
- Python standard library only. No packages to install.

## Layout

    nos3avail/
      config.py        settings (override with environment variables)
      yamcs.py         reads YAMCS link counters
      docker_ctl.py    freeze, unfreeze, crash and restart containers
      results.py       CSV output, run metadata, summary
      experiments/
        freeze.py      A: freeze CryptoLib, release it, time recovery
        probe.py       B: freeze each component in turn, measure both paths
        crash.py       C: kill CryptoLib, restart it, wait for telemetry
    results/           CSV results and JSON metadata from each run

## How to run
1. Start NOS3: `cd ~/nos3 && make launch`
2. In YAMCS (http://localhost:8090), send `/CFS/CMD/TO_ENABLE_OUTPUT` to start radio telemetry.
3. From this folder:

        python3 -m nos3avail check                        # is telemetry flowing?
        python3 -m nos3avail freeze --trials 10 --window 15
        python3 -m nos3avail probe  --rounds 3  --window 15
        python3 -m nos3avail crash  --trials 1  --window 15
        python3 -m nos3avail summary                      # mean and spread per column

   Add `--help` to any command to see its options.

4. Results go to `results/` (or the folder in `RESULTS_DIR`). Each experiment writes
   `<name>.csv` plus `<name>_metadata.json` with the NOS3 version, Docker version and settings.

Notes:
- The crash test leaves NOS3 without telemetry. Relaunch afterwards:
  `cd ~/nos3 && make stop && make launch`, then send TO_ENABLE_OUTPUT again.
- Always run `make stop` before logging out of the VM.

## Results so far (Milestone 2, Nov 16 2026)
A. Freeze CryptoLib (5 trials, 15 s windows), mean packets per second:

| Path | Before | Frozen | After release |
|---|---|---|---|
| Main (through CryptoLib) | 12.9 | 0.0 | 12.9 |
| Bypass (skips CryptoLib) | 16.5 | 2.5 | 15.7 |

The main path lost 100% in 5/5 trials, the bypass lost about 85%, and recovery took 0.2 s or less.

B. Freeze each component (1 round), percent lost:

| Component | Main | Bypass |
|---|---|---|
| CryptoLib | 100% | 60% |
| Radio Sim | 100% | 100% |
| Time driver | 100% | 100% |
| 42 dynamics | 100% | 100% |

The bypass is not independent: it depends on the Radio Sim. The time driver and 42 run the
simulation itself, so those rows are a testbed effect.

C. Crash CryptoLib (1 trial): telemetry did not return within 120 s; NOS3 had to be relaunched.

## Limitations
- Small samples so far.
- Telemetry only; command delivery is not measured yet.
- Single VM on one laptop.
