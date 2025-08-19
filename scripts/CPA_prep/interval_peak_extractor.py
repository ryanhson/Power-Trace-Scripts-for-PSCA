#!/usr/bin/env python3
"""
Find the maximum power value within a given time range for each .data file in a directory,
and write those max values (one per line) to an output .data file.

Usage:
  python3 max_power_in_interval.py \
      --data-dir path/to/dir \
      --start-ns 240.0 \
      --end-ns 250.0 \
      --out results.data
"""
import argparse
from pathlib import Path

def parse_args():
    ap = argparse.ArgumentParser(description="Find max power within a time window for each .data file in a directory.")
    ap.add_argument("--data-dir", required=True, help="Directory containing .data files (two columns: time_ns power_W)")
    ap.add_argument("--start-ns", type=float, required=True, help="Start time (ns), inclusive")
    ap.add_argument("--end-ns", type=float, required=True, help="End time (ns), inclusive")
    ap.add_argument("--out", default="max_power_results.data", help="Output .data filename")
    return ap.parse_args()

def max_in_window(file_path, t0, t1):
    max_val = None
    with open(file_path, "r") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) < 2:
                continue
            try:
                t = float(parts[0])
                p = float(parts[1])
            except ValueError:
                continue
            if t0 <= t <= t1:
                if (max_val is None) or (p > max_val):
                    max_val = p
    return max_val

def main():
    args = parse_args()
    data_dir = Path(args.data_dir)
    if not data_dir.is_dir():
        raise SystemExit(f"ERROR: Not a directory: {data_dir}")

    t0, t1 = args.start_ns, args.end_ns
    if t1 < t0:
        t0, t1 = t1, t0  # swap if reversed

    values = []
    for path in sorted(data_dir.glob("*.data")):
        max_val = max_in_window(path, t0, t1)
        if max_val is not None:
            values.append(max_val)

    out_path = Path(args.out)
    with open(out_path, "w") as f:
        for val in values:
            f.write(f"{val:.8g}\n")

    print(f"Wrote {len(values)} values to {out_path.resolve()}")

if __name__ == "__main__":
    main()

