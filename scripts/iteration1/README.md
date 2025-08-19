# Iteration 1 – Power Trace Scripts

This directory contains the **first iteration** of the power trace generation scripts developed for the project *RTL-to-Layout Design and Power Side-Channel Vulnerability Evaluation*.  

Iteration 1 represents the initial attempt at estimating dynamic power from layout-level data and standard-cell library information.

---

## Overview

- **Goal:**  
  To compute a time-based power trace by assigning an energy cost to every net toggle in a simulation.  

- **Approach:**  
  - Extract per-net capacitance from the post-layout files.  
  - Combine this with the standard-cell library information for switching power.  
  - Calculate the energy for each toggle based on the dynamic power formula

- **Output:**  
  A CSV file mapping **timestamp → estimated dynamic power**, representing the simulated power consumption over time.

---

## Contents

- `dynamic_power_iter1.py`  
  Main script for parsing parasitic data, cell power models, and VCD toggles to calculate per-toggle energy.

- `utils/`  
  Helper functions for file parsing (SPEF, LIB, VCD).

- Example input files:  
  - **VCD** (switching activity from gate-level simulation)  
  - **SPEF** (parasitic capacitance data)  
  - **LIB** (standard-cell power models)

---

## Limitations

- Capacitance calculation was basic and did not fully capture fanout input contributions.  
- Some toggle events were missed due to naming mismatches between VCD and SPEF.  
- As a result, generated traces were functional but not accurate enough for correlation-based power analysis.

---

## Usage

1. Place required input files (VCD, SPEF, LIB) in the working directory.  
2. Run the script:  

   ```bash
   python3 dynamic_power.py

