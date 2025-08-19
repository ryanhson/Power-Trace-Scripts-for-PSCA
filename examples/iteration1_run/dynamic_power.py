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
        m = re.match(r'\s*pin\s*\(\s*([\w\d\[\]\/]+)\s*\)\s*{', line)  # pin name (could include [index] for buses)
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
                    C_val = val * 1e-15  # convert to farads
                    pin_cap[(current_cell, pin_name)] = C_val
            if line.strip().startswith("}"):
                in_pin = False

# 2. Parse SPEF to get net capacitances
with open("6_final.spef") as spef_file:
    spef_lines = spef_file.readlines()

id_to_name = {}
net_cap = {}
i = 0

# First pass: build ID -> name map
while i < len(spef_lines):
    line = spef_lines[i]
    if line.startswith("*D_NET"):
        break
    if line.startswith("*") and not line.startswith("*DESIGN") and not line.startswith("*SPEF"):
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and parts[0].startswith("*"):
            try:
                num = int(parts[0][1:])
                name = parts[1].strip().replace("\\", "")
                id_to_name[num] = name
            except:
                pass
    i += 1

# Second pass: parse each net
while i < len(spef_lines):
    line = spef_lines[i]
    if not line.startswith("*D_NET"):
        i += 1
        continue
    parts = line.split()
    if len(parts) < 3:
        i += 1
        continue
    if parts[1].startswith("*"):
        net_id = int(parts[1][1:])
        net_name = id_to_name.get(net_id)
    else:
        net_name = parts[1]
    if not net_name:
        i += 1
        continue
    total_pf = float(parts[2])
    load_C = 0.0
    i += 1
    while i < len(spef_lines) and not spef_lines[i].startswith("*D_NET"):
        conn_line = spef_lines[i].strip()
        if conn_line.startswith("*END"):
            break
        if conn_line.startswith("*CAP") or conn_line.startswith("*RES") or conn_line.startswith("*CONN"):
            i += 1
            continue
        tokens = conn_line.strip().split()
        if not tokens:
            i += 1
            continue
        if tokens[0] == "*I":
            pin_id = tokens[1]
            pin_name = pin_id.split(":")[1] if ":" in pin_id else None
            direction = tokens[2]
            has_driver = ("*D" in tokens)
            cell_type = tokens[-1] if tokens[-1] != "*D" else tokens[-2]
            if direction == "I" and not has_driver:
                C_load = pin_cap.get((cell_type, pin_name), 0.0)
                load_C += C_load
        elif tokens[0] == "*P":
            pass
        i += 1
    # Total cap = wire + load (convert pF -> F)
    C_net = total_pf * 1e-12 + load_C
    net_cap[net_name] = C_net


# 3. Parse VCD to accumulate energy in 100 ps bins
energy_bins = {}  # bin_index -> energy (J)
prev_val = {}     # previous value for each signal (for change detection)
sym_map = {}      # Build symbol map: sym -> (net name, bit width)
current_time = 0
with open(vcd_filename) as vcd:
    for line in vcd:
        line = line.strip()
        if line.startswith("$var"):
            # e.g., $var wire 1 ! clk $end
            # or    $var wire 32 a data[31:0] $end
            parts = line.split()
            if len(parts) >= 5:
                width = int(parts[2])
                sym = parts[3]
                net = parts[4]
                sym_map[sym] = (net, width)
        elif line == "$enddefinitions $end":
            break
    # Initialize current_time and process value changes
    for line in vcd:
        if line.startswith('#'):
            # Time marker
            current_time = int(line[1:].strip())
        elif line.startswith('$'):
            # Skip $dumpvars/$end etc.
            continue
        else:
            # Value change line
            line = line.strip()
            if not line: 
                continue
            # Check format
            if line[0] in {'0','1','x','z'}:
                # Scalar value change: e.g. "0!" meaning net '!' goes to 0
                val = line[0]
                sym = line[1:]
            elif line[0] in {'b','h','o','d'}:
                # Vector value change: e.g. "b1010 ab" meaning net "ab" gets 1010 (binary)
                parts = line.split(None, 1)
                if len(parts) != 2:
                    continue
                base_val, sym = parts
                val = base_val  # e.g. "b1010"
            else:
                continue

            # Find net reference from symbol
            if sym not in sym_map:
                continue  # ignore if symbol not in design
            net_ref, width = sym_map[sym]
            # Determine new logic value(s)
            if width == 1:
                # Single-bit net
                new_val = val[0]  # '0','1','x','z'
                old_val = prev_val.get(sym, 'x')
                # Determine if a 0/1 toggle occurred
                toggled = False
                if old_val in {'0','1'} and new_val in {'0','1'} and new_val != old_val:
                    toggled = True
                elif old_val in {'x','z'} and new_val in {'0','1'}:
                    toggled = True
                # Update state
                prev_val[sym] = new_val
                # Accumulate energy
                if toggled and net_ref in net_cap:
                    E = 0.5 * net_cap[net_ref] * (VDD**2)
                    bin_index = current_time // 100
                    energy_bins[bin_index] = energy_bins.get(bin_index, 0.0) + E
            else:
                # Multi-bit net (vector)
                # Convert new value to full binary string
                base = val[0]
                digits = val[1:]
                if base == 'b':
                    bin_str = digits
                elif base == 'h':
                    # Hex to binary
                    if 'x' in digits or 'z' in digits:
                        bin_str = 'x'*width
                    else:
                        num = int(digits, 16)
                        bin_str = format(num, '0{}b'.format(width))
                elif base == 'o':
                    if 'x' in digits or 'z' in digits:
                        bin_str = 'x'*width
                    else:
                        num = int(digits, 8)
                        bin_str = format(num, '0{}b'.format(width))
                elif base == 'd':
                    if 'x' in digits or 'z' in digits:
                        bin_str = 'x'*width
                    else:
                        num = int(digits, 10)
                        bin_str = format(num, '0{}b'.format(width))
                else:
                    continue
                if len(bin_str) < width:
                    # Pad LSB if needed
                    bin_str = bin_str.rjust(width, 'x' if 'x' in bin_str else '0')
                # Get previous value (binary string of same length)
                prev_bin = prev_val.get(sym, 'x'*width)
                if len(prev_bin) < width:
                    prev_bin = prev_bin.rjust(width, 'x')
                prev_val[sym] = bin_str
                # Check each bit for toggle
                # Determine bit numbering from net_ref (e.g. msb:lsb in "bus[127:0]")
                base_name = net_ref.split('[')[0].strip()
                m = re.match(r'.*\[(\d+):(\d+)\]$', net_ref)
                if m:
                    msb = int(m.group(1)); lsb = int(m.group(2))
                else:
                    # No range specified (maybe [N] single index)
                    m2 = re.match(r'.*\[(\d+)\]$', net_ref)
                    if m2:
                        msb = lsb = int(m2.group(1))
                    else:
                        msb, lsb = width-1, 0
                # Iterate over bits
                E_total = 0.0
                for i_bit in range(width):
                    bit_old = prev_bin[i_bit]
                    bit_new = bin_str[i_bit]
                    if bit_old in {'0','1'} and bit_new in {'0','1'} and bit_new != bit_old:
                        toggled = True
                    elif bit_old in {'x','z'} and bit_new in {'0','1'}:
                        toggled = True
                    else:
                        toggled = False
                    if toggled:
                        # Determine actual bit index number
                        bit_index = msb - i_bit if msb >= lsb else msb + i_bit
                        bit_net = f"{base_name}[{bit_index}]"
                        if bit_net in net_cap:
                            E_total += 0.5 * net_cap[bit_net] * (VDD**2)
                if E_total > 0:
                    bin_index = current_time // 100
                    energy_bins[bin_index] = energy_bins.get(bin_index, 0.0) + E_total

# 4. Write output CSV (Time (ns), Power (W))
max_bin = max(energy_bins.keys()) if energy_bins else 0
with open("power_trace_100ps.csv", "w") as outf:
    outf.write("Time (ns),Power (W)\n")
    for i in range(0, max_bin+1):
        E = energy_bins.get(i, 0.0)
        P = E / 1e-10  # divide by 100 ps
        t_ns = i * 0.1
        outf.write(f"{t_ns:.1f},{P:.6e}\n")

