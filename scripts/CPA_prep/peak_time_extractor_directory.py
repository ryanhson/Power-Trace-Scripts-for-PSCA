#!/usr/bin/env python3
import os
import sys
import glob
import re

"""
Usage example(Not to forget to change the path):
python3 peak_time_extractor_directory.py \
power_traces_AES_nyu_full_library_HHH_800/power_traces/ \
243 252 peak_values_full_library_HHH_800_traces_t243_t252_logged.txt \
peak_values_full_library_HHH_800_traces_t243_t252.txt
"""
def extract_trace_number(filename):
    """
    Extracts the trace number from a filename of the form "trace_<number>.data".
    Returns the number as an integer, or a large number if not found (so it sorts at the end).
    """
    base = os.path.basename(filename)
    match = re.search(r'trace_(\d+)\.data', base)
    if match:
        return int(match.group(1))
    else:
        return float('inf')

def get_max_power_from_file(filename, start_ps, end_ps):
    """
    Reads a .data file (times in ps, power in W) and returns the maximum power
    in the given time window (start_ps to end_ps). Returns None if no data is found.
    """
    max_power = None
    with open(filename, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue  # Skip comments and empty lines
            
            parts = line.split()
            if len(parts) < 2:
                continue  # Skip malformed lines
            
            try:
                t = float(parts[0])
                p = float(parts[1])
            except ValueError:
                continue  # Skip lines with conversion errors

            if start_ps <= t <= end_ps:
                if max_power is None or p > max_power:
                    max_power = p
    return max_power

def process_directory(directory, start_ns, end_ns, output_with_names, output_without_names):
    """
    Processes all .data files in the given directory:
      - Converts the provided ns range to ps.
      - Sorts the files by trace number (e.g., trace_1.data, trace_2.data, etc.).
      - Computes the maximum power within the given time window for each file.
      - Writes each result to two output files:
          1. With the filename followed by ' logged' preceding the max value.
          2. With only the max value.
    """
    # Convert nanoseconds to picoseconds (1 ns = 1000 ps)
    start_ps = start_ns * 1000.0
    end_ps = end_ns * 1000.0

    # Find and sort .data files using the extracted trace number
    data_files = glob.glob(os.path.join(directory, '*.data'))
    data_files.sort(key=extract_trace_number)

    with_names_lines = []
    without_names_lines = []
    
    for filepath in data_files:
        max_power = get_max_power_from_file(filepath, start_ps, end_ps)
        file_name = os.path.basename(filepath)
        if max_power is None:
            with_names_lines.append(f"{file_name} logged: No data")
            without_names_lines.append("No data")
        else:
            with_names_lines.append(f"{file_name} logged: {max_power}")
            without_names_lines.append(f"{max_power}")
    
    # Write lines without adding an extra newline at the end.
    with open(output_with_names, 'w') as out_with:
        out_with.write("\n".join(with_names_lines))
        
    with open(output_without_names, 'w') as out_without:
        out_without.write("\n".join(without_names_lines))

if __name__ == "__main__":
    if len(sys.argv) != 6:
        print("Usage: python process_directory.py <directory> <start_ns> <end_ns> <output_with_names> <output_without_names>")
        sys.exit(1)
    
    directory = sys.argv[1]
    start_ns = float(sys.argv[2])
    end_ns = float(sys.argv[3])
    output_with_names = sys.argv[4]
    output_without_names = sys.argv[5]
    
    process_directory(directory, start_ns, end_ns, output_with_names, output_without_names)



# #!/usr/bin/env python3
# import os
# import sys
# import glob
# import re

# def extract_trace_number(filename):
#     """
#     Extracts the trace number from a filename of the form "trace_<number>.data".
#     Returns the number as an integer, or a large number if not found (so it sorts at the end).
#     """
#     base = os.path.basename(filename)
#     match = re.search(r'trace_(\d+)\.data', base)
#     if match:
#         return int(match.group(1))
#     else:
#         return float('inf')

# def get_max_power_from_file(filename, start_ps, end_ps):
#     """
#     Reads a .data file (times in ps, power in W) and returns the maximum power
#     in the given time window (start_ps to end_ps). Returns None if no data is found.
#     """
#     max_power = None
#     with open(filename, 'r') as f:
#         for line in f:
#             line = line.strip()
#             if not line or line.startswith('#'):
#                 continue  # Skip comments and empty lines
            
#             parts = line.split()
#             if len(parts) < 2:
#                 continue  # Skip malformed lines
            
#             try:
#                 t = float(parts[0])
#                 p = float(parts[1])
#             except ValueError:
#                 continue  # Skip lines with conversion errors

#             if start_ps <= t <= end_ps:
#                 if max_power is None or p > max_power:
#                     max_power = p
#     return max_power

# def process_directory(directory, start_ns, end_ns, output_with_names, output_without_names):
#     """
#     Processes all .data files in the given directory:
#       - Converts the provided ns range to ps.
#       - Sorts the files by trace number (e.g., trace_1.data, trace_2.data, etc.).
#       - Computes the maximum power within the given time window for each file.
#       - Writes each result to two output files:
#           1. With the filename preceding the max value.
#           2. With only the max value.
#     """
#     # Convert nanoseconds to picoseconds (1 ns = 1000 ps)
#     start_ps = start_ns * 1000.0
#     end_ps = end_ns * 1000.0

#     # Find and sort .data files using the extracted trace number
#     data_files = glob.glob(os.path.join(directory, '*.data'))
#     data_files.sort(key=extract_trace_number)

#     with open(output_with_names, 'w') as out_with, open(output_without_names, 'w') as out_without:
#         for filepath in data_files:
#             max_power = get_max_power_from_file(filepath, start_ps, end_ps)
#             file_name = os.path.basename(filepath)
#             if max_power is None:
#                 out_with.write(f"{file_name}: No data\n")
#                 out_without.write("No data\n")
#             else:
#                 out_with.write(f"{file_name}: {max_power}\n")
#                 out_without.write(f"{max_power}\n")

# if __name__ == "__main__":
#     if len(sys.argv) != 6:
#         print("Usage: python process_directory.py <directory> <start_ns> <end_ns> <output_with_names> <output_without_names>")
#         sys.exit(1)
    
#     directory = sys.argv[1]
#     start_ns = float(sys.argv[2])
#     end_ns = float(sys.argv[3])
#     output_with_names = sys.argv[4]
#     output_without_names = sys.argv[5]
    
#     process_directory(directory, start_ns, end_ns, output_with_names, output_without_names)
