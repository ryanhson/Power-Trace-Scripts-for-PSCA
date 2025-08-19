# Examples – Iteration 1

This directory contains example files and scripts showing how to run the **first iteration** of the power trace generation flow.

---

## Running the Flow

1. **Run the OpenROAD Flow Scripts (ORFS):**  
   Start with an RTL design and run it through the OpenROAD flow using the **Nangate45 platform**.  
   (This step is assumed to be familiar to the user and is not explained here.)

2. **Simulate the Layout-Level Netlist:**  
   Use Icarus Verilog to simulate the placed-and-routed design. Example command:

   ```bash
   iverilog -gspecify -ginterconnect -o layout_sim 6_final.v aes_layout_tb.v NangateOpenCellLibrary.v tapcell_dummy.v
   vvp layout_sim
This generates a VCD file containing switching activity for the design.

3. Generate Power Traces:
Run the dynamic_power.py script on the VCD output to produce a CSV file containing the time-based power trace.

4. Convert and Plot (Optional):

Use csv_to_data_conv.py to convert CSV traces into .data format.

Use plot_power_trace.py to produce visual plots of the power traces.

Batch Scripts
Some example scripts in this folder are designed to automate the process for many runs:
    run_1000_sim_to_CSV.py – Runs the simulation and power analysis repeatedly (e.g., 1000 times) with different plaintext inputs, saving the resulting traces.
    batch_plot.sh – Generates plots for many CSV files at once.
These scripts are useful when building large datasets of traces for analysis.
