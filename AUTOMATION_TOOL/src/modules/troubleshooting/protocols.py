"""
Protocol Diagnostics Module (Dashboard Edition)
Visualizes Spanning-Tree, Routing, and Interfaces in tables.
"""

from colorama import Fore, Style
from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter

prompter = MenuDisplay()

def check_spanning_tree(connection):
    """[Menu Option 2] Spanning-Tree Dashboard"""
    prompter.clear_screen()
    prompter.display_section("Spanning-Tree Protocol (STP)")
    prompter.display_status("Analyzing STP topology...", "loading")

    try:
        # Check summary first
        output = connection.send_command("show spanning-tree summary")
        
        if "No spanning tree" in output:
            prompter.display_status("Spanning-Tree is DISABLED.", "warning")
            return

        # Parse Summary for Root Bridge status
        is_root = False
        if "Root bridge for" in output:
            is_root = True
            print(f"\n{Fore.MAGENTA}👑  ROOT BRIDGE DETECTED{Style.RESET_ALL}")
            print(f"{Style.DIM}   This switch is the Root Bridge for at least one VLAN.{Style.RESET_ALL}")
        
        # Display the raw summary nicely
        DataPrinter.print_config_block(output, title="STP Summary State")

        # Optional: Check blocked ports
        blocked = connection.send_command("show spanning-tree | include BLK")
        if blocked:
            print(f"\n{Fore.YELLOW}⚠️  Blocked Ports Detected (Loop Prevention Active):{Style.RESET_ALL}")
            print(blocked)
        else:
            print(f"\n{Fore.GREEN}✅ No Blocked (BLK) ports found in active output.{Style.RESET_ALL}")

    except Exception as e:
        DataPrinter.print_error_details(e, "STP Check Failed")
    
    prompter.pause()

def check_routing_neighbors(connection):
    """[Menu Option 3] OSPF Neighbor Table"""
    prompter.clear_screen()
    prompter.display_section("Routing Neighbors")
    prompter.display_status("Scanning OSPF adjacencies...", "loading")

    try:
        output = connection.send_command("show ip ospf neighbor")
        
        if not output or "Invalid" in output:
            prompter.display_status("OSPF not configured/supported.", "info")
            return

        table_data = []
        for line in output.splitlines():
            parts = line.split()
            # Standard OSPF format: ID, Pri, State, DeadTime, Address, Interface
            # 192.168.1.1   1   FULL/DR   00:00:30   10.1.1.2    Gig0/1
            if len(parts) >= 6 and parts[0].replace('.','').isdigit():
                
                n_id = parts[0]
                state = parts[2]
                addr = parts[4]
                intf = parts[5]

                # Format State
                if "FULL" in state:
                    state_fmt = f"{Fore.GREEN}✅ {state}{Style.RESET_ALL}"
                elif "2WAY" in state:
                    state_fmt = f"{Fore.YELLOW}⚠️ {state}{Style.RESET_ALL}"
                elif "INIT" in state or "EXSTART" in state or "DOWN" in state:
                    state_fmt = f"{Fore.RED}❌ {state}{Style.RESET_ALL}"
                else:
                    state_fmt = state

                table_data.append([n_id, state_fmt, addr, intf])

        if table_data:
            DataPrinter.print_data_table(["Neighbor ID", "State", "Address", "Interface"], table_data, title="OSPF Neighbors")
        else:
            print(f"\n{Fore.YELLOW}⚠️  OSPF is running but NO neighbors detected.{Style.RESET_ALL}")

    except Exception as e:
        DataPrinter.print_error_details(e, "Routing Check Failed")

    prompter.pause()

def check_interface_summary(connection):
    """[Menu Option 4] Interface Brief Table"""
    prompter.clear_screen()
    prompter.display_section("Interface Status Summary")
    prompter.display_status("Fetching IP brief...", "loading")

    try:
        output = connection.send_command("show ip interface brief")
        
        table_data = []
        for line in output.splitlines():
            parts = line.split()
            # Interface  IP-Address  OK? Method Status Protocol
            if len(parts) >= 6 and "Interface" not in line:
                name = parts[0]
                ip = parts[1]
                status = parts[4]
                proto = parts[5]
                
                if "up" in status and "up" in proto:
                    status_fmt = f"{Fore.GREEN}UP/UP{Style.RESET_ALL}"
                elif "admin" in status.lower():
                    status_fmt = f"{Style.DIM}ADMIN DOWN{Style.RESET_ALL}"
                else:
                    status_fmt = f"{Fore.RED}DOWN{Style.RESET_ALL}"

                table_data.append([name, ip, status_fmt])

        DataPrinter.print_data_table(["Interface", "IP Address", "Status"], table_data, title="Interface List")

    except Exception as e:
        DataPrinter.print_error_details(e, "Interface Check Failed")

    prompter.pause()