# Power-Trace-Scripts-for-PSCA

This repository contains scripts and example workflows developed as part of the research project  
**RTL-to-Layout Design and Power Side-Channel Vulnerability Evaluation**.  

The overarching goal of this work is to build an **open-source infrastructure** for generating time-based power traces of cryptographic hardware designs, enabling **power side-channel analysis (PSCA)** at the pre-silicon stage.  

---

## Motivation

While encryption algorithms are mathematically secure, their **hardware implementations** can leak sensitive information through side channels such as power consumption. By examining the relationship between power traces and data processed inside a chip, attackers can sometimes recover secret keys.  

The aim of this project is to evaluate such vulnerabilities **before fabrication** using only open-source tools. This avoids costly post-silicon testing and gives hardware designers the ability to identify and address side-channel weaknesses early in the design flow.

---

## Dependencies

This project relies on the following open-source tools:

- **OpenROAD Flow Scripts** – RTL-to-layout design flow  
  [OpenROAD Flow Scripts](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts)

- **Icarus Verilog (iVerilog)** – Gate-level and layout-level simulation  
  [Icarus Verilog](https://github.com/steveicarus/iverilog)

- **CPA Side-Channel Analysis Tool** – Correlation Power Analysis testing framework  
  [CPA Tool (NYUAD)](https://github.com/DfX-NYUAD/CPA/tree/master)

Ensure these tools are installed and working on your system before using the scripts in this repository.

---

## Repository Structure

Power-Trace-Scripts-for-PSCA/
│
├── scripts/ # Core Python scripts for each iteration
│ ├── iteration1/ # First version of power-trace generator
│ ├── iteration2/ # Improved capacitance handling and toggle alignment
│ ├── iteration3/ # Built-in OpenROAD power reporting
│ └── cpa_prep/ # Scripts for extracting peak values for CPA testing
│
├── examples/ # Example workflows for running each iteration
│ ├── iteration1/ # Example flow for Iteration 1
│ ├── iteration2/ # Example flow for Iteration 2
│ └── iteration3/ # Example flow for Iteration 3
│ 
│
└── README.md # This file


---

## Work in Progress

This project is **not yet complete**. Current limitations include:

- Generated power traces are **not fully accurate** for real CPA recovery.  
- More refinement is needed in parasitic extraction, activity mapping, and per-toggle modeling.  
- Compatibility with existing side-channel analysis suites is under development.

Despite these limitations, the repository provides a **foundation** for pre-silicon side-channel analysis using an entirely open-source flow.

---

## Usage Overview

Each iteration directory (`scripts/` and `examples/`) contains its own `README.md` with details on how to run that part of the flow.  

In short, the workflow is:

1. Run **OpenROAD** on your RTL design (using Nangate45 in these examples).  
2. Simulate the layout-level netlist with **iVerilog** to produce VCD switching activity.  
3. Use the provided scripts to generate time-based power traces (CSV or `.data`).  
4. Prepare and analyze traces with the **CPA tool**.

---

## Future Work

- Improve accuracy of power modeling by refining parasitic and library usage.  
- Add support for direct trace export in formats expected by CPA frameworks.  
- Validate the traces with actual correlation power analysis experiments.  
- Extend to other technology libraries beyond Nangate45.

---

## Acknowledgments

This work was carried out as part of undergraduate research in the Department of Electrical and Computer Engineering at the University of Delaware.  

