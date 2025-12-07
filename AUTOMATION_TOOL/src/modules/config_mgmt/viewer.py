"""
Configuration Viewer Module (Dashboard Edition)
Handles displaying Running and Startup configurations with clean formatting.
"""

from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter
from colorama import Fore, Style

prompter = MenuDisplay()

def view_active_config(connection):
    """
    [Menu Option 1] View Active Config
    """
    prompter.clear_screen()
    prompter.display_section("Active Running Configuration")
    prompter.display_status("Downloading configuration from RAM...", "loading")
    
    try:
        config_data = connection.send_command("show running-config")
        # Use the nice printer block
        DataPrinter.print_config_block(config_data, title="Running Config")
        
    except Exception as e:
        DataPrinter.print_error_details(e, "Fetch Failed")
    
    prompter.pause()


def view_startup_config(connection):
    """
    [Menu Option 2] View Startup Config
    """
    prompter.display_section("Saved Startup Configuration")
    prompter.display_status("Reading configuration from NVRAM...", "loading")
    
    try:
        config_data = connection.send_command("show startup-config")
        
        # Smart Check for Empty NVRAM
        if "not present" in config_data or "Error opening" in config_data:
            print(f"\n{Fore.RED}❌ ERROR: Startup Configuration is missing!{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}   The device will lose settings if rebooted.{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}   Recommendation: Run 'write memory' immediately.{Style.RESET_ALL}")
        else:
            DataPrinter.print_config_block(config_data, title="Startup Config")
            
    except Exception as e:
        DataPrinter.print_error_details(e, "Fetch Failed")

    prompter.pause()


def compare_configs(connection):
    """
    [Menu Option 3] Drift Analysis
    """
    prompter.display_section("Configuration Drift Analysis")
    prompter.display_status("Downloading configurations to compare...", "loading")
    
    try:
        # Fetch both silently
        running = connection.send_command("show running-config")
        startup = connection.send_command("show startup-config")

        # Validate
        if "not present" in startup:
            prompter.display_status("Cannot compare: Startup Config is empty.", "error")
            prompter.pause()
            return

        # Use the Printer to show side-by-side diff
        DataPrinter.print_comparison(
            before=startup, 
            after=running, 
            title="Drift Analysis (Startup vs Running)"
        )

    except Exception as e:
        DataPrinter.print_error_details(e, "Comparison Failed")

    prompter.pause()