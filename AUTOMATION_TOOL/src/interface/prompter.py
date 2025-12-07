
"""
CLI Interaction Module
Handles all user input, menu display, and terminal formatting.
"""

import os
import sys
from typing import List, Dict, Any, Optional, Union
from colorama import init, Fore, Style
from tabulate import tabulate

# Initialize Colorama (autoreset=True resets color after every print)
init(autoreset=True)


class UserCancelledException(Exception):
    """Raised when user cancels an operation (Ctrl+C)."""
    pass


class MenuDisplay:
    """Handles menu display, user input operations, and styling."""

    def __init__(self):
        self.clear_screen()

    def clear_screen(self):
        """Clear the terminal screen in an OS-agnostic way."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def display_main_header(self, title: str):
        """Display the main application ASCII header."""
        print(Fore.CYAN + Style.BRIGHT + "=" * 70)
        print(Fore.CYAN + Style.BRIGHT + f" {title.center(68)}")
        print(Fore.CYAN + Style.BRIGHT + "=" * 70)

    def display_header(self, title: str, operation: str, role: str = None):
        """
        Display a formatted context header.
        Args:
            title: The title of the current menu/action.
            operation: 's' for Single, 'b' for Bulk.
            role: Optional role context.
        """
        if operation == "s":
            op_text = "🖥️  Single Operations"
            color = Fore.GREEN
        else:
            op_text = "🖥️ 🖥️  Bulk Operations"
            color = Fore.MAGENTA

        print(color + "=" * 70)
        if role:
            print(f" {op_text} | {title} | Role: {role}")
        else:
            print(f" {op_text} | {title}")
        print(color + "=" * 70)

    def display_status(self, message: str, status_type: str = "info"):
        """
        Display status messages with icons and colors.
        status_type: success, error, warning, info, loading
        """
        styles = {
            "success": (Fore.GREEN, "✅"),
            "error": (Fore.RED + Style.BRIGHT, "❌"),
            "warning": (Fore.YELLOW, "⚠️ "),
            "info": (Fore.CYAN, "ℹ️ "),
            "loading": (Fore.BLUE, "⏳")
        }

        color, icon = styles.get(status_type, (Fore.WHITE, "📝"))
        print(f"\n{color}{icon} {message}")

    def display_section(self, title: str):
        """Display a simple section header."""
        print(f"\n{Fore.YELLOW}{Style.BRIGHT}📋 {title}")
        print(Fore.YELLOW + "-" * 40)

    def get_user_choice(self, prompt: str, valid_choices: List[str]) -> str:
        """
        Get and validate a user choice from a specific list.
        """
        while True:
            try:
                choice = input(f"\n{Fore.CYAN}🎯 {prompt}: {Style.RESET_ALL}").strip()
                if choice in valid_choices:
                    return choice
                else:
                    self.display_status(f"Invalid choice. Options: {', '.join(valid_choices)}", "error")
            except KeyboardInterrupt:
                self.display_status("Operation cancelled by user", "warning")
                sys.exit(0)
            except Exception as e:
                self.display_status(f"Input error: {str(e)}", "error")

    def get_user_input(self, prompt: str, default: str = "") -> str:
        """
        Get general string input from the user.
        """
        try:
            prompt_text = f" {prompt}"
            if default:
                prompt_text += f" [{default}]"
            
            user_input = input(f"{Fore.CYAN}{prompt_text}: {Style.RESET_ALL}").strip()
            return user_input if user_input else default
        except KeyboardInterrupt:
            self.display_status("Operation cancelled by user", "warning")
            sys.exit(0)

    def get_confirmation(self, prompt: str, default: str = "no") -> bool:
        """Get yes/no confirmation from user."""
        while True:
            response = self.get_user_input(f"{prompt} (yes/no)", default).lower()
            if response in ['y', 'yes']:
                return True
            elif response in ['n', 'no']:
                return False
            else:
                self.display_status("Please enter 'yes' or 'no'", "error")

    def pause(self, message: str = "Press Enter to test connection..."):
        """Pause execution until user presses Enter."""
        input(f"\n{Style.DIM}⏸️  {message}{Style.RESET_ALL}")

    # ==================== DEVICE SELECTION LOGIC ====================

    def display_device_list(self, devices: List[Dict[str, Any]], show_status: bool = True):
        """
        Display a formatted table of devices using Tabulate.
        """
        if not devices:
            self.display_status("No devices available", "warning")
            return

        print("\n📱 Available Devices:")
        
        table_data = []
        for i, device in enumerate(devices, 1):
            hostname = device.get('hostname', 'Unknown')
            ip = device.get('ip', 'Unknown')
            role = device.get('role', 'Unknown')
            
            row = [i, hostname, ip, role]
            
            if show_status and 'status' in device:
                status = device.get('status', 'Unknown')
                status_icon = "✅" if status == "success" else "❌"
                row.append(status_icon)
            
            table_data.append(row)

        headers = ["#", "Hostname", "IP Address", "Role"]
        if show_status and any('status' in d for d in devices):
            headers.append("Status")

        print(tabulate(table_data, headers=headers, tablefmt="simple"))

    def select_device(self, devices: List[Dict[str, Any]], prompt: str = "Select device") -> Optional[Dict[str, Any]]:
        """
        Display list and select a SINGLE device.
        """
        self.clear_screen()
        self.display_header(prompt, "s")

        if not devices:
            self.display_status("No devices available", "error")
            return None

        self.display_device_list(devices, show_status=True)

        valid_choices = [str(i) for i in range(1, len(devices) + 1)]
        valid_choices.append("0") # Allow 0 for back

        print(f"\n{Style.DIM}(Enter '0' to cancel)")
        choice = self.get_user_choice("Select device number", valid_choices)

        if choice == "0":
            return None

        return devices[int(choice) - 1]

    def select_multiple_devices(self, devices: List[Dict[str, Any]], prompt: str = "Select devices") -> List[Dict[str, Any]]:
        """
        Display list and select MULTIPLE devices (comma separated or 'all').
        """
        self.clear_screen()
        self.display_header(prompt, "b", "Device Selection")

        if not devices:
            self.display_status("No devices available", "error")
            return []

        self.display_device_list(devices, show_status=True)

        print(f"\n{Fore.YELLOW}💡 Options:")
        print(f"   • Enter numbers like: {Fore.WHITE}1,3,5")
        print(f"   • Type {Fore.WHITE}'all'{Fore.YELLOW} for all devices")
        print(f"   • Type {Fore.WHITE}'back'{Fore.YELLOW} to cancel")

        while True:
            choices_input = self.get_user_input("Enter your choice")
            clean_input = choices_input.strip().lower()

            if clean_input == 'all':
                self.display_status(f"Selected ALL {len(devices)} devices", "success")
                return devices

            elif clean_input == 'back' or clean_input == '0':
                self.display_status("Selection cancelled", "info")
                return []

            elif clean_input:
                try:
                    # Parse comma separated integers
                    indices = [int(x.strip()) for x in choices_input.split(',') if x.strip().isdigit()]
                    
                    selected_devices = []
                    invalid_indices = []

                    for idx in indices:
                        if 1 <= idx <= len(devices):
                            selected_devices.append(devices[idx - 1])
                        else:
                            invalid_indices.append(idx)

                    if invalid_indices:
                        self.display_status(f"Invalid numbers ignored: {invalid_indices}", "warning")

                    if selected_devices:
                        names = [d.get('hostname', d.get('ip')) for d in selected_devices]
                        self.display_status(f"Selected: {', '.join(names)}", "success")
                        return selected_devices
                    else:
                        self.display_status("No valid devices selected", "error")

                except ValueError:
                    self.display_status("Invalid format. Use numbers (1,2) or 'all'", "error")
            else:
                self.display_status("Please make a selection", "error")

    def display_results_table(self, headers: List[str], data: List[List[Any]], title: str = ""):
        """
        Display data in a formatted table using Tabulate.
        """
        if title:
            self.display_section(title)

        if not data:
            self.display_status("No data to display", "info")
            return

        # Use 'grid' format for detailed reports, 'simple' for lists
        print(tabulate(data, headers=headers, tablefmt="grid"))
