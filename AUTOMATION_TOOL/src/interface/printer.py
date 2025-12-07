"""
This module provides functions for printing formatted output to the console,
including pretty tables and colored text, enhancing the CLI's user experience.
"""
"""
Data Presentation Module
Responsible for formatting and printing complex data structures (Dicts, JSON, Configs).
"""

import json
from typing import Dict, Any, List, Optional
from colorama import Fore, Style, init
from tabulate import tabulate

# Initialize Colorama
init(autoreset=True)


class DataPrinter:
    """
    Static utilities for printing data in a readable format.
    Does not handle user input.
    """

    @staticmethod
    def print_title(title: str):
        """Print a simple bold section title."""
        print(f"\n{Fore.CYAN}{Style.BRIGHT}📄 {title}")
        print(Fore.CYAN + "-" * 40 + Style.RESET_ALL)

    @staticmethod
    def print_kv_table(data: Dict[str, Any], title: str = "Device Details"):
        """
        Prints a dictionary as a vertical Key-Value table.
        Useful for showing details of a single device.
        """
        if not data:
            print(f"{Fore.YELLOW}⚠️  No data to display for {title}")
            return

        # Prepare data for tabulate (List of lists)
        table_data = []
        for key, value in data.items():
            # Format Key (replace underscores with spaces, capitalize)
            formatted_key = key.replace("_", " ").title()
            
            # Handle list values (join them so they fit in one cell)
            if isinstance(value, list):
                formatted_value = ", ".join(map(str, value))
            elif value is None:
                formatted_value = "N/A"
            else:
                formatted_value = str(value)
            
            table_data.append([formatted_key, formatted_value])

        print(f"\n{Fore.CYAN}{Style.BRIGHT}📊 {title}")
        print(tabulate(table_data, headers=["Parameter", "Value"], tablefmt="fancy_grid"))

    @staticmethod
    def print_config_block(config_text: str, title: str = "Configuration Output"):
        """
        Prints a large block of text (like a running-config) with borders.
        """
        if not config_text:
            print(f"{Fore.YELLOW}⚠️  Empty configuration received.")
            return

        lines = config_text.splitlines()
        count = len(lines)

        print(f"\n{Fore.BLUE}{Style.BRIGHT}📜 {title} ({count} lines)")
        print(Fore.BLUE + "=" * 80)
        print(Fore.WHITE + config_text.rstrip())
        print(Fore.BLUE + "=" * 80 + Style.RESET_ALL)

    @staticmethod
    def print_json(data: Any, title: str = "JSON Output"):
        """
        Pretty prints JSON data with color.
        """
        try:
            formatted_json = json.dumps(data, indent=4)
            print(f"\n{Fore.MAGENTA}{Style.BRIGHT}🧩 {title}")
            print(Fore.WHITE + formatted_json)
        except TypeError:
            print(f"{Fore.RED}❌ Error: Data is not JSON serializable")

    @staticmethod
    def print_comparison(before: str, after: str, title: str = "Configuration Drift"):
        """
        Prints a side-by-side comparison of two text blocks.
        (Simplified version: prints summary of changes).
        """
        import difflib

        print(f"\n{Fore.YELLOW}{Style.BRIGHT}⚖️  {title}")
        
        diff = difflib.unified_diff(
            before.splitlines(), 
            after.splitlines(), 
            fromfile='Startup Config', 
            tofile='Running Config',
            lineterm=''
        )
        
        has_diff = False
        for line in diff:
            has_diff = True
            if line.startswith('+'):
                print(Fore.GREEN + line)
            elif line.startswith('-'):
                print(Fore.RED + line)
            elif line.startswith('^'):
                print(Fore.YELLOW + line)
            else:
                print(Fore.WHITE + line)
        
        if not has_diff:
            print(f"{Fore.GREEN}✅ No differences found. Configs match.")
    @staticmethod
    def print_inventory_table(devices: List[Dict[str, Any]]):
        """
        Specialized printer for the device inventory list.
        """
        if not devices:
            return

        headers = ["Hostname", "IP", "Platform", "Status"]
        table_data = []

        for dev in devices:
            status = "✅" if dev.get('reachable') else "❌"
            row = [
                dev.get('hostname', 'Unknown'),
                dev.get('ip', '0.0.0.0'),
                dev.get('device_type', 'cisco_ios'),
                status
            ]
            table_data.append(row)

        print(f"\n{Fore.CYAN}🏢 Device Inventory Summary")
        print(tabulate(table_data, headers=headers, tablefmt="simple"))

    @staticmethod
    def print_error_details(error: Exception, context: str = "Operation Failed"):
        """
        Prints a detailed, formatted error report for Python exceptions.
        """
        print(f"\n{Fore.RED}{Style.BRIGHT}🛑 {context}")
        print(Fore.RED + "=" * 60)
        print(f"{Fore.WHITE}Type:    {type(error).__name__}")
        print(f"{Fore.WHITE}Message: {str(error)}")
        print(Fore.RED + "=" * 60 + Style.RESET_ALL)

    @staticmethod
    def print_data_table(headers: List[str], data: List[List[Any]], title: str = "Data Table"):
        """
        Prints a generic formatted table for any list of data.
        """
        if not data:
            print(f"{Fore.YELLOW}⚠️  No data found for {title}")
            return

        print(f"\n{Fore.CYAN}{Style.BRIGHT}📊 {title}")
        # 'simple' format looks best for CLI dashboards
        print(tabulate(data, headers=headers, tablefmt="simple"))
        print(f"{Style.DIM}Total Records: {len(data)}{Style.RESET_ALL}")    