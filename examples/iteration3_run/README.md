# Examples – Iteration 3

This directory shows how to run the **third iteration** of the power-trace generation flow.  
This iteration differs from the previous ones by leveraging **OpenROAD’s built-in power reporting** to calculate energy per toggle, which is then combined with VCD switching activity to form realistic time-based power traces.

---

## 1) Run the OpenROAD Flow (Nangate45)

Start from your RTL and run the OpenROAD Flow Scripts (ORFS) on the **Nangate45** platform to produce a placed-and-routed design and the layout-level netlist.  
*(Assumed knowledge; steps are not covered here.)*

---

## 2) Obtain a Power Report from OpenROAD

After generating the layout (`6_final.odb`) and related outputs, open OpenROAD and run:

```tcl
read_db ~/6_final.odb
read_liberty ~/NangateOpenCellLibrary_slow_ccs.lib
read_verilog ~/6_final.v
link_design aes
read_sdc ~/6_final.sdc
read_spef ~/6_final.spef
report_power -instances > power_report.txt

---

## 3) Convert to Energy per Toggle

Run the provided script to convert power_report.txt into an energy-per-toggle CSV:
    python3 energy_per_toggle.py -i power_report.txt -o energy_per_toggle.csv --period-ns 10.0 --activity 0.5

    --period-ns sets the assumed clock period (default: 10 ns).

    --activity sets the toggle activity factor (default: 0.5).

    Output: energy_per_toggle.csv with columns [cell_name,E_toggle_J].

---

## 4) Generate a Power Trace

Use the energy-per-toggle data and your simulation VCD to create a .data trace:
    python3 vcd_to_power_trace.py --vcd aes_layout_sim.vcd --energy-csv energy_per_toggle.csv --out trace.data --bin-ps 500

    --bin-ps sets the bin size (default: 500 ps = 0.5 ns).

    Output: trace.data with two columns: <time_ns> <power_W>.

---

## 5) (Optional) Plot the Trace

To visualize a .data power trace:
    python3 plot_power_trace.py --data trace.data --out-png trace_plot.png

This produces trace_plot.png. 

---

Batch Script

    batch_vcd_to_data.sh – Convenience shell script to run the VCD-to-trace conversion for many files at once.

---

Files in This Folder

    energy_per_toggle.py — Converts an OpenROAD report_power output into per-toggle energy values. 

    vcd_to_power_trace.py — Combines toggle activity (VCD) with energy_per_toggle.csv to produce .data traces. 

    plot_power_trace.py — Plots .data traces as PNG figures. 

    batch_vcd_to_data.sh — Example script for batch processing of VCD files.

---

Notes

    This iteration relies on OpenROAD’s built-in power analysis rather than manually calculating capacitances.

    The generated traces are generally more consistent and easier to reproduce than in earlier iterations.

    For large datasets, combine this iteration’s workflow with batch scripts to automate conversion across many VCDs.
