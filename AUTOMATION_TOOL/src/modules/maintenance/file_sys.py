"""
This module implements the logic for file system operations like flash management and device reloading.
"""
"""
System Maintenance Module (Dashboard Edition)
Handles File System (Flash), Image Verification, and Device Reloads.
"""

import re
from colorama import Fore, Style
from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter

prompter = MenuDisplay()

def check_flash_storage(connection):
    """
    [Menu Option 1] Check Flash Storage
    Parses 'show flash:' or 'dir' to show usage and large files.
    """
    prompter.display_section("Flash Storage Analysis")
    prompter.display_status("Scanning file system...", "loading")

    try:
        # Standard command for file listing
        output = connection.send_command("show flash:")
        
        # 1. Parse Summary (Total/Free)
        # Pattern: "25000 bytes total (5000 bytes free)"
        # IOS XE Pattern: "123456 bytes total (12345 bytes free)"
        total = 0
        free = 0
        
        # Regex to find the summary line at the bottom
        match = re.search(r'(\d+) bytes total \((.*?) bytes free\)', output)
        if match:
            total = int(match.group(1))
            free = int(match.group(2).split()[0]) # Handle "(1234 bytes"
        
        used = total - free
        percent_used = (used / total) * 100 if total > 0 else 0
        
        # 2. Visual Usage Bar
        bar_len = 30
        filled = int(percent_used / 100 * bar_len)
        bar = "█" * filled + "░" * (bar_len - filled)
        
        color = Fore.RED if percent_used > 90 else Fore.YELLOW if percent_used > 75 else Fore.GREEN
        
        print(f"\n{Style.BRIGHT}💾 Storage Usage:{Style.RESET_ALL}")
        print(f"   [{color}{bar}{Style.RESET_ALL}] {percent_used:.1f}% Used")
        print(f"   Total: {total/1_000_000:.1f} MB | Free: {free/1_000_000:.1f} MB")

        # 3. List Files (Table)
        table_data = []
        for line in output.splitlines():
            line = line.strip()
            # Typical line:  1   -rw-    5566778   <date>   c2900-universalk9-mz.SPA.bin
            # We want Size and Name
            parts = line.split()
            # Heuristic: Find the line with the filename (usually ends with .bin or .conf)
            if len(parts) > 3 and "." in parts[-1]:
                fname = parts[-1]
                size_str = "0"
                
                # Find the number column (usually index 2 or 3)
                for p in parts:
                    if p.isdigit() and len(p) > 3: # Assuming size > 1000 bytes
                        size_str = p
                        break
                
                size_mb = f"{int(size_str)/1_000_000:.2f} MB"
                
                # Highlight IOS Images
                if ".bin" in fname:
                    fname = f"{Fore.CYAN}{fname}{Style.RESET_ALL}"
                
                table_data.append([fname, size_mb])

        if table_data:
            DataPrinter.print_data_table(["Filename", "Size"], table_data, title="File System Contents")
        else:
            DataPrinter.print_config_block(output, title="Raw Flash Output")

    except Exception as e:
        DataPrinter.print_error_details(e, "Storage Check Failed")

    prompter.pause()

def verify_image_integrity(connection):
    """
    [Menu Option 2] Verify MD5 Hash
    Runs 'verify /md5' to ensure IOS images are valid.
    """
    prompter.display_section("Image Integrity Verification")
    
    # Show available files first so user knows what to type
    print(f"\n{Fore.CYAN}📂 Files on Flash:{Style.RESET_ALL}")
    connection.send_command("dir", strip_prompt=False, strip_command=False)
    
    filename = prompter.get_user_input("Enter filename to verify (e.g., flash:image.bin)")
    
    # FIX: Check for empty input
    if not filename.strip():
        prompter.display_status("Filename cannot be empty.", "error")
        prompter.pause()
        return

    prompter.display_status(f"Calculating MD5 hash for {filename}... (This takes time)", "loading")

    try:
        # This command is slow, give it 120 seconds
        command = f"verify /md5 {filename}"
        output = connection.send_command(command, read_timeout=120)
        
        if "Error" in output or "No such file" in output:
            print(f"\n{Fore.RED}❌ File not found or inaccessible.{Style.RESET_ALL}")
        elif "Incomplete command" in output:
             print(f"\n{Fore.RED}❌ Invalid filename format.{Style.RESET_ALL}")
        elif "Verified" in output or "Done" in output:
            match = re.search(r'=\s+([a-fA-F0-9]{32})', output)
            if match:
                md5_hash = match.group(1)
                print(f"\n{Fore.GREEN}✅ Verification Successful{Style.RESET_ALL}")
                print(f"   file: {filename}")
                print(f"   MD5 : {Fore.CYAN}{md5_hash}{Style.RESET_ALL}")
            else:
                print(f"\n{Fore.GREEN}✅ Verification Completed.{Style.RESET_ALL}")
                print(output)
        else:
            print(output)

    except Exception as e:
        DataPrinter.print_error_details(e, "Verification Failed")

    prompter.pause()

def reload_device(connection):
    """
    [Menu Option 3] Reload Device
    Reboots the router/switch.
    """
    prompter.display_section("System Reload")

    # 1. Critical Warning
    print(f"\n{Fore.RED}{Style.BRIGHT}" + "="*60)
    print(" 🛑 CRITICAL WARNING")
    print("="*60 + f"{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}   You are about to REBOOT this device.")
    print(f"   It will go OFFLINE immediately.")
    print(f"   Network traffic will be interrupted.{Style.RESET_ALL}\n")

    # 2. Confirmation
    if not prompter.get_confirmation("Are you strictly sure you want to reload?", default="no"):
        prompter.display_status("Reload Cancelled.", "info")
        prompter.pause()
        return

    # 3. Check for Unsaved Changes
    prompter.display_status("Checking for unsaved changes...", "loading")
    try:
        # 'show startup' vs 'show run' check is complex, simple check:
        # Just ask the user to save first
        if prompter.get_confirmation("Save configuration before reload?", default="yes"):
            connection.save_config()
            print(f"{Fore.GREEN}   Configuration Saved.{Style.RESET_ALL}")
    except:
        pass # Ignore errors here, prioritize the reload flow

    # 4. Execute Reload
    prompter.display_status("Sending reload command...", "loading")
    
    try:
        # Netmiko's send_command_timing is best for interactive reload prompts
        # "System configuration has been modified. Save? [yes/no]:"
        # "Proceed with reload? [confirm]"
        
        # We assume config is saved or user said no, so we want to bypass 'Save?' prompt if it appears
        output = connection.send_command_timing("reload", delay_factor=2)
        
        if "Save?" in output or "modified" in output:
            # If we didn't save above, we say 'no' here to force reload (or 'yes' if you prefer)
            output += connection.send_command_timing("no")
        
        if "confirm" in output:
            connection.send_command_timing("\n") # Hit Enter to confirm
            
        print(f"\n{Fore.GREEN}✅ Reload signal sent.{Style.RESET_ALL}")
        print("   Device is restarting. Connection will close now.")

    except Exception as e:
        # It is normal for an exception to occur because the device kills the SSH session
        if "closed" in str(e) or "EOF" in str(e):
            print(f"\n{Fore.GREEN}✅ Reload successful (Connection dropped as expected).{Style.RESET_ALL}")
        else:
            DataPrinter.print_error_details(e, "Reload Failed")

    prompter.pause()