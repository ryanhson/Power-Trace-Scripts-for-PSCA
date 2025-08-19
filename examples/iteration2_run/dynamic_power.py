import re
import sys

vcd_filename = "aes_layout_sim.vcd"
if len(sys.argv) > 1:
    vcd_filename = sys.argv[1]

VDD = 0.95  # supply voltage in V

# 1. Parse .lib to get input pin capacitances (in farads)
pin_cap = {}  # (cell, pin) -> capacitance (F)
with open("NangateOpenCellLibrary_slow_ccs.lib") as libf:
    current_cell = None
    in_pin = False
    for line in libf:
        # Detect cell name
        m = re.match(r'\s*cell\s*\(\s*([\w\d_]+)\s*\)\s*{', line)
        if m:
            current_cell = m.group(1)
        # Detect pin and its direction
        m = re.match(r'\s*pin\s*\(\s*([\w\d\[\]\/]+)\s*\)\s*{', line)
        if m:
            pin_name = m.group(1)
            in_pin = True
            pin_direction = None
        if in_pin:
            if "direction" in line:
                if "input" in line:
                    pin_direction = "input"
            if "capacitance" in line and pin_direction == "input":
                cap_match = re.search(r'capacitance\s*:\s*([\d\.eE+-]+)', line)
                if cap_match:
                    val = float(cap_match.group(1))
                    C_val = val * 1e-15  # convert from ff to F
                    pin_cap[(current_cell, pin_name)] = C_val
            if line.strip().startswith("}"):
                in_pin = False

# 2. Parse SPEF to get net capacitances (wire + load)
with open("6_final.spef") as spef_file:
    spef_lines = spef_file.readlines()

id_to_name = {}
net_cap = {}
i = 0

# First pass: build ID -> net name mapping
while i < len(spef_lines):
    line = spef_lines[i]
    if line.startswith("*D_NET"):
        break
    if line.startswith("*") and not line.startswith("*DESIGN") and not line.startswith("*SPEF"):
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and parts[0].startswith("*"):
            try:
                num = int(parts[0][1:])  # strip leading '*'
                name = parts[1].strip().replace("\\", "")
                id_to_name[num] = name
            except:
                pass
    i += 1

# Second pass: parse each net’s capacitance
while i < len(spef_lines):
    line = spef_lines[i]
    if not line.startswith("*D_NET"):
        i += 1
        continue
    parts = line.split()
    if len(parts) < 3:
        i += 1
        continue
    # Get net name (resolve mapped name if needed)
    if parts[1].startswith("*"):
        net_id = int(parts[1][1:])
        net_name = id_to_name.get(net_id)
    else:
        net_name = parts[1]
    if not net_name:
        i += 1
        continue
    total_pf = float(parts[2])       # total wire capacitance in pF (no load caps included, per SPEF)
    load_C = 0.0
    i += 1
    # Sum capacitance of all sink pins connected to this net
    while i < len(spef_lines) and not spef_lines[i].startswith("*D_NET"):
        conn_line = spef_lines[i].strip()
        if conn_line.startswith("*END"):
            break
        if conn_line.startswith("*CAP") or conn_line.startswith("*RES") or conn_line.startswith("*CONN"):
            i += 1
            continue
        tokens = conn_line.split()
        if not tokens:
            i += 1
            continue
        if tokens[0] == "*I":
            # Instance pin connection: e.g., "*I U1:A1 I ... CellType"
            pin_id = tokens[1]
            pin_name = pin_id.split(":")[1] if ":" in pin_id else None
            direction = tokens[2]
            cell_type = tokens[-1] if tokens[-1] != "*D" else tokens[-2]
            if direction == "I":
                # Add load capacitance of this input pin (if defined in .lib)
                load_C += pin_cap.get((cell_type, pin_name), 0.0)
        elif tokens[0] == "*P":
            # Primary port connection (no pin capacitance available in .lib)
            pass
        i += 1
    # Total net capacitance = wire (pF) + load (F) ⇒ convert wire pF to F and add loads
    C_net = total_pf * 1e-12 + load_C
    net_cap[net_name] = C_net

# 3. Parse VCD to accumulate energy in 100 ps time bins
energy_bins = {}   # bin_index -> energy (J)
prev_val = {}      # previous logic value for each symbol (for detecting toggles)
sym_map = {}       # symbol -> (net_name, bit_width)

with open(vcd_filename) as vcd:
    # Build symbol map from $var definitions
    for line in vcd:
        line = line.strip()
        if line.startswith("$var"):
            # Example: $var wire 1 ! clk $end  or  $var wire 128 " data[127:0] $end
            parts = line.split()
            if len(parts) >= 5:
                width = int(parts[2])
                sym = parts[3]
                # Remove leading backslash from net names (escape char in VCD)
                net_name = parts[4].replace("\\", "")
                sym_map[sym] = (net_name, width)
        elif line == "$enddefinitions $end":
            break

    current_time = 0
    # Process value change dump
    for line in vcd:
        if line.startswith('#'):
            # Time marker (e.g., #500)
            current_time = int(line[1:].strip())
            continue
        if not line or line.startswith('$'):
            # Skip empty lines and VCD directives ($dumpvars, $end, etc.)
            continue

        # Parse value change line
        line = line.strip()
        if line[0] in {'0', '1', 'x', 'z'}:
            # Scalar value change: format "0<sym>" or "1<sym>"
            new_logic = line[0]    # '0' or '1' (ignores 'x'/'z' changes for power)
            sym = line[1:]
        elif line[0] in {'b', 'h', 'o', 'd'}:
            # Vector value change: e.g., "b1010 ab" (binary vector)
            parts = line.split(None, 1)
            if len(parts) != 2:
                continue
            new_logic, sym = parts  # new_logic includes the base prefix (b/h/o/d)
        else:
            continue

        # If symbol not in design, skip it
        if sym not in sym_map:
            continue

        net_ref, width = sym_map[sym]
        if width == 1:
            # **Scalar net**: Check if a 0↔1 toggle occurred
            old_logic = prev_val.get(sym, 'x')
            prev_val[sym] = new_logic
            if (old_logic in {'0', '1'} and new_logic in {'0', '1'} and new_logic != old_logic) \
               or (old_logic in {'x', 'z'} and new_logic in {'0', '1'}):
                # Valid toggle -> accumulate energy
                if net_ref in net_cap:
                    E = 0.5 * net_cap[net_ref] * (VDD ** 2)
                    bin_idx = current_time // 100  # 100 ps bins
                    energy_bins[bin_idx] = energy_bins.get(bin_idx, 0.0) + E
        else:
            # **Vector net**: Compute binary string for new value
            base = new_logic[0]  # 'b', 'h', 'o', or 'd'
            digits = new_logic[1:]
            if base == 'b':
                bin_str = digits
            elif base == 'h':
                bin_str = 'x' * width if ('x' in digits or 'z' in digits) else format(int(digits, 16), f'0{width}b')
            elif base == 'o':
                bin_str = 'x' * width if ('x' in digits or 'z' in digits) else format(int(digits, 8), f'0{width}b')
            elif base == 'd':
                bin_str = 'x' * width if ('x' in digits or 'z' in digits) else format(int(digits, 10), f'0{width}b')
            else:
                continue
            # Pad binary string if necessary
            if len(bin_str) < width:
                bin_str = bin_str.rjust(width, 'x' if 'x' in bin_str else '0')

            # Get previous value (default all 'x' for uninitialized)
            prev_bin = prev_val.get(sym, 'x' * width)
            if len(prev_bin) < width:
                prev_bin = prev_bin.rjust(width, 'x')
            prev_val[sym] = bin_str

            # Determine bit indexing from net_ref (e.g., "data[127:0]" or "signal[5]")
            base_name = net_ref.split('[')[0]
            m = re.match(r'.*\[(\d+):(\d+)\]$', net_ref)
            if m:
                msb, lsb = int(m.group(1)), int(m.group(2))
            else:
                m2 = re.match(r'.*\[(\d+)\]$', net_ref)
                if m2:
                    msb = lsb = int(m2.group(1))
                else:
                    msb, lsb = width - 1, 0

            # Accumulate energy for each toggled bit
            total_E = 0.0
            for bit_index in range(width):
                old_bit = prev_bin[bit_index]
                new_bit = bin_str[bit_index]
                if (old_bit in {'0', '1'} and new_bit in {'0', '1'} and new_bit != old_bit) \
                   or (old_bit in {'x', 'z'} and new_bit in {'0', '1'}):
                    # Determine actual bit net name (e.g., base[42])
                    actual_index = msb - bit_index if msb >= lsb else msb + bit_index
                    bit_net = f"{base_name}[{actual_index}]"
                    if bit_net in net_cap:
                        total_E += 0.5 * net_cap[bit_net] * (VDD ** 2)
            if total_E > 0:
                bin_idx = current_time // 100
                energy_bins[bin_idx] = energy_bins.get(bin_idx, 0.0) + total_E

# 4. Write output CSV: Time (ns) vs Power (W)
with open("power_trace_100ps.csv", "w") as outf:
    outf.write("Time (ns),Power (W)\n")
    max_bin = max(energy_bins.keys()) if energy_bins else 0
    for bin_idx in range(0, max_bin + 1):
        energy = energy_bins.get(bin_idx, 0.0)
        power = energy / 1e-10  # energy per 100 ps interval
        time_ns = bin_idx * 0.1
        outf.write(f"{time_ns:.1f},{power:.6e}\n")
