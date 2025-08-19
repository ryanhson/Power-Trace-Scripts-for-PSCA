import os
import pandas as pd

# Input and output directories
input_dir = "power_trace_data"
output_dir = "power_trace_data_files"

# Create output directory if it doesn't exist
os.makedirs(output_dir, exist_ok=True)

# Iterate over all CSV files
for filename in os.listdir(input_dir):
    if filename.endswith(".csv"):
        input_path = os.path.join(input_dir, filename)
        output_filename = filename.replace(".csv", ".data")
        output_path = os.path.join(output_dir, output_filename)

        # Read CSV
        df = pd.read_csv(input_path)

        # Convert time from ns to ps
        df["Time (ns)"] = df["Time (ns)"] * 1000

        # Write in plain float format, no exponential notation, no header
        with open(output_path, "w") as f:
            for _, row in df.iterrows():
                time_ps = f"{row['Time (ns)']:.1f}"  # 1 decimal place
                power = f"{row['Power (W)']:.12f}".rstrip("0").rstrip(".")  # remove trailing zeros
                f.write(f"{time_ps} {power}\n")

print("Conversion complete.")

