"""
Configuration Change Module (Dashboard Edition)
Handles active changes (Push, Rollback) with strict visual warnings.
"""

import os
import time
from colorama import Fore, Style
from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter

prompter = MenuDisplay()

# --- HELPERS (Kept the logic fixes, improved visuals) ---

def _send_command_wrapper(connection, command: str):
    """Wrapper to handle interactive commands safely."""
    cmd_lower = command.lower()

    if "banner motd" in cmd_lower:
        connection.send_command(command, expect_string=r"Enter TEXT message", strip_prompt=False)
        output = connection.send_command("Authorized Access Only!\n^C", expect_string=r"#", strip_prompt=False)
        return True, output

    elif "crypto key generate rsa" in cmd_lower:
        if "modulus" not in cmd_lower:
            connection.send_command(command, expect_string=r"How many bits", strip_prompt=False)
            output = connection.send_command("2048", expect_string=r"#", strip_prompt=False)
        else:
            output = connection.send_command(command, read_timeout=60, strip_prompt=True)
        return True, output

    else:
        try:
            output = connection.send_config_set([command], exit_config_mode=False)
            return True, output
        except Exception as e:
            return False, str(e)

# --- ROLLBACK ---

def rollback_configuration(connection):
    """[Menu Option 5] Rollback"""
    prompter.clear_screen()
    prompter.display_header("Rollback Configuration Wizard", "s")
    prompter.display_section("Rollback Configuration")

    # Critical Warning Box
    print(f"\n{Fore.RED}{Style.BRIGHT}" + "="*60)
    print(" 🛑 CRITICAL WARNING")
    print("="*60 + f"{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}   This action will revert the device to 'Startup Config'.")
    print(f"   Any changes made since the last 'write memory' will be LOST.{Style.RESET_ALL}\n")

    if not prompter.get_confirmation("Are you strictly sure you want to proceed?", default="no"):
        prompter.display_status("Operation Cancelled.", "info")
        return

    prompter.display_status("Applying Rollback... (This may take time)", "loading")
    
    try:
        output = connection.send_command("configure replace nvram:startup-config force", expect_string=r"#")
        
        if "Rollback Done" in output or not output.strip():
            prompter.display_status("Rollback Successful. Device state restored.", "success")
        else:
            print(f"\n{Fore.YELLOW}Device Output:{Style.RESET_ALL}\n{output}")
            prompter.display_status("Rollback finished with potential warnings.", "warning")

    except Exception as e:
        DataPrinter.print_error_details(e, "Rollback Failed")

    prompter.pause()

# --- DEPLOY ---

def deploy_configuration(connection):
    """[Menu Option 6] Deploy Configuration"""
    prompter.clear_screen()
    prompter.display_section("Deploy Configuration Wizard")
    
    print(f"{Fore.CYAN}1.{Style.RESET_ALL} ⌨️  Type Commands Manually")
    print(f"{Fore.CYAN}2.{Style.RESET_ALL} 📂 Load Commands from File")
    
    source = prompter.get_user_choice("Select Source", ["1", "2"])
    commands_to_send = []

    # Source Selection Logic
    if source == "1":
        print(f"\n{Fore.YELLOW}📝 Enter commands (Type 'DONE' to finish):{Style.RESET_ALL}")
        while True:
            cmd = input(f"{Fore.GREEN}   > {Style.RESET_ALL}")
            if cmd.strip().upper() == "DONE": break
            if cmd.strip(): commands_to_send.append(cmd)

    elif source == "2":
        search_dir = "configurations"
        if not os.path.exists(search_dir): os.makedirs(search_dir)
        
        files = [f for f in os.listdir(search_dir) if f.endswith(('.cfg', '.txt'))]
        if not files:
            prompter.display_status(f"No config files found in '{search_dir}'", "error")
            return

        print(f"\n{Fore.CYAN}📂 Available Files:{Style.RESET_ALL}")
        table = [[i+1, f] for i, f in enumerate(files)]
        DataPrinter.print_data_table(["ID", "Filename"], table, title="Config Library")
            
        choice = prompter.get_user_choice("Select File ID", [str(i) for i in range(1, len(files)+1)])
        selected_file = files[int(choice) - 1]
        
        try:
            with open(os.path.join(search_dir, selected_file), "r") as f:
                raw = f.read().splitlines()
            
            # Clean up commands
            for cmd in raw:
                cmd = cmd.strip()
                if not cmd or cmd.startswith('!'): continue
                if any(x in cmd.lower() for x in ["enable", "conf t", "configure terminal", "end", "write memory", "exit"]):
                    continue # Silent skip for cleaner UI
                commands_to_send.append(cmd)
        except Exception as e:
            DataPrinter.print_error_details(e, "File Read Error")
            return

    if not commands_to_send:
        prompter.display_status("No valid commands found.", "warning")
        return

    # Preview
    print(f"\n{Fore.CYAN}📋 Preview of Actions:{Style.RESET_ALL}")
    print(f"{Style.DIM}" + "-"*40 + f"{Style.RESET_ALL}")
    for i, cmd in enumerate(commands_to_send, 1):
        print(f" {Fore.YELLOW}{i:02d}.{Style.RESET_ALL} {cmd}")
    print(f"{Style.DIM}" + "-"*40 + f"{Style.RESET_ALL}")

    if not prompter.get_confirmation("Push these commands to the device?", default="no"):
        return

    # Execution
    prompter.display_status("Pushing configuration...", "loading")
    
    try:
        connection.config_mode()
        
        for cmd in commands_to_send:
            print(f"   🚀 Sending: {cmd} ... ", end="", flush=True)
            success, out = _send_command_wrapper(connection, cmd)
            if success:
                print(f"{Fore.GREEN}OK{Style.RESET_ALL}")
            else:
                print(f"{Fore.RED}FAIL{Style.RESET_ALL}")
                print(f"      {Fore.RED}Error: {out}{Style.RESET_ALL}")
                break
        
        connection.exit_config_mode()
        
        if prompter.get_confirmation("Save configuration to NVRAM?", default="yes"):
            print("   💾 Saving...", end="", flush=True)
            connection.save_config()
            print(f"{Fore.GREEN} Done.{Style.RESET_ALL}")
        
        prompter.display_status("Deployment Cycle Complete.", "success")

    except Exception as e:
        DataPrinter.print_error_details(e, "Deployment Failed")
    
    prompter.pause()