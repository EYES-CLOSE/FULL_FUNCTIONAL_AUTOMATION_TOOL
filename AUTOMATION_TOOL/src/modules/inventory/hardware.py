"""
Asset & Inventory Module (Dashboard Edition)
Parses Hardware, License, and Neighbor discovery data into asset tables.
"""

import re
from colorama import Fore, Style
from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter

prompter = MenuDisplay()

def check_hardware_inventory(connection):
    """[Menu Option 1] Hardware Inventory"""
    prompter.display_section("Hardware Asset Inventory")
    prompter.display_status("Scanning hardware components...", "loading")

    try:
        output = connection.send_command("show inventory")
        
        # Check if command is supported
        if "Invalid input" in output:
            prompter.display_status("Inventory command not supported on this device.", "warning")
            prompter.pause()
            return

        table_data = []
        # Regex to capture blocks. Handles variations in spacing.
        regex = r'NAME: "(.*?)",\s+DESCR: "(.*?)"\nPID:\s+(.*?)\s+,\s+VID:\s+(.*?)\s+,\s+SN:\s+(.*)'
        
        matches = re.findall(regex, output)
        
        for match in matches:
            name, desc, pid, vid, sn = match
            if not pid.strip(): pid = "N/A"
            if not sn.strip(): sn = "N/A"
            
            # Highlight Chassis
            if "Chassis" in name:
                name_fmt = f"{Fore.CYAN}{Style.BRIGHT}{name}{Style.RESET_ALL}"
            else:
                name_fmt = name

            table_data.append([name_fmt, pid, sn, desc[:30]])

        if table_data:
            DataPrinter.print_data_table(["Component Name", "PID", "Serial Number", "Description"], table_data, title="Device Inventory")
        else:
            DataPrinter.print_config_block(output, title="Raw Inventory Data")

    except Exception as e:
        DataPrinter.print_error_details(e, "Inventory Check Failed")

    prompter.pause()

def check_cdp_neighbors(connection):
    """[Menu Option 2] CDP Neighbors"""
    prompter.display_section("CDP Neighbor Discovery")
    prompter.display_status("Mapping network neighbors...", "loading")

    try:
        output = connection.send_command("show cdp neighbors detail")
        
        if "not enabled" in output:
            prompter.display_status("CDP is DISABLED on this device.", "warning")
            prompter.pause()
            return
        elif "Invalid input" in output:
            prompter.display_status("CDP not supported.", "warning")
            prompter.pause()
            return

        neighbors = []
        current_neighbor = {}
        
        for line in output.splitlines():
            line = line.strip()
            if "Device ID:" in line:
                if current_neighbor: neighbors.append(current_neighbor)
                current_neighbor = {"id": line.split(":")[1].strip(), "ip": "Unknown", "platform": "Unknown", "int": "Unknown"}
            
            if "IP address:" in line:
                current_neighbor["ip"] = line.split(":")[1].strip()
            elif "Platform:" in line:
                current_neighbor["platform"] = line.split(",")[0].split(":")[1].strip()
            elif "Interface:" in line:
                current_neighbor["int"] = line.split(",")[0].split(":")[1].strip()

        if current_neighbor: neighbors.append(current_neighbor)

        table_data = [[n["int"], n["id"], n["ip"], n["platform"]] for n in neighbors]

        if table_data:
            DataPrinter.print_data_table(["Local Port", "Neighbor ID", "Mgmt IP", "Platform"], table_data, title="CDP Neighbor Map")
        else:
            print(f"\n{Fore.YELLOW}⚠️  CDP is running but NO neighbors detected.{Style.RESET_ALL}")

    except Exception as e:
        DataPrinter.print_error_details(e, "CDP Check Failed")

    prompter.pause()

def check_lldp_neighbors(connection):
    """[Menu Option 3] LLDP Neighbors"""
    prompter.display_section("LLDP Neighbor Discovery")
    prompter.display_status("Scanning LLDP neighbors...", "loading")

    try:
        output = connection.send_command("show lldp neighbors detail")
        
        # FIX: Check for errors AND PAUSE
        if "not enabled" in output:
            prompter.display_status("LLDP is DISABLED on this device.", "warning")
            prompter.pause() 
            return
        elif "Invalid input" in output:
            prompter.display_status("LLDP is NOT SUPPORTED on this IOS version.", "warning")
            prompter.pause() 
            return

        DataPrinter.print_config_block(output, title="LLDP Neighbor Details")

    except Exception as e:
        DataPrinter.print_error_details(e, "LLDP Check Failed")

    prompter.pause()

def check_license_usage(connection):
    """[Menu Option 4] License Status"""
    prompter.display_section("Device Licensing Status")
    prompter.display_status("Checking license entitlements...", "loading")

    try:
        output = connection.send_command("show license summary")
        
        # FIX: Handle older IOS that doesn't support licensing
        if "Invalid input" in output:
            prompter.display_status("Licensing commands NOT SUPPORTED on this device (Old IOS).", "warning")
            prompter.pause()
            return
        
        table_data = []
        for line in output.splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[0][0].isalnum() and "Feature" not in line:
                feature = parts[0]
                period = parts[1] 
                state = " ".join(parts[2:])
                state_fmt = f"{Fore.GREEN}✅ {state}{Style.RESET_ALL}" if "Active" in state else state
                table_data.append([feature, period, state_fmt])

        if table_data:
            DataPrinter.print_data_table(["Feature", "Period", "State"], table_data, title="License Usage")
        else:
            DataPrinter.print_config_block(output, title="Raw License Data")

    except Exception as e:
        DataPrinter.print_error_details(e, "License Check Failed")

    prompter.pause()