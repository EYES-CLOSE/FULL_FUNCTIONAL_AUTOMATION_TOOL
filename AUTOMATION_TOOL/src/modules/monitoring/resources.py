"""
Resource Monitoring Module (Dashboard Edition)
Clean tables for CPU, Memory, and Environment with Status Indicators.
"""

import re
from colorama import Fore, Style
from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter

prompter = MenuDisplay()

def check_cpu_memory(connection):
    """
    [Menu Option 2] CPU & Memory Dashboard
    Shows utilization summary and Top 5 resource-hungry processes.
    """
    prompter.display_section("Device Resource Health")
    prompter.display_status("Analyzing system resources...", "loading")
    
    try:
        # --- 1. CPU ANALYSIS ---
        cpu_cmd = "show processes cpu sorted | exclude 0.00"
        cpu_out = connection.send_command(cpu_cmd)
        lines = cpu_out.splitlines()
        
        # Parse Summary Line (e.g., "CPU utilization for five seconds: 5%/0%; one minute: 5%...")
        summary_line = lines[0] if lines else "Unknown"
        # Extract the 5-sec, 1-min, 5-min percentages
        util_match = re.search(r'five seconds: (\d+).*one minute: (\d+).*five minutes: (\d+)', summary_line)
        
        if util_match:
            u5s, u1m, u5m = util_match.groups()
            # Color code the 5-minute load
            load_color = Fore.RED if int(u5m) > 80 else Fore.YELLOW if int(u5m) > 50 else Fore.GREEN
            print(f"\n{Style.BRIGHT}🧠 CPU Load (5min average): {load_color}{u5m}%{Style.RESET_ALL}")
            print(f"   (Instant: {u5s}% | 1-Min: {u1m}%)")
        else:
            print(f"\n🧠 CPU Summary: {summary_line}")

        # Parse Top 5 Processes
        table_data = []
        # Find the header line (begins with PID)
        start_idx = 0
        for i, line in enumerate(lines):
            if "PID" in line and "Runtime" in line:
                start_idx = i + 1
                break
        
        # Grab next 5 lines
        data_lines = lines[start_idx:start_idx+5]
        
        for l in data_lines:
            parts = l.split()
            # Standard Cisco Output: PID, Runtime, Invoked, uSecs, 5Sec, 1Min, 5Min, TTY, Process
            if len(parts) >= 8:
                pid = parts[0]
                load_5sec = parts[4]
                load_1min = parts[5]
                # Process name is often the last item
                proc_name = parts[-1]
                table_data.append([pid, f"{load_5sec}%", f"{load_1min}%", proc_name])

        DataPrinter.print_data_table(["PID", "5 Sec", "1 Min", "Process Name"], table_data, title="Top 5 CPU Processes")

        # --- 2. MEMORY ANALYSIS ---
        mem_out = connection.send_command("show processes memory sorted")
        mem_lines = mem_out.splitlines()
        
        # Parse Memory Summary (Total, Used, Free)
        # "Processor Pool Total: 10000 Used: 8000 Free: 2000"
        if mem_lines:
            mem_match = re.search(r'Total: (\d+).*Used: (\d+).*Free: (\d+)', mem_lines[0])
            if mem_match:
                total, used, free = map(int, mem_match.groups())
                # Calculate percentage
                percent_used = (used / total) * 100
                mem_color = Fore.RED if percent_used > 85 else Fore.GREEN
                print(f"\n{Style.BRIGHT}💾 Memory Usage: {mem_color}{percent_used:.1f}%{Style.RESET_ALL}")
                print(f"   (Used: {used:,} bytes | Free: {free:,} bytes)")
            else:
                print(f"\n💾 Memory Summary: {mem_lines[0]}")

    except Exception as e:
        DataPrinter.print_error_details(e, "Resource Check Failed")

    prompter.pause()

def check_environment(connection):
    """
    [Menu Option 3] Environmental Sensors
    Parses 'show environment' into a status table.
    """
    prompter.display_section("Hardware Environment Status")
    prompter.display_status("Reading sensors...", "loading")
    
    try:
        output = connection.send_command("show environment all")
        if "Invalid" in output:
            output = connection.send_command("show environment")
        
        table_data = []
        
        for line in output.splitlines():
            line = line.strip()
            # Filter for relevant lines (Fan, Power, Temp)
            if any(x in line.upper() for x in ["FAN", "PS", "PWR", "TEMP", "POWER"]):
                
                # Determine Status & Icon
                status_raw = line.split()[-1] # Usually the last word is status
                
                if any(x in line.upper() for x in ["OK", "GOOD", "NORMAL"]):
                    status = f"{Fore.GREEN}✅ OK{Style.RESET_ALL}"
                elif any(x in line.upper() for x in ["FAIL", "CRITICAL", "BAD", "FAULT"]):
                    status = f"{Fore.RED}❌ FAIL{Style.RESET_ALL}"
                elif "NOT PRESENT" in line.upper():
                    status = f"{Fore.YELLOW}⚠️ Missing{Style.RESET_ALL}"
                else:
                    status = status_raw

                # Clean up Name (take the first 3-4 words usually)
                # Remove the status word from the end if it's there
                name = " ".join(line.split()[:-1])
                
                table_data.append([name, status])

        if table_data:
            DataPrinter.print_data_table(["Sensor Component", "Status"], table_data, title="Environment Sensors")
        else:
            DataPrinter.print_config_block(output, title="Raw Environment Data")

    except Exception as e:
        DataPrinter.print_error_details(e, "Environment Check Failed")

    prompter.pause()