#!/bin/bash

# Create output directory if it doesn't exist
mkdir -p power_traces

# Initialize counter
counter=1

# Loop over each CSV file
for file in power_trace_data/*.csv; do
    echo "Processing $file..."

    # Run the Python script with CSV file as argument
    python3 plot_power_trace.py "$file"

    # Format counter with leading zeros (e.g., 001, 002)
    formatted_counter=$(printf "%03d" $counter)

    # Rename and move the output PNG
    mv power_trace_plot.png "power_traces/power_trace_plot_${formatted_counter}.png"

    # Increment counter
    ((counter++))
done

echo "All plots saved to power_traces/"

