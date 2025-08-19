# Iteration 2 – Power Trace Scripts

This directory contains the **second iteration** of the power trace generation scripts developed for the project *RTL-to-Layout Design and Power Side-Channel Vulnerability Evaluation*.  

Iteration 2 builds on the first version by refining capacitance calculations and addressing toggle mismatches, resulting in more accurate dynamic power traces.

---

## Overview

- **Goal:**  
  To improve the accuracy of time-based power traces by correcting shortcomings in the first iteration.  

- **Approach:**  
  - Enhanced the load capacitance calculation by ensuring all fanout input contributions were included.  
  - Corrected mismatches between net names in the VCD (switching activity) and SPEF (parasitics), allowing more complete coverage of toggles.  
  - Produced a more realistic mapping of toggling events to their corresponding load capacitances.  

- **Output:**  
  A CSV file with higher-fidelity **timestamp → dynamic power** data, suitable for preliminary side-channel analysis tests.

---

## Contents

- `dynamic_power_iter2.py`  
  Main script with improved capacitance extraction and toggle alignment logic.

- `utils/`  
  Updated helper functions for parsing SPEF, LIB, and VCD files.

- Example input files:  
  - **VCD** (gate-level switching activity)  
  - **SPEF** (parasitic capacitance data)  
  - **LIB** (standard-cell power models)

---

## Improvements Over Iteration 1

- Added **fanout input capacitances** to the total net capacitance calculation.  
- Fixed **toggle mismatches** caused by naming inconsistencies across files.  
- Resulting power traces captured more events and displayed better alignment with expected simulation behavior.  

---

## Limitations

- Although more accurate than Iteration 1, discrepancies in trace fidelity remained due to simplifications in parasitic handling.  
- Dynamic power values were closer to realistic estimates, but traces were still not fully compatible with correlation power analysis (CPA) tools.  

---

## Usage

1. Place required input files (VCD, SPEF, LIB) in the working directory.  
2. Run the script:  

   ```bash
   python3 dynamic_power.py

