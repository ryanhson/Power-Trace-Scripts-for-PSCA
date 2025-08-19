# Examples – Iteration 2

This directory shows how to run the **second iteration** of the power-trace generation flow.  
The focus here is on a simple, step-by-step run of the flow (not deep technical details).

---

## 1) Run the OpenROAD Flow (Nangate45)

Start from your RTL and run the OpenROAD Flow Scripts (ORFS) on the **Nangate45** platform to produce a placed-and-routed design and the layout-level netlist.  
*(Assumed knowledge; steps are not covered here.)*

---

## 2) Simulate the Layout-Level Netlist

Use Icarus Verilog to simulate the post-layout netlist and produce a VCD:

```bash
iverilog -gspecify -ginterconnect -o layout_sim 6_final.v aes_layout_tb.v NangateOpenCellLibrary.v tapcell_dummy.v
vvp layout_sim

---

## 3) Generate a Power Trace (Iteration 2)

Run the Iteration-2 dynamic power script on the VCD to produce a time-based power trace CSV:

# Uses aes_layout_sim.vcd by default, or pass a VCD path explicitly
python3 dynamic_power.py            # default input: aes_layout_sim.vcd
# or
python3 dynamic_power.py path/to/your.vcd

The script writes power_trace_100ps.csv with columns Time (ns),Power (W).

---

## 4) (Optional) Convert CSV → .data

If you need .data files (time in ps, plain floats, no headers) for downstream tooling:
python3 csv_to_data_conv.py

    Expects input CSVs in power_trace_data/ and writes .data files to power_trace_data_files/.
    Converts ns → ps and formats numbers without scientific notation.

---

## 5) (Optional) Plot a Trace

python3 plot_power_trace.py power_trace_100ps.csv

---

Batch / Dataset Scripts

Some example scripts here are meant to run the flow many times to build large datasets:

    run_1000_sim_to_CSV.py – Compiles and runs the simulation repeatedly (default 1000 runs), generates VCDs, and invokes dynamic_power.py each time to produce per-run CSVs in power_trace_data/. It also manages plaintext inputs and organizes outputs. 

    batch_plot.sh – Convenience helper to plot many CSVs at once (one PNG per CSV).

Note: These batch scripts are intended for producing lots of data (hundreds/thousands of traces). Expect significant runtime and disk usage.

---

Files in This Folder

    dynamic_power.py — Iteration-2 power estimator that reads parasitics/library + VCD and writes power_trace_100ps.csv. 

    csv_to_data_conv.py — Converts CSV traces in power_trace_data/ to .data format in power_trace_data_files/. 

    plot_power_trace.py — Plots a CSV power trace to power_trace_plot.png. 

    run_1000_sim_to_CSV.py — End-to-end batch runner for generating many traces automatically. 

    batch_plot.sh — Example shell script for plotting many CSVs quickly
