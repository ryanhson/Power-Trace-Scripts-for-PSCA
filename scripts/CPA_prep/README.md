# CPA Preparation – Peak Power Extraction

This directory contains scripts that prepare simulation output data for **Correlation Power Analysis (CPA)** testing.  
Both scripts extract the **peak dynamic power value** from each trace within a specified time window, then format the results into `.data` files suitable for CPA tools.

---

## Overview

- **Goal:**  
  To reduce full time-based power traces into a single representative value (the maximum dynamic power in a given interval) for each trace.  
  These peak values serve as input data for CPA side-channel analysis.

- **Approach:**  
  - Each script iterates through all `.data` files in a directory.  
  - For each file, it finds the maximum power value in the user-specified time range.  
  - Results are written into new `.data` files, one value per trace.  

- **Output:**  
  - A `.data` file containing peak values for all traces.  
  - In some cases, an additional file with filenames logged alongside peak values.

---

## Contents

- `interval_peak_extractor.py` :contentReference[oaicite:0]{index=0}  
  - Input: Directory of `.data` files with columns `[time_ns power_W]`.  
  - Output: A `.data` file with one peak value per trace (no filenames).  
  - Example:  

    ```bash
    python3 interval_peak_extractor.py \
        --data-dir ./power_trace_data \
        --start-ns 240.0 \
        --end-ns 250.0 \
        --out peak_results.data
    ```

- `peak_time_extractor_directory.py` :contentReference[oaicite:1]{index=1}  
  - Input: Directory of `.data` files with columns `[time_ps power_W]`.  
  - Output:  
    1. File with filenames logged alongside peak values.  
    2. File with only peak values (for CPA input).  
  - Example:  

    ```bash
    python3 peak_time_extractor_directory.py \
        ./power_trace_data \
        243 252 \
        peak_results_logged.txt \
        peak_results.data
    ```

---

## Usage Notes

- Ensure all `.data` files are in the specified input directory.  
- The time interval must be provided in **nanoseconds** for both scripts.  
  - `interval_peak_extractor.py` interprets times directly as ns.  
  - `peak_time_extractor_directory.py` converts ns to ps internally.  
- The output `.data` file can be used directly by CPA testing tools.

---

## Notes

These scripts represent the **final stage** of the project’s data preparation pipeline.  
They transform high-resolution time-based traces into compact per-trace peak values, enabling efficient CPA simulations and testing of side-channel leakage.  

