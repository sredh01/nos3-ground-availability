# Frame rejection caused by LEO-Range's ToA verification (Coppola et al., USENIX Security 2025).
# LEO-Range rejects a legitimate packet with the False Rejection Rate (FRR) of its verification
# function, which depends on the channel (LoS / NLoS) and the SNR, which rises with elevation.
#
# Default table: FRR read from the paper (Sec. 6.3 and Figure 10) at a 117 m spoofing radius and
# security level 2^-20. SNR < 12 dB is the low-elevation part of the pass (8.8 dB at 30 deg),
# SNR > 12 dB the high-elevation part. A table recomputed with the authors' reliability-analysis
# code (Zenodo 10.5281/zenodo.15582835) can replace it with --frr-table (CSV: channel,band,frr).
import csv

PAPER_FRR = {  # channel -> {band: FRR}
    "los":  {"low": 0.04, "high": 0.00},
    "nlos": {"low": 0.43, "high": 0.09},
}
HIGH_ELEVATION_DEG = 45  # assumption: SNR > 12 dB above 45 deg (HoneySat's THRESHOLD_3)


def load_table(path):
    table = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            table.setdefault(r["channel"], {})[r["band"]] = float(r["frr"])
    return table


def frr(channel, elevation_deg, table=PAPER_FRR):
    # Probability that LEO-Range rejects a legitimate frame at this elevation (0 when disabled).
    if channel in (None, "", "off"):
        return 0.0
    band = "high" if elevation_deg >= HIGH_ELEVATION_DEG else "low"
    return table[channel][band]
