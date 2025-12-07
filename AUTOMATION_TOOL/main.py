"""
Network Automation Toolkit - Main Controller
Entry point for the CLI application.
Supports Single and Bulk workflows with identical menu structures.

FIXED: Implemented persistent connection management for both Single and Bulk modes.
The user is prevented from entering the Operations Menu if the initial connection attempt fails.
"""
import sys
import os
import logging
from typing import Optional, Tuple, List, Dict, Any
from dotenv import load_dotenv
from netmiko import BaseConnection # Added for type hinting in disconnect

# Load environment variables from .env file
load_dotenv()

# --- SILENCE DEBUG LOGS ---
logging.getLogger("netmiko").setLevel(logging.WARNING)
logging.getLogger("paramiko").setLevel(logging.WARNING)

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# --- CORE IMPORTS ---
# Assuming these modules exist in your project structure
from src.core.utils.logging_config import setup_logging 
from src.core.connection import Connection
from src.interface.prompter import MenuDisplay, UserCancelledException
from src.interface.printer import DataPrinter
from src.interface.menu_map import MAIN_MENU, SUB_MENUS


# --- MODULE IMPORTS ---
from src.modules.config_mgmt import viewer, backup, change
from src.modules.monitoring import interface, resources
from src.modules.compliance import security, standards
from src.modules.troubleshooting import logs, protocols
from src.modules.connectivity import ping_trace
from src.modules.inventory import hardware
from src.modules.reporting import report_gen
from src.modules.maintenance import file_sys

# Initialize Global Objects
prompter = MenuDisplay()
printer = DataPrinter()
connector = Connection()
logger = logging.getLogger(__name__) 

CONFIG_FILE = "settings/devices_list.yaml"

# ==============================================================================
#  HELPER FUNCTIONS (load_inventory, get_credentials_from_user, print_dynamic_menu)
# ==============================================================================

def load_inventory():
    """Load devices from the config file."""
    prompter.display_status(f"Loading inventory from {CONFIG_FILE}...", "loading")
    devices = connector.load_device_inventory(CONFIG_FILE)
    
    if devices:
        prompter.display_status(f"Successfully loaded {len(devices)} devices.", "success")
    else:
        prompter.display_status("No devices found or file missing.", "warning")
    
    return devices


def get_credentials_from_user() -> Optional[Tuple[str, str, str]]:
    """Prompts the user for credentials."""
    prompter.clear_screen()
    prompter.display_header("Enter  Credentials ","s")
    prompter.display_section("Enter Credentials")
    
    default_username = ""
    default_password = ""
    default_secret = ""

    try:
        default_creds_path = os.path.join("settings/credentials/credentials.yaml")
        # NOTE: Assumes YAML is imported/available.
        import yaml
        with open(default_creds_path, "r") as file:
            creds = yaml.safe_load(file)
            default_username = creds.get("Credentials", {}).get("username", "")
            default_password = creds.get("Credentials", {}).get("password", "")
            default_secret = creds.get("Credentials", {}).get("secret", "")
    except FileNotFoundError:
        logger.info("No default credentials file found...")
    except Exception as e:
        logger.warning(f"Error loading default credentials: {e}")

    max_attempts = 3
    attempt = 0

    while attempt < max_attempts:
        try:
            username = prompter.get_user_input("Enter username")
            if not username:
                prompter.display_status("Username cannot be empty", "error")
                attempt += 1
                continue
                
            if default_username and username != default_username:
                prompter.display_status("Username doesn't match default", "warning")

            password = prompter.get_user_input("Enter password")
            if not password:
                prompter.display_status("Password cannot be empty", "error")
                attempt += 1
                continue

            secret_input = prompter.get_user_input("Enter enable secret (press Enter to use password)" )
            secret = secret_input if secret_input else password

            prompter.display_status(f"Credentials set for user: {username}", "success")
            return (username, password, secret)

        except UserCancelledException:
            prompter.display_status("Credential input cancelled by user", "warning")
            return None
        except Exception as e:
            attempt += 1
            logger.error(f"Credential input error: {e}", exc_info=True)
            if attempt < max_attempts:
                prompter.display_status(
                    f"Error: {str(e)}. Please try again ({attempt}/{max_attempts})",
                    "error",
                )
            else:
                prompter.display_status("Maximum attempts reached. Please try again later.", "error")
                return None
    return None

def print_dynamic_menu(menu_dict: dict):
    """Helper to print menu items from the dictionary."""
    sorted_keys = sorted(menu_dict.keys(), key=lambda k: int(k) if k != "0" else 999)
    print("") 
    for key in sorted_keys:
        item = menu_dict[key]
        label = item.get("label", "Unknown")
        icon = item.get("icon", "")
        print(f"{key}. {icon}  {label}")


# ==============================================================================
#  THE UNIVERSAL EXECUTOR (Revised for Bulk Persistent Mode)
# ==============================================================================
def execute_task(devices: List[Dict], category_key: str, operation_func: callable, active_connection: Optional[BaseConnection]=None, active_connections_list: Optional[List[BaseConnection]]=None):
    """
    Handles execution across three modes: Single Persistent, Bulk Persistent, or Bulk Per-Task.
    """
    total = len(devices)
    menu_title = SUB_MENUS[category_key]["title"]

    # ----------------------------------------------------
    # 1. Handle Single/Persistent Mode
    # ----------------------------------------------------
    if active_connection:
        device = devices[0]
        hostname = device.get('hostname', device.get('ip'))
        
        prompter.clear_screen()
        prompter.display_header(menu_title, "s", f"Connected to {hostname}")
        print("-" * 60)
        
        try:
            operation_func(active_connection)
        except Exception as e:
            printer.print_error_details(e, f"Task Failed on {hostname}")
        
        prompter.pause()
        return

    # ----------------------------------------------------
    # 2. Handle Bulk/Persistent Mode (Running against pre-connected sessions)
    # ----------------------------------------------------
    if active_connections_list:
        
        prompter.clear_screen()
        prompter.display_header(menu_title, "b", f"Running task on {total} connected devices")
        print("-" * 60)

        # Iterate through both the device list (for details) and the connection list (for the session)
        for index, (device, connection) in enumerate(zip(devices, active_connections_list), 1):
            hostname = device.get('hostname', device.get('ip'))
            prompter.display_status(f"Processing {hostname}...", "loading")
            
            try:
                # RUN THE SELECTED TOOL using the persistent connection from the list
                operation_func(connection)
            except Exception as e:
                printer.print_error_details(e, f"Task Failed on {hostname}")
            
        prompter.display_status("Bulk Persistent Operation Complete.", "success")
        prompter.pause("Return to Menu")
        return

    # ----------------------------------------------------
    # 3. Handle Bulk/Per-Task Mode (Original connect/disconnect loop)
    # ----------------------------------------------------
    
    # This block executes if both active_connection and active_connections_list are None
    for index, device in enumerate(devices, 1):
        hostname = device.get('hostname', device.get('ip'))
        
        prompter.clear_screen()
        prompter.display_header(menu_title, "b", f"Processing Device {index}/{total}: {hostname}")
        print("-" * 60)

        # Connect
        prompter.display_status(f"Connecting to {hostname}...", "loading")
        result = connector.connect_to_device(device) 

        if result['success']:
            try:
                operation_func(result['connection'])
            except Exception as e:
                printer.print_error_details(e, f"Task Failed on {hostname}")
                prompter.pause()
            finally:
                connector.disconnect_device(result['connection'])
        else:
            printer.print_error_details(Exception(result.get('error')), f"Connection Failed: {hostname}")
            prompter.pause()

    if total > 1:
        prompter.display_status("Bulk Operation Sequence Complete.", "success")
        prompter.pause("Return to Menu")


# ==============================================================================
#  SINGLE DEVICE WORKFLOW (Manages persistent connection)
# ==============================================================================
def handle_single_workflow(all_devices: List[Dict], credentials: Tuple[str, str, str]):
    """
    Selects a device, attempts connection once. If successful, enters the Operations menu 
    with a persistent connection. If failed, returns to the Main Menu immediately.
    """
    selected = prompter.select_device(all_devices)
    if not selected:
        return

    # Inject Credentials into the selected device
    username, password, secret = credentials
    selected['username'] = username
    selected['password'] = password
    selected['secret'] = secret

    # Attempt Connection (ONCE)
    prompter.display_status(f"Connecting to {selected.get('ip')}...", "loading")
    connection_result = connector.connect_to_device(selected) 

    # CRITICAL CHECK: If connection fails, stop here.
    if not connection_result['success']:
        prompter.pause("Connection failed. Returning to Main Menu.")
        return 

    # Connection Successful - Enter Operations Loop
    active_connection = connection_result['connection']
    try:
        hostname = selected.get('hostname', selected.get('ip'))
        prompter.display_status(f"Connection Successful to {hostname}! Persistent session active.", "success")
        prompter.pause()
        
        # Pass the live connection object to the menu loop for persistent use
        run_menu_logic([selected], active_connection=active_connection) 
        
    finally:
        # Disconnect ONLY when the user exits the Operations menu
        connector.disconnect_device(active_connection)
        prompter.display_status(f"Disconnected from {hostname}.", "info")
        prompter.pause("Press Enter to return to Main Menu.")


# ==============================================================================
#  BULK DEVICE WORKFLOW (Manages persistent connections for all selected devices)
# ==============================================================================
def handle_bulk_workflow(all_devices: List[Dict], credentials: Tuple[str, str, str]):
    """
    Selects multiple devices, attempts persistent connection to all of them.
    If successful, enters the menu with active connections.
    """
    selected_list = prompter.select_multiple_devices(all_devices)
    if not selected_list:
        return

    # 1. Inject credentials into all selected devices
    username, password, secret = credentials
    for device in selected_list:
        device['username'] = username
        device['password'] = password
        device['secret'] = secret

    successful_connections = []
    
    prompter.display_status(f"Attempting persistent connection to {len(selected_list)} devices...", "loading")
    
    # 2. Connect to all devices and collect successful sessions (Sequential connection for simplicity)
    for device in selected_list:
        connection_result = connector.connect_to_device(device)
        if connection_result['success']:
            successful_connections.append(connection_result['connection'])
        else:
            # If any connection fails, stop the bulk attempt
            logger.error(f"Bulk connection failed for {device.get('ip')}: {connection_result.get('error')}")
            prompter.display_status(f"Bulk connection failed for {device.get('ip')}. Stopping.", "error")
            
            # Ensure all already successful connections are disconnected before returning
            for conn in successful_connections:
                connector.disconnect_device(conn)
            
            prompter.pause("Press Enter to return to Main Menu.")
            return

    # 3. All connections succeeded - Enter Operations Loop
    try:
        prompter.display_status(f"Connection Successful! Persistent session active for {len(selected_list)} devices.", "success")
        prompter.pause()
        
        # Pass the original list of device dictionaries and the list of active connection sessions
        run_menu_logic(selected_list, active_connections_list=successful_connections)
        
    finally:
        # 4. Disconnect ONLY when the user exits the Operations menu
        prompter.display_status(f"Disconnecting {len(successful_connections)} persistent sessions...", "loading")
        for conn in successful_connections:
            connector.disconnect_device(conn)
        
        prompter.display_status("All devices disconnected.", "info")
        prompter.pause("Press Enter to return to Main Menu.")


# ==============================================================================
#  MENU LOGIC (Maps Selections to Functions - Unified)
# ==============================================================================
def run_menu_logic(devices: List[Dict], active_connection: Optional[BaseConnection]=None, active_connections_list: Optional[List[BaseConnection]]=None):
    """
    The Unified Menu Loop.
    Determines execution flow based on the presence of connection objects.
    """
    is_single_persistent = (len(devices) == 1 and active_connection is not None)
    is_bulk_persistent = (len(devices) > 1 and active_connections_list is not None)
    
    # Fallback to per-task bulk if persistent list is empty (shouldn't happen in the new flow)
    is_bulk_per_task = (len(devices) > 1 and not is_bulk_persistent)
    
    count = len(devices)
    header_type = "s" if is_single_persistent else "b" 
    role = f"Targeting {count} Device(s)"

    while True:
        prompter.clear_screen()
        
        # Display the target or a generic header
        target_name = devices[0].get('hostname', devices[0].get('ip')) if is_single_persistent else "Operations Menu"
        prompter.display_header(target_name, header_type, role)

        # Show Main Menu
        print_dynamic_menu(MAIN_MENU)
        
        choice = prompter.get_user_choice("Select Module", list(MAIN_MENU.keys()))

        if choice == "0":
            break # Exit to the device disconnect stage

        # --- DYNAMIC SUB-MENU LOADING (Inner Loop) ---
        menu_map = {
            "1": "config_mgmt", "2": "monitoring", "3": "compliance",
            "4": "troubleshooting", "5": "connectivity", "6": "inventory",
            "7": "reporting", "8": "maintenance"
        }
        
        category = menu_map.get(choice)
        if not category:
            continue

        sub_options = SUB_MENUS[category]["options"]
        while True:
            prompter.clear_screen()
            prompter.display_header(SUB_MENUS[category]["title"], header_type)
            print_dynamic_menu(sub_options)
            
            sub_choice = prompter.get_user_choice("Select Action", list(sub_options.keys()))
            
            if sub_choice == "0":
                break # Go back to Main Module Menu

            # --- FUNCTION MAPPING ---
            task = None
            if choice == "1":
                if sub_choice == "1": task = viewer.view_active_config
                elif sub_choice == "2": task = viewer.view_startup_config
                elif sub_choice == "3": task = viewer.compare_configs
                elif sub_choice == "4": task = backup.perform_backup
                elif sub_choice == "5": task = change.rollback_configuration
                elif sub_choice == "6": task = change.deploy_configuration
            
            elif choice == "2":
                if sub_choice == "1": task = interface.check_interface_metrics
                elif sub_choice == "2": task = resources.check_cpu_memory
                elif sub_choice == "3": task = resources.check_environment
                elif sub_choice == "4": task = interface.check_transceiver_levels

            elif choice == "3":
                if sub_choice == "1": task = security.run_security_audit
                elif sub_choice == "2": task = standards.check_firmware_compliance
                elif sub_choice == "3": task = security.check_port_security
                elif sub_choice == "4": task = security.audit_user_accounts

            elif choice == "4":
                if sub_choice == "1": task = logs.analyze_logs
                elif sub_choice == "2": task = protocols.check_spanning_tree
                elif sub_choice == "3": task = protocols.check_routing_neighbors
                elif sub_choice == "4": task = protocols.check_interface_summary

            elif choice == "5":
                if sub_choice == "1": task = ping_trace.interactive_ping
                elif sub_choice == "2": task = ping_trace.interactive_trace
                elif sub_choice == "3": task = ping_trace.lookup_arp
                elif sub_choice == "4": task = ping_trace.lookup_mac

            elif choice == "6":
                if sub_choice == "1": task = hardware.check_hardware_inventory
                elif sub_choice == "2": task = hardware.check_cdp_neighbors
                elif sub_choice == "3": task = hardware.check_lldp_neighbors
                elif sub_choice == "4": task = hardware.check_license_usage

            elif choice == "7":
                if sub_choice == "1": task = report_gen.generate_device_scorecard
                elif sub_choice == "2": task = report_gen.export_inventory_csv
                elif sub_choice == "3": task = report_gen.export_interface_stats
                elif sub_choice == "4": task = report_gen.generate_tech_support

            elif choice == "8":
                if sub_choice == "1": task = file_sys.check_flash_storage
                elif sub_choice == "2": task = file_sys.verify_image_integrity
                elif sub_choice == "3": task = file_sys.reload_device

            # EXECUTE: Pass connections based on mode
            if task:
                execute_task(devices, category, task, active_connection=active_connection, active_connections_list=active_connections_list)
            else:
                prompter.display_status("Feature not linked yet.", "warning")
                prompter.pause()

# ==============================================================================
#  MAIN ENTRY POINT (Mode Selection Loop)
# ==============================================================================

def main():
    """Application Entry Point."""
    try:
        setup_logging()
        prompter.clear_screen()
        prompter.display_main_header("NETWORK AUTOMATION TOOLKIT v2.0")
        
        # 1. Load Inventory
        all_devices = load_inventory()
        prompter.pause()

        if not all_devices:
            logger.error("No devices loaded. Exiting application.")
            return
        
        # 2. Test connectivity (initial check only for status display)
        prompter.display_status("Testing connectivity for loaded devices...", "loading")
        updated_devices = []
        for device in all_devices:
            connectivity_result = connector.test_connectivity(device)
            device['status'] = 'success' if connectivity_result['success'] else 'error'
            updated_devices.append(device)
        all_devices = updated_devices
        prompter.display_status("Connectivity tests complete.", "info")
        prompter.pause("Press Enter to continue...")
        
        
        # 3. Get Credentials ONCE
        credentials = get_credentials_from_user()
        if not credentials:
            return


        # 4. Enter Main Mode Selection Loop
        while True:
            prompter.clear_screen()
            prompter.display_main_header("MAIN MENU")
            print("\n1. 👤 Single Device Interaction")
            print("2. 👥 Bulk Operations")
            print("3. ⚙️  Settings (Reload Inventory)")
            print("0. 🚪 Exit")

            choice = prompter.get_user_choice("Select Mode", ["1", "2", "3", "0"])

            # --- SINGLE MODE (Uses persistence handler) ---
            if choice == "1":
                handle_single_workflow(all_devices, credentials) 
                
            # --- BULK MODE (Uses persistence handler) ---
            elif choice == "2":
                handle_bulk_workflow(all_devices, credentials)

            # --- SETTINGS ---
            elif choice == "3":
                all_devices = load_inventory()
                prompter.pause()

            # --- EXIT ---
            elif choice == "0":
                prompter.display_status("Goodbye!", "success")
                sys.exit(0)

    except UserCancelledException:
        print("\n\n👋 User cancelled operation. Exiting.")
        logger.info("User cancelled operation. Exiting.")
    except Exception as e:
        logger.critical(f"CRITICAL SYSTEM ERROR: {e}", exc_info=True)
        printer.print_error_details(e, "CRITICAL SYSTEM ERROR")
        input("Press Enter to exit...")

if __name__ == "__main__":
    main()