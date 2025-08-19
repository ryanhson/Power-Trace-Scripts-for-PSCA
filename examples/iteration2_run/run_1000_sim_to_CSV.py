import os
import shutil
import subprocess
import random

NUM_RUNS = 1000

def generate_unique_plaintext():
    used = set()
    if os.path.exists("plaintexts.txt"):
        with open("plaintexts.txt", "r") as f:
            used = {line.strip().lower() for line in f}

    while True:
        plaintext = ''.join(random.choices("0123456789abcdef", k=32))
        if plaintext not in used:
            break

    # Save plaintext to current_plaintext.txt for the testbench
    with open("current_plaintext.txt", "w") as f:
        f.write(plaintext + "\n")

    # Log plaintext to master list
    with open(os.path.join("outputs", "plaintexts.txt"), "a") as f:
        f.write(plaintext + "\n")

    return plaintext

# 1. Compile the Verilog design and testbench using Icarus Verilog
compile_cmd = [
    "iverilog", "-gspecify", "-ginterconnect", 
    "-o", "layout_sim",
    "6_final.v", "aes_automatic_tb.v",
    "NangateOpenCellLibrary.v", "tapcell_dummy.v"
]

# 2. Create output directories if they don't exist
os.makedirs("VCD_simulations", exist_ok=True)
os.makedirs("power_trace_data", exist_ok=True)
os.makedirs("outputs", exist_ok=True)

# 3. Clear log files
for fname in ["plaintexts.txt", "ciphertexts.txt", "key_outs.txt"]:
    open(os.path.join("outputs", fname), "w").close()
print("Cleared old log files for plaintexts and keys.")

# 4. Run 1000 simulation iterations
for i in range(1, NUM_RUNS + 1):
    # Generate new unique plaintext and save for testbench
    plaintext = generate_unique_plaintext()

    print(f"[{i}/{NUM_RUNS}] Using plaintext: {plaintext}")

    # Remove th old layout_sim
    subprocess.run(["rm", "layout_sim"])

    # Re-compile for this plaintext
    subprocess.run(compile_cmd, check=True)

    # Run the simulation
    subprocess.run(["vvp", "layout_sim"], check=True)

    # Move the VCD
    vcd_filename = f"sim_{i:04d}.vcd"
    src_path = "aes_layout_sim.vcd"
    dst_path = os.path.join("VCD_simulations", vcd_filename)

    if os.path.exists(src_path):
        shutil.move(src_path, dst_path)
        print(f"[{i}] VCD saved as: {vcd_filename}")
    else:
        print(f"Warning: VCD not found after run {i}")

# 5. Run dynamic power analysis on each VCD
spef_file = "6_final.spef"
lib_file = "NangateOpenCellLibrary_slow_ccs.lib"
default_csv = "power_trace_100ps.csv"

for i in range(1, NUM_RUNS + 1):
    vcd_path = os.path.join("VCD_simulations", f"sim_{i:04d}.vcd")
    csv_path = os.path.join("power_trace_data", f"trace_{i:04d}.csv")

    print(f"[Power Analysis] Running on {vcd_path}...")

    # Run dynamic_power.py with the VCD file as input
    subprocess.run(["python3", "dynamic_power.py", vcd_path], check=True)

    # Move power_trace.csv to final location
    if os.path.exists("power_trace_100ps.csv"):
        shutil.move("power_trace_100ps.csv", csv_path)
        print(f"[Power Analysis] Saved: {csv_path}")
    else:
        print(f"Warning: power_trace_100ps.csv not found after run {i}")


print("\nAll simulations and power traces completed.")
print("Check: VCD_simulations/, power_trace_data/, and *_out.txt logs.")
