#!/bin/bash

# Directories
VCD_DIR="../VCD_simulations3"
OUT_DIR="power_trace_data"
ENERGY_CSV="energy_per_toggle.csv"
BIN_PS=500

# Ensure output directory exists
mkdir -p "$OUT_DIR"

# Loop over all VCD files
for vcd_file in "$VCD_DIR"/*.vcd; do
    # Get just the filename without extension
    base_name=$(basename "$vcd_file" .vcd)
    
    # Output .data file path
    out_file="$OUT_DIR/${base_name}.data"
    
    echo "Processing $vcd_file -> $out_file"
    
    python3 vcd_to_power_trace.py \
        --vcd "$vcd_file" \
        --energy-csv "$ENERGY_CSV" \
        --out "$out_file" \
        --bin-ps "$BIN_PS" \
        --fallback mean
done

echo "All VCD files processed."
