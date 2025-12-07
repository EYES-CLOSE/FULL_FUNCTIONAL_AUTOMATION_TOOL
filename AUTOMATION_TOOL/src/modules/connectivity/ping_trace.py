"""
This module implements the logic for performing Ping and Traceroute operations.
"""
"""
Connectivity Module (ping_trace.py)
Handles Network Reachability (Ping/Trace) and Address Resolution (ARP/MAC).
"""

import re
from colorama import Fore, Style
from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter

prompter = MenuDisplay()

def interactive_ping(connection):
    """
    [Menu Option 1] Interactive Ping
    Asks user for destination and calculates success percentage.
    """
    prompter.clear_screen()
    prompter.display_section("Network Connectivity Test (Ping)")
    
    target = prompter.get_user_input("Enter Target IP or Hostname")
    
    prompter.display_status(f"Pinging {target}...", "loading")

    try:
        # Standard Cisco Ping (Repeat 5)
        command = f"ping {target} repeat 5"
        output = connection.send_command(command)
        
        # Parse Success Rate
        # Example: "Success rate is 100 percent (5/5), round-trip min/avg/max = 1/2/4 ms"
        match = re.search(r'Success rate is (\d+) percent', output)
        
        if match:
            percent = int(match.group(1))
            
            # Visual Result Bar
            if percent == 100:
                print(f"\n{Fore.GREEN}✅ SUCCESS (100%){Style.RESET_ALL}")
            elif percent >= 80:
                print(f"\n{Fore.YELLOW}⚠️  PACKET LOSS ({percent}%){Style.RESET_ALL}")
            elif percent == 0:
                print(f"\n{Fore.RED}❌ UNREACHABLE (0%){Style.RESET_ALL}")
            else:
                print(f"\n{Fore.RED}❌ POOR CONNECTION ({percent}%){Style.RESET_ALL}")
            
            # Show raw stats if available (Round trip info)
            lines = output.splitlines()
            if lines:
                print(f"   {lines[-1]}")
            
        else:
            # Fallback for unexpected output formats
            print(output)

    except Exception as e:
        DataPrinter.print_error_details(e, "Ping Failed")

    prompter.pause()

def interactive_trace(connection):
    """
    [Menu Option 2] Trace Route
    Runs traceroute with extended timeout for long paths.
    """
    prompter.clear_screen()
    prompter.display_section("Path Analysis (Traceroute)")
    
    target = prompter.get_user_input("Enter Target IP")
    
    prompter.display_status(f"Tracing path to {target}... (This takes time)", "loading")

    try:
        # Use 'numeric' to avoid DNS lookup delays on the router
        command = f"traceroute {target} numeric"
        
        # Traceroute is slow, allow 60 seconds
        output = connection.send_command(command, read_timeout=60)
        
        print(f"\n{Fore.CYAN}👣 Hop-by-Hop Path:{Style.RESET_ALL}")
        print("-" * 60)
        
        for line in output.splitlines():
            # Highlight actual hops (lines starting with a number)
            if line and line[0].isdigit():
                print(f"   {line}")
            elif "Tracing" in line:
                print(f"   {Fore.DIM}{line}{Style.RESET_ALL}")
        print("-" * 60)

    except Exception as e:
        DataPrinter.print_error_details(e, "Trace Failed")

    prompter.pause()

def lookup_arp(connection):
    """
    [Menu Option 3] ARP Table Search
    Finds IP-to-MAC mappings (Layer 3 to Layer 2).
    """
    prompter.clear_screen()
    prompter.display_section("ARP Table Lookup")
    
    search_term = prompter.get_user_input("Search IP or MAC (Press Enter for ALL)", default="")
    prompter.display_status("Scanning ARP table...", "loading")

    try:
        output = connection.send_command("show ip arp")
        
        table_data = []
        for line in output.splitlines():
            # Protocol  Address          Age (min)  Hardware Addr   Type   Interface
            # Internet  10.1.1.1         -          0050.56bf.2d92  ARPA   Gi0/1
            parts = line.split()
            if len(parts) >= 6 and parts[1].replace('.','').isdigit():
                ip = parts[1]
                mac = parts[3]
                interface = parts[5]
                
                # Filter Logic
                if search_term.lower() in line.lower():
                    table_data.append([ip, mac, interface])

        if table_data:
            DataPrinter.print_data_table(["IP Address", "MAC Address", "Interface"], table_data, title="ARP Results")
        else:
            print(f"\n{Fore.YELLOW}⚠️  No matching ARP entries found.{Style.RESET_ALL}")

    except Exception as e:
        DataPrinter.print_error_details(e, "ARP Lookup Failed")

    prompter.pause()

def lookup_mac(connection):
    """
    [Menu Option 4] MAC Address Table Search
    Finds physical ports for devices (Layer 2).
    """
    prompter.clear_screen()
    prompter.display_section("MAC Address Table")
    
    search_term = prompter.get_user_input("Search MAC or VLAN (Press Enter for ALL)", default="")
    prompter.display_status("Scanning MAC table...", "loading")

    try:
        output = connection.send_command("show mac address-table")
        
        table_data = []
        for line in output.splitlines():
            # VLAN    Mac Address       Type        Ports
            # 10      0050.56bf.2d92    DYNAMIC     Gi0/1
            
            # Filter for valid lines containing DYNAMIC or STATIC
            if "DYNAMIC" in line or "STATIC" in line:
                parts = line.split()
                # Handle variances in output spacing
                # Usually: Vlan (0), Mac (1), Type (2), Port (3)
                if len(parts) >= 4:
                    vlan = parts[0]
                    mac = parts[1]
                    type_ = parts[2]
                    port = parts[-1] # Port is usually last
                    
                    if search_term.lower() in line.lower():
                        table_data.append([vlan, mac, type_, port])

        if table_data:
            DataPrinter.print_data_table(["VLAN", "MAC Address", "Type", "Port"], table_data, title="MAC Results")
        else:
            print(f"\n{Fore.YELLOW}⚠️  No matching MAC entries found.{Style.RESET_ALL}")

    except Exception as e:
        DataPrinter.print_error_details(e, "MAC Lookup Failed")

    prompter.pause()