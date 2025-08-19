#!/usr/bin/env python3
"""
Generate a time-based power trace from:
  - VCD switching activity (per-signal toggles over time)
  - Energy-per-toggle data (CSV)

Output format: two columns "<time_ns> <power_W>" with fixed 0.5 ns bins.
"""

import argparse
import csv
import math
import re
from collections import defaultdict

# ------------------------
# Helpers
# ------------------------

_TS_UNITS = {
    "s": 1.0,
    "ms": 1e-3,
    "us": 1e-6,
    "ns": 1e-9,
    "ps": 1e-12,
    "fs": 1e-15,
}

def parse_timescale(header_lines):
    """Parse $timescale ... $end in the VCD header and return seconds-per-tick."""
    # The VCD can emit:
    # $timescale
    #   1ps
    # $end
    ts_idx = None
    for i, line in enumerate(header_lines):
        if "$timescale" in line:
            ts_idx = i
            break
    if ts_idx is None:
        # Default to 1 ns if not specified (unlikely for real VCDs)
        return 1e-9

    # Expect the next non-$end line to hold "<value><unit>", e.g. "1ps"
    j = ts_idx + 1
    while j < len(header_lines):
        tok = header_lines[j].strip()
        if tok == "$end":
            break
        # Examples: "1ps", "10 ns", "\t1ps"
        m = re.match(r"^\s*([0-9]+)\s*([a-zA-Z]+)\s*$", tok)
        if m:
            val = int(m.group(1))
            unit = m.group(2).lower()
            if unit not in _TS_UNITS:
                raise ValueError(f"Unknown timescale unit in VCD: {unit}")
            return val * _TS_UNITS[unit]
        j += 1
    raise ValueError("Malformed $timescale section in VCD.")

def load_var_table(header_lines):
    """
    Build maps:
      - sym -> (ref_name, width)
      - ref_name -> sym
    from $var lines, until $enddefinitions.
    """
    sym_to_ref = {}
    ref_to_sym = {}
    width_by_sym = {}
    var_re = re.compile(r"^\$var\s+\S+\s+(\d+)\s+(\S+)\s+(.+?)\s+\$end")
    for line in header_lines:
        if line.startswith("$var"):
            m = var_re.match(line.strip())
            if not m:
                continue
            width = int(m.group(1))
            sym = m.group(2)
            ref = m.group(3)
            # Strip surrounding escapes for VCD-escaped refs like "\w[2][31]"
            ref = ref.strip()
            sym_to_ref[sym] = (ref, width)
            ref_to_sym[ref] = sym
        if "$enddefinitions" in line:
            break
    return sym_to_ref, ref_to_sym

def sanitize_ref(ref):
    """Normalize a VCD reference for matching to CSV names (best-effort)."""
    # Remove leading hierarchical separators like top-level '/'
    r = ref.lstrip('/')
    # Remove VCD escape backslashes used for special identifiers
    if r.startswith("\\"):
        # VCD escaped identifiers end at the next whitespace per standard;
        # here we already have the token split by spaces in load_var_table.
        r = r[1:]
    return r

def load_energy_map(csv_path):
    """
    Load energy-per-toggle CSV with columns:
        cell_name,E_toggle_J
    Returns:
        energy_by_name: dict[str, float]
        avg_energy: float (used as fallback if desired)
    """
    energy_by_name = {}
    total = 0.0
    count = 0
    with open(csv_path, newline="") as f:
        r = csv.reader(f)
        header = next(r, None)
        # Flexible header handling
        if header and len(header) >= 2:
            # Find likely columns by name
            try:
                name_idx = header.index("cell_name")
                e_idx = header.index("E_toggle_J")
            except ValueError:
                # fallback to first two columns
                name_idx, e_idx = 0, 1
        else:
            name_idx, e_idx = 0, 1
            if header:
                # Header might be part of data if malformed; handle below
                pass
        # Reset reader if we consumed header wrongly
        if header and not header or (header and not isinstance(header, list)):
            f.seek(0)
            r = csv.reader(f)

        for row in r:
            if not row or len(row) < 2:
                continue
            name = row[name_idx].strip()
            try:
                e = float(row[e_idx])
            except ValueError:
                continue
            energy_by_name[name] = e
            total += e
            count += 1
    avg = (total / count) if count else 0.0
    return energy_by_name, avg

def load_signal_to_name_map(map_csv):
    """
    Optional mapping file CSV with columns:
        signal,cell_name
    to map a VCD reference (signal) -> a name present in the energy CSV.
    """
    sig2name = {}
    if not map_csv:
        return sig2name
    with open(map_csv, newline="") as f:
        r = csv.reader(f)
        header = next(r, None)
        if header and len(header) >= 2:
            try:
                s_idx = header.index("signal")
                n_idx = header.index("cell_name")
            except ValueError:
                s_idx, n_idx = 0, 1
        else:
            s_idx, n_idx = 0, 1
        for row in r:
            if len(row) < 2:
                continue
            sig = row[s_idx].strip()
            name = row[n_idx].strip()
            sig2name[sig] = name
    return sig2name

def hamming_distance(a, b):
    """Return Hamming distance between two equal-length bitstrings (as str of 0/1)."""
    if len(a) != len(b):
        # pad shorter with leading zeros (LSB at right in VCD 'b' values)
        if len(a) < len(b):
            a = a.zfill(len(b))
        else:
            b = b.zfill(len(a))
    return sum(ch1 != ch2 for ch1, ch2 in zip(a, b))

# ------------------------
# Main processing
# ------------------------

def compute_trace(vcd_path, energy_csv, out_path, bin_ps=500.0, map_csv=None,
                  count_xz=False, vector_mode="hamming", fallback="mean"):
    """
    vcd_path: path to VCD
    energy_csv: path to CSV with cell_name,E_toggle_J
    out_path: output .data file (time_ns power_W)
    bin_ps: bin width in picoseconds (default 500 ps => 0.5 ns)
    map_csv: optional mapping CSV "signal,cell_name"
    count_xz: if True, count transitions involving x/z as toggles (default False)
    vector_mode: 'hamming' (count per-bit toggles) or 'any' (count as 1 if any bit changes)
    fallback: 'mean' to use mean energy if no match; 'zero' to ignore unmatched signals
    """
    # Load energy table
    energy_by_name, avg_energy = load_energy_map(energy_csv)
    if fallback == "mean":
        fallback_energy = avg_energy
    else:
        fallback_energy = 0.0

    # Optional mapping: signal(ref) -> energy name
    sig_to_name = load_signal_to_name_map(map_csv)

    # Read VCD header to $enddefinitions
    header_lines = []
    with open(vcd_path, "r", errors="ignore") as f:
        for line in f:
            header_lines.append(line.rstrip("\n"))
            if "$enddefinitions" in line:
                break

    sp_tick = parse_timescale(header_lines)  # seconds per VCD tick
    sym_to_ref, _ = load_var_table(header_lines)

    # Precompute energy per signal reference (best-effort mapping)
    # Strategy:
    #   - Try exact ref in energy_by_name
    #   - Try sanitized ref in energy_by_name
    #   - Try map_csv (signal -> name -> energy)
    #   - Fallback policy
    energy_by_ref = {}
    for sym, (ref, width) in sym_to_ref.items():
        ref_clean = sanitize_ref(ref)
        e = None
        if ref in energy_by_name:
            e = energy_by_name[ref]
        elif ref_clean in energy_by_name:
            e = energy_by_name[ref_clean]
        elif ref in sig_to_name and sig_to_name[ref] in energy_by_name:
            e = energy_by_name[sig_to_name[ref]]
        elif ref_clean in sig_to_name and sig_to_name[ref_clean] in energy_by_name:
            e = energy_by_name[sig_to_name[ref_clean]]
        else:
            e = fallback_energy
        energy_by_ref[ref] = e

    # State per symbol
    prev_scalar = {}  # sym -> '0'/'1'/'x'/'z'
    prev_vector = {}  # sym -> bitstring ('0101...')
    width_by_sym = {s: w for s, (_, w) in sym_to_ref.items()}

    # Accumulator: bin_index -> total energy (J) in that bin
    J_bins = defaultdict(float)

    # Parse the value change section
    current_time_ticks = 0
    current_bin = 0
    bin_ticks = int(round((bin_ps * 1e-12) / sp_tick))

    if bin_ticks <= 0:
        raise ValueError(f"Bin size {bin_ps} ps is smaller than VCD resolution; "
                         f"timescale={sp_tick} s per tick")

    def add_energy_at_time(ticks, energy_J):
        b = ticks // bin_ticks
        J_bins[b] += energy_J

    scalar_re = re.compile(r"^[01xzXZ](\S+)$")
    vector_re = re.compile(r"^[bB]([01xzXZ]+)\s+(\S+)$")
    real_re   = re.compile(r"^[rR]([+-]?\d+(?:\.\d*)?)\s+(\S+)$")

    with open(vcd_path, "r", errors="ignore") as f:
        # Skip header lines already read
        for _ in header_lines:
            next(f, None)

        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if line[0] == "#":
                # time advance
                try:
                    current_time_ticks = int(line[1:])
                except ValueError:
                    continue
                continue

            # scalar change? "0<sym>" or "1<sym>" or "x<sym>" or "z<sym>"
            m = scalar_re.match(line)
            if m:
                sym = m.group(1)
                new = line[0].lower()  # '0','1','x','z'
                old = prev_scalar.get(sym)
                toggles = 0
                if old is not None:
                    if (old in "01" and new in "01" and old != new):
                        toggles = 1
                    elif count_xz and old != new:
                        toggles = 1
                prev_scalar[sym] = new
                if toggles:
                    ref, _ = sym_to_ref.get(sym, (None, 1))
                    if ref is None:
                        continue
                    e = energy_by_ref.get(ref, fallback_energy)
                    add_energy_at_time(current_time_ticks, e * toggles)
                continue

            # vector change? "b1010 <sym>"
            m = vector_re.match(line)
            if m:
                bits = m.group(1).lower()
                sym  = m.group(2)
                # Replace x/z with 0 if counting xz, otherwise ignore those toggles
                if not count_xz and any(ch in "xz" for ch in bits):
                    prev_vector[sym] = bits  # update state but don't count
                    continue
                old = prev_vector.get(sym)
                toggles = 0
                if old is not None:
                    if vector_mode == "hamming":
                        # normalize unknowns
                        a = bits.replace("x", "0").replace("z", "0")
                        b = old.replace("x", "0").replace("z", "0")
                        # pad shorter with zeros on the left
                        if len(a) < len(b):
                            a = a.zfill(len(b))
                        elif len(b) < len(a):
                            b = b.zfill(len(a))
                        toggles = sum(ch1 != ch2 for ch1, ch2 in zip(a, b))
                    else:
                        toggles = int(bits != old)
                prev_vector[sym] = bits
                if toggles:
                    ref, width = sym_to_ref.get(sym, (None, 1))
                    if ref is None:
                        continue
                    e = energy_by_ref.get(ref, fallback_energy)
                    add_energy_at_time(current_time_ticks, e * toggles)
                continue

            # real change (ignored)
            m = real_re.match(line)
            if m:
                continue

            # Unknown line type -> ignore

    # Write output .data: "time_ns power_W"
    bin_dt_s = bin_ps * 1e-12
    max_bin = int(max(J_bins.keys(), default=0))
    with open(out_path, "w", newline="") as out:
        for b in range(max_bin + 1):
            t_ns = (b * bin_dt_s) * 1e9
            p_w = (J_bins.get(b, 0.0)) / bin_dt_s
            # Match example format: one space, time then value
            out.write(f"{t_ns:.1f} {p_w:.8g}\n")

def main():
    ap = argparse.ArgumentParser(description="Create time-based power trace from VCD and energy/toggle data.")
    ap.add_argument("--vcd", required=True, help="Input VCD file")
    ap.add_argument("--energy-csv", required=True, help="CSV with columns: cell_name,E_toggle_J")
    ap.add_argument("--out", default="trace.data", help="Output .data file (default: trace.data)")
    ap.add_argument("--bin-ps", type=float, default=500.0, help="Bin width in picoseconds (default: 500 ps = 0.5 ns)")
    ap.add_argument("--map-csv", help='Optional CSV "signal,cell_name" to map VCD refs to energy names')
    ap.add_argument("--count-xz", action="store_true", help="Count transitions to/from x/z as toggles")
    ap.add_argument("--vector-mode", choices=["hamming", "any"], default="hamming",
                    help="Vector toggle counting: per-bit Hamming (default) or 1-per-change")
    ap.add_argument("--fallback", choices=["mean", "zero"], default="mean",
                    help="Energy to use when a VCD signal has no match: mean (default) or zero")
    args = ap.parse_args()

    compute_trace(
        vcd_path=args.vcd,
        energy_csv=args.energy_csv,
        out_path=args.out,
        bin_ps=args.bin_ps,
        map_csv=args.map_csv,
        count_xz=args.count_xz,
        vector_mode=args.vector_mode,
        fallback=args.fallback,
    )

if __name__ == "__main__":
    main()
