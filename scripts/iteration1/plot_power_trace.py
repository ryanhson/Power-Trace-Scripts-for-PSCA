import sys
import pandas as pd
import matplotlib.pyplot as plt

if len(sys.argv) != 2:
    print("Usage: python3 plot_power_trace.py <csv_file>")
    sys.exit(1)

csv_path = sys.argv[1]
df = pd.read_csv(csv_path)

# Plot the power trace
plt.figure(figsize=(12, 5))
plt.plot(df["Time (ns)"], df["Power (W)"], linewidth=0.7)
plt.title("Time-Based Power Trace (100 ps resolution)")
plt.xlabel("Time (ns)")
plt.ylabel("Power (W)")
plt.grid(True)
plt.tight_layout()

# Save the plot
plot_path = "power_trace_plot.png"
plt.savefig(plot_path)
plt.close()
