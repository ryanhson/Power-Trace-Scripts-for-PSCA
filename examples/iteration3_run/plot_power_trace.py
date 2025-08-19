#!/usr/bin/env python3
"""
Plot a .data file (two columns: time_ns power_W) into a PNG.
"""

import argparse
import matplotlib.pyplot as plt

def main():
    ap = argparse.ArgumentParser(description="Plot time-based power trace from .data file.")
    ap.add_argument("--data", required=True, help="Input .data file (two columns: time_ns power_W)")
    ap.add_argument("--out-png", default="trace_plot.png", help="Output PNG file name")
    ap.add_argument("--title", default="Time-Based Power Trace (500 ps resolution)", help="Plot title")
    ap.add_argument("--xlabel", default="Time (ns)", help="X-axis label")
    ap.add_argument("--ylabel", default="Power (W)", help="Y-axis label")
    ap.add_argument("--color", default="blue", help="Line color (name or hex)")
    args = ap.parse_args()

    times = []
    powers = []
    with open(args.data, "r") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) < 2:
                continue
            try:
                t = float(parts[0])
                p = float(parts[1])
            except ValueError:
                continue
            times.append(t)
            powers.append(p)

    plt.figure(figsize=(10, 6))
    plt.plot(times, powers, color=args.color, lw=1.2)  # Custom color + slightly thicker line
    plt.title(args.title, fontsize=16)
    plt.xlabel(args.xlabel, fontsize=14)
    plt.ylabel(args.ylabel, fontsize=14)
    plt.tick_params(axis='both', which='major', labelsize=12)  # Larger tick labels
    plt.grid(True, alpha=0.4)  # Lighter grid lines
    plt.tight_layout()
    plt.savefig(args.out_png, dpi=300)
    print(f"Plot saved to {args.out_png}")

if __name__ == "__main__":
    main()

