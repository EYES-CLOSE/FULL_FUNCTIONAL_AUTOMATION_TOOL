"""
Backup Module (Dashboard Edition)
Handles saving configurations with a summary report.
"""

import os
from datetime import datetime
from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter

prompter = MenuDisplay()

def perform_backup(connection):
    """
    [Menu Option 4] Backup Configuration
    """
    prompter.display_section("Configuration Backup Wizard")

    # 1. User Input
    note = prompter.get_user_input("Add a label to filename (optional)", default="manual")

    # 2. Process
    prompter.display_status("Resolving hostname...", "loading")
    try:
        hostname = connection.find_prompt().replace("#", "").replace(">", "").strip()
    except:
        hostname = "device"

    prompter.display_status(f"Downloading running-config from {hostname}...", "loading")
    
    try:
        config_data = connection.send_command("show running-config")
        
        if not config_data or "Invalid" in config_data:
            prompter.display_status("Failed to download valid configuration.", "error")
            return

        # 3. File Operations
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        safe_note = note.replace(" ", "_")
        filename = f"{hostname}_{timestamp}_{safe_note}.cfg"
        
        save_dir = "output/configs"
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)
            
        full_path = os.path.join(save_dir, filename)
        
        with open(full_path, "w") as file:
            file.write(config_data)

        # 4. Success Summary Table
        prompter.display_status("Backup Saved Successfully!", "success")
        
        summary_data = [
            ["Hostname", hostname],
            ["Lines", len(config_data.splitlines())],
            ["Size (KB)", f"{len(config_data)/1024:.2f} KB"],
            ["Location", full_path]
        ]
        DataPrinter.print_kv_table(dict(summary_data), title="Backup Receipt")

    except Exception as e:
        DataPrinter.print_error_details(e, "Backup Failed")

    prompter.pause()