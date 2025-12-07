"""
This module compiles collected data into text summaries and reports.
"""
"""
Reporting Module (Dashboard Edition)
Generates on-screen summaries and exports data to CSV/Text files.
"""

import os
import csv
import re
from datetime import datetime
from colorama import Fore, Style
from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter

prompter = MenuDisplay()

def _ensure_report_dir():
    """Helper to ensure output directory exists."""
    path = "output/reports"
    if not os.path.exists(path):
        os.makedirs(path)
    return path

def generate_device_scorecard(connection):
    """
    [Menu Option 1] Device Health Scorecard
    Aggregates data from Version, Env, and Interfaces into a single view.
    """
    prompter.display_section("Device Health Scorecard")
    prompter.display_status("Aggregating system metrics...", "loading")

    try:
        # 1. Gather Data (Silent Runs)
        ver_out = connection.send_command("show version")
        env_out = connection.send_command("show environment all")
        int_out = connection.send_command("show ip interface brief")
        
        # 2. Parse Hostname & Uptime
        hostname = connection.find_prompt().replace("#", "").replace(">", "")
        uptime = "Unknown"
        match = re.search(r'uptime is (.*)', ver_out)
        if match: uptime = match.group(1)

        # 3. Parse Interface Counts
        total_int = len(int_out.splitlines()) - 1 # Subtract header
        up_int = int_out.count("up      up")
        
        # 4. Parse Environment Status
        env_status = f"{Fore.GREEN}OK{Style.RESET_ALL}"
        if "Fail" in env_out or "Critical" in env_out:
            env_status = f"{Fore.RED}CRITICAL{Style.RESET_ALL}"

        # 5. Build Scorecard Dictionary
        scorecard = {
            "Hostname": hostname,
            "System Uptime": uptime,
            "Total Interfaces": total_int,
            "Active Links (Up/Up)": f"{up_int} ({Fore.CYAN}{int(up_int/total_int*100)}%{Style.RESET_ALL})",
            "Hardware Status": env_status,
            "Report Date": datetime.now().strftime("%Y-%m-%d %H:%M")
        }

        DataPrinter.print_kv_table(scorecard, title="Executive Summary")

    except Exception as e:
        DataPrinter.print_error_details(e, "Scorecard Generation Failed")

    prompter.pause()

def export_inventory_csv(connection):
    """
    [Menu Option 2] Export Inventory to CSV
    Parses 'show inventory' and saves to output/reports/inventory.csv
    """
    prompter.display_section("Export Inventory Report")
    prompter.display_status("Fetching inventory data...", "loading")

    try:
        output = connection.send_command("show inventory")
        
        # Regex to parse standard Cisco Inventory
        regex = r'NAME: "(.*?)",\s+DESCR: "(.*?)"\nPID:\s+(.*?)\s+,\s+VID:\s+(.*?)\s+,\s+SN:\s+(.*)'
        matches = re.findall(regex, output)
        
        if not matches:
            prompter.display_status("No inventory data found to export.", "warning")
            return

        # Prepare File
        save_path = _ensure_report_dir()
        filename = f"inventory_report_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
        full_path = os.path.join(save_path, filename)

        # Write CSV
        with open(full_path, mode='w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(["Hostname", "Component", "Description", "PID", "Serial Number"])
            
            hostname = connection.find_prompt().replace("#", "")
            
            for match in matches:
                name, desc, pid, vid, sn = match
                writer.writerow([hostname, name, desc, pid, sn])

        prompter.display_status("Export Successful!", "success")
        print(f"   📂 File saved: {full_path}")

    except Exception as e:
        DataPrinter.print_error_details(e, "Export Failed")

    prompter.pause()

def export_interface_stats(connection):
    """
    [Menu Option 3] Export Interface Stats to CSV
    Parses 'show interfaces' bandwidth/errors and saves to CSV.
    """
    prompter.display_section("Export Interface Statistics")
    prompter.display_status("Analyzing interfaces...", "loading")

    try:
        output = connection.send_command("show interfaces")
        
        save_path = _ensure_report_dir()
        filename = f"interface_stats_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
        full_path = os.path.join(save_path, filename)

        with open(full_path, mode='w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(["Interface", "Status", "Input Rate", "Output Rate", "CRC Errors", "Drops"])
            
            current_iface = None
            stats = {}

            for line in output.splitlines():
                if "line protocol is" in line:
                    # Write previous if exists
                    if current_iface:
                        writer.writerow([
                            stats['name'], stats['status'], stats['in'], stats['out'], stats['crc'], stats['drop']
                        ])
                    
                    # Start new
                    parts = line.split()
                    current_iface = parts[0]
                    status = "UP" if "is up" in line else "DOWN"
                    stats = {'name': current_iface, 'status': status, 'in': '0', 'out': '0', 'crc': 0, 'drop': 0}

                if "input rate" in line: stats['in'] = line.split(",")[0].split()[-2]
                if "output rate" in line: stats['out'] = line.split(",")[0].split()[-2]
                if "CRC" in line: 
                    m = re.search(r'(\d+) CRC', line)
                    if m: stats['crc'] = m.group(1)
                if "output drops" in line:
                    m = re.search(r'output drops: (\d+)', line)
                    if m: stats['drop'] = m.group(1)

            # Write last one
            if current_iface:
                writer.writerow([stats['name'], stats['status'], stats['in'], stats['out'], stats['crc'], stats['drop']])

        prompter.display_status("Export Successful!", "success")
        print(f"   📂 File saved: {full_path}")

    except Exception as e:
        DataPrinter.print_error_details(e, "Export Failed")

    prompter.pause()

def generate_tech_support(connection):
    """
    [Menu Option 4] Full Tech-Support Dump
    Saves the output of 'show tech-support' to a text file.
    """
    prompter.display_section("Generate Tech-Support")
    print(f"{Fore.YELLOW}⚠️  Warning: This command produces A LOT of data and may take 1-2 minutes.{Style.RESET_ALL}")
    
    if not prompter.get_confirmation("Proceed with Tech-Support dump?", default="yes"):
        return

    prompter.display_status("Downloading tech-support (Please wait)...", "loading")

    try:
        # Increase timeout significantly for this heavy command
        output = connection.send_command("show tech-support", read_timeout=120)
        
        hostname = connection.find_prompt().replace("#", "")
        save_path = _ensure_report_dir()
        filename = f"{hostname}_tech_support_{datetime.now().strftime('%Y%m%d_%H%M')}.txt"
        full_path = os.path.join(save_path, filename)

        with open(full_path, "w") as file:
            file.write(output)

        prompter.display_status("Dump Complete!", "success")
        print(f"   📂 File saved: {full_path}")
        print(f"   📏 Size: {len(output.splitlines())} lines")

    except Exception as e:
        DataPrinter.print_error_details(e, "Tech-Support Failed")

    prompter.pause()