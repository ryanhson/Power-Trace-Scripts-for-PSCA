#!/usr/bin/env python3
import csv
import re
import argparse
from pathlib import Path

def parse_args():
    p = argparse.ArgumentParser(
        description="Compute energy per toggle from an OpenROAD power report."
    )
    p.add_argument("-i", "--input", default="power_report.txt",
                   help="Path to power report (default: power_report.txt)")
    p.add_argument("-o", "--output", default="energy_per_toggle.csv",
                   help="Output CSV path (default: energy_per_toggle.csv)")
    p.add_argument("--period-ns", type=float, default=10.0,
                   help="Clock period in ns (default: 10.0)")
    p.add_argument("--activity", type=float, default=0.5,
                   help="Toggles per cycle (alpha) (default: 0.5)")
    return p.parse_args()

# Match lines like:
#   <internal> <switching> <leakage> <total> <instance_name>
LINE_RE = re.compile(
    r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s+"  # internal
    r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s+"      # switching
    r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s+"      # leakage (ignored)
    r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s+"      # total   (ignored)
    r"(\S+)\s*$"                                               # instance name
)

def main():
    args = parse_args()
    f_hz = 1e9 / args.period_ns               # Hz
    toggle_rate = args.activity * f_hz        # toggles/second

    rows = []
    with open(args.input, "r") as f:
        for raw in f:
            m = LINE_RE.match(raw)
            if not m:
                continue  # skip headers/separators/blank lines
            internal = float(m.group(1))
            switching = float(m.group(2))
            inst = m.group(5)
            dynamic = internal + switching    # Watts
            e_toggle = dynamic / toggle_rate  # Joules per toggle
            rows.append((inst, e_toggle))

    # Optional: sort by descending energy/toggle to surface heavy hitters
    rows.sort(key=lambda x: x[1], reverse=True)

    with open(args.output, "w", newline="") as csvfile:
        w = csv.writer(csvfile)
        w.writerow(["cell_name", "E_toggle_J"])
        for name, e in rows:
            w.writerow([name, f"{e:.6e}"])

if __name__ == "__main__":
    main()
