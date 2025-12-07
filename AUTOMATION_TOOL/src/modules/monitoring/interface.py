"""
Interface Monitoring Module (Dashboard Edition)
Parses raw CLI data into clean tables with granular error details.
"""

import re
from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter
from colorama import Fore, Style

prompter = MenuDisplay()

def parse_bandwidth(text_rate):
    """Helper to convert bits/sec string to readable Mbps/Gbps."""
    try:
        bits = int(re.search(r'(\d+)', text_rate).group(1))
        if bits > 1_000_000_000:
            return f"{bits/1_000_000_000:.1f} Gbps"
        elif bits > 1_000_000:
            return f"{bits/1_000_000:.1f} Mbps"
        elif bits > 1000:
            return f"{bits/1000:.1f} Kbps"
        return f"{bits} bps"
    except:
        return "0 bps"

def check_interface_metrics(connection):
    """
    [Menu Option 1] Live Interface Dashboard with Error Breakdown
    """
    prompter.display_section("Live Interface Telemetry")
    prompter.display_status("Collecting interface statistics...", "loading")

    try:
        output = connection.send_command("show interfaces")
        
        table_data = []
        current_iface = {}
        
        for line in output.splitlines():
            line = line.strip()
            
            # 1. New Interface Found
            if "line protocol is" in line:
                # Save previous
                if current_iface:
                    _add_row(table_data, current_iface)
                
                parts = line.split()
                name = parts[0]
                status_val = "UP" if "is up" in line else "DOWN"
                
                # Initialize counters
                current_iface = {
                    'name': name,
                    'status': status_val,
                    'crc': 0,
                    'input_err': 0,
                    'drops': 0,
                    'in_rate': '0 bps',
                    'out_rate': '0 bps'
                }

            # 2. Bandwidth
            if "input rate" in line:
                current_iface['in_rate'] = parse_bandwidth(line.split(',')[0])
            if "output rate" in line:
                current_iface['out_rate'] = parse_bandwidth(line.split(',')[0])

            # 3. Specific Error Parsing
            # "0 input errors, 0 CRC, 0 frame, 0 overrun, 0 ignored"
            if "input errors" in line or "CRC" in line:
                # Extract CRC
                crc_match = re.search(r'(\d+) CRC', line)
                if crc_match: current_iface['crc'] += int(crc_match.group(1))
                
                # Extract Generic Input Errors
                in_match = re.search(r'(\d+) input errors', line)
                if in_match: current_iface['input_err'] += int(in_match.group(1))
            
            # "Total output drops: 0"
            if "output drops" in line:
                drop_match = re.search(r'output drops: (\d+)', line)
                if drop_match: current_iface['drops'] += int(drop_match.group(1))

        # Save last interface
        if current_iface:
            _add_row(table_data, current_iface)

        # Display
        headers = ["Interface", "Status", "In Rate", "Out Rate", "Error Details"]
        DataPrinter.print_data_table(headers, table_data, title="Interface Traffic & Health")

    except Exception as e:
        # USE THE NEW ERROR PRINTER HERE
        DataPrinter.print_error_details(e, "Interface Analysis Failed")

    prompter.pause()

def _add_row(dataset, iface):
    """Helper to format the row and add it to the table list."""
    # Build detailed error string
    error_parts = []
    
    # CRC Errors (Critical - Red)
    if iface['crc'] > 0:
        error_parts.append(f"{Fore.RED}CRC:{iface['crc']}{Style.RESET_ALL}")
    
    # Drops (Warning - Yellow)
    if iface['drops'] > 0:
        error_parts.append(f"{Fore.YELLOW}Drop:{iface['drops']}{Style.RESET_ALL}")
        
    # Input Errors (Warning - Yellow)
    if iface['input_err'] > 0:
        error_parts.append(f"{Fore.YELLOW}InErr:{iface['input_err']}{Style.RESET_ALL}")

    # Combine or show OK
    if error_parts:
        error_str = " | ".join(error_parts)
    else:
        error_str = f"{Fore.GREEN}OK{Style.RESET_ALL}"

    dataset.append([
        iface['name'],
        iface['status'],
        iface['in_rate'],
        iface['out_rate'],
        error_str
    ])

def check_transceiver_levels(connection):
    """
    [Menu Option 4] SFP Optical Levels
    Parses 'show interfaces transceiver detail' to check light levels.
    """
    prompter.display_section("Optical SFP Diagnostics")
    prompter.display_status("Reading optical sensors...", "loading")
    
    try:
        output = connection.send_command("show interfaces transceiver detail")
        
        if "Invalid" in output or "incomplete" in output:
            prompter.display_status("Command not supported or no DOM-capable SFPs found.", "warning")
            return

        table_data = []
        
        # Regex to capture: Port | Temp | Volt | Tx | Rx
        # Example Line: Gi0/1   34.5   3.3   -4.5   -5.2
        regex = r"([A-Za-z0-9\/]+)\s+([0-9\.\-]+)\s+([0-9\.\-]+)\s+([0-9\.\-]+)\s+([0-9\.\-]+)"
        
        for line in output.splitlines():
            match = re.search(regex, line)
            if match:
                port, temp, volt, tx, rx = match.groups()
                
                # Convert Rx Power to float for threshold check
                try:
                    rx_val = float(rx)
                    if rx_val < -25.0: # Very low signal (Dead)
                        rx_display = f"{Fore.RED}{rx} (No Sig){Style.RESET_ALL}"
                    elif rx_val < -18.0: # Weak signal
                        rx_display = f"{Fore.YELLOW}{rx} (Weak){Style.RESET_ALL}"
                    else: # Healthy signal
                        rx_display = f"{Fore.GREEN}{rx}{Style.RESET_ALL}"
                except:
                    rx_display = rx

                table_data.append([port, temp, volt, tx, rx_display])

        if table_data:
            DataPrinter.print_data_table(
                ["Port", "Temp (C)", "Volt (V)", "Tx Power (dBm)", "Rx Power (dBm)"], 
                table_data, 
                title="Optical Transceiver Health"
            )
            print(f"{Style.DIM}* Rx Power < -18dBm indicates weak signal or dirty fiber.{Style.RESET_ALL}")
        else:
            # Fallback if regex misses (different IOS version)
            DataPrinter.print_config_block(output, title="Raw Transceiver Data")

    except Exception as e:
        DataPrinter.print_error_details(e, "Optical Check Failed")
    
    prompter.pause()
    """[Menu Option 4] SFP Optical Levels"""
    prompter.display_section("Optical SFP Diagnostics")
    
    try:
        output = connection.send_command("show interfaces transceiver detail")
        
        if "Invalid" in output:
            prompter.display_status("Command not supported.", "warning")
            return

        table_data = []
        for line in output.splitlines():
            parts = line.split()
            # Basic check for table rows (Gi0/1  24.5  ...)
            if len(parts) >= 5 and parts[0][0].isalpha() and parts[1].replace('.','').replace('-','').isdigit():
                table_data.append(parts[:5])

        if table_data:
            DataPrinter.print_data_table(["Port", "Temp(C)", "Volt(V)", "Tx Power", "Rx Power"], table_data, title="Optical Levels")
        else:
            DataPrinter.print_config_block(output, title="Raw Transceiver Data")

    except Exception as e:
        DataPrinter.print_error_details(e, "Optical Check Failed")
    
    prompter.pause()
