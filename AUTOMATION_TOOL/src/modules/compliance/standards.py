"""
This module implements the logic for checking firmware versions and other standards.
"""
"""
Standards Compliance Module
Checks Firmware versions and licensing.
"""

import re
from colorama import Fore, Style
from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter

prompter = MenuDisplay()

# Define Minimum Safe Version (Example)
MIN_IOS_VERSION = 15.2

def check_firmware_compliance(connection):
    """
    [Menu Option 2] Firmware Version Check
    """
    prompter.display_section("Firmware Compliance Check")
    prompter.display_status("Verifying IOS version...", "loading")

    try:
        output = connection.send_command("show version")
        
        # Regex to find version (e.g., Version 15.2(4)M1)
        # Matches: "Version 15.2" or "Version 16.9.2"
        match = re.search(r"Version\s+([0-9]+\.[0-9]+)", output)
        
        if match:
            current_ver_str = match.group(1)
            try:
                current_ver = float(current_ver_str)
                
                # Compare
                if current_ver >= MIN_IOS_VERSION:
                    status = f"{Fore.GREEN}✅ COMPLIANT{Style.RESET_ALL}"
                    advice = "Firmware is up to date."
                else:
                    status = f"{Fore.RED}❌ NON-COMPLIANT{Style.RESET_ALL}"
                    advice = f"Upgrade required! (Min: {MIN_IOS_VERSION})"
            except ValueError:
                # Handle versions like 16.9.2 which aren't simple floats
                status = f"{Fore.CYAN}ℹ️  MANUAL CHECK{Style.RESET_ALL}"
                current_ver = current_ver_str
                advice = "Version format requires manual verification."

            # Display Table
            table_data = [
                ["Current Version", current_ver],
                ["Minimum Required", MIN_IOS_VERSION],
                ["Compliance Status", status],
                ["Action", advice]
            ]
            DataPrinter.print_kv_table(dict(table_data), title="IOS Version Audit")
            
        else:
            prompter.display_status("Could not parse version from output.", "error")
            print(output[:200]) # Show snippet for debugging

    except Exception as e:
        DataPrinter.print_error_details(e, "Firmware Check Failed")

    prompter.pause()