# Iteration 3 – Power Trace Scripts

This directory contains the **third iteration** of the power trace generation scripts developed for the project *RTL-to-Layout Design and Power Side-Channel Vulnerability Evaluation*.  

Iteration 3 transitioned from manual per-toggle calculations to using the built-in power reporting features available in the open-source RTL-to-layout flow, making the process more efficient and standardized.

---

## Overview

- **Goal:**  
  To streamline power trace generation by relying on the open-source flow’s built-in power estimation capabilities rather than manual calculations.  

- **Approach:**  
  - Used the RTL-to-layout flow’s built-in reporting to extract per-cell and per-net power usage.  
  - Mapped the reported power values to simulation time windows.  
  - Generated time-based power traces without requiring extensive parsing of parasitics and library data.  

- **Output:**  
  A CSV file containing **timestamp → dynamic power** data, created using the flow’s internal power analysis engine.

---

## Contents

- `dynamic_power_iter3.py`  
  Script for invoking the open-source flow’s power reporting and formatting its output into a power trace.  

- Example input files:  
  - **Gate-level netlist** with layout annotations  
  - **VCD** (switching activity from simulation)  
  - **Library and parasitic files** as required by the flow’s power analysis tool  

---

## Improvements Over Iteration 2

- Eliminated manual capacitance calculation and toggle alignment logic.  
- Directly leveraged the open-source flow’s built-in power analysis for more consistent and standardized results.  
- Significantly reduced complexity of the scripts while improving compatibility with side-channel analysis tools.  

---

## Limitations

- Trace accuracy is limited by the fidelity of the built-in power reporting engine.  
- Some per-toggle granularity is abstracted away, potentially reducing fine detail compared to manual calculations.  

---

## Usage

1. Prepare the post-layout design files (netlist, parasitics, library, VCD).  
2. Run the script:  

   ```bash
   python3 vcd_to_power_trace.py

