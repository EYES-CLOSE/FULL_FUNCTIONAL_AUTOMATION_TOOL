"""
Log Analysis Module (Dashboard Edition)
Fetches device logs safely (without pipe commands) and highlights errors.
"""

from colorama import Fore, Style
from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter

prompter = MenuDisplay()

def analyze_logs(connection):
    """
    [Menu Option 1] Analyze Device Logs
    """
    prompter.clear_screen()
    prompter.display_section("Device Log Analysis")
    prompter.display_status("Downloading log buffer...", "loading")

    try:
        # FIX: Removed "| last 100" because your router rejected it.
        # We now fetch the whole log and filter it in Python.
        output = connection.send_command("show logging")
        
        # Split and take the last 50 lines using Python slicing
        all_lines = output.splitlines()
        recent_lines = all_lines[-50:] if len(all_lines) > 50 else all_lines
        
        print(f"\n{Fore.CYAN}📜 Recent Log Events (Last 50):{Style.RESET_ALL}")
        print(f"{Style.DIM}" + "-" * 80 + f"{Style.RESET_ALL}")

        issues_found = 0
        
        for line in recent_lines:
            line = line.strip()
            if not line: continue

            # --- COLOR LOGIC ---
            line_lower = line.lower()

            # Critical Errors (Red)
            if any(x in line_lower for x in ["error", "fail", "critical", "alert", "emergency", "invalid input", "overlap"]):
                print(f"{Fore.RED}🔴 {line}{Style.RESET_ALL}")
                issues_found += 1
            
            # Warnings/Changes (Yellow)
            elif any(x in line_lower for x in ["warning", "changed state to down", "duplex mismatch", "collision"]):
                print(f"{Fore.YELLOW}⚠️  {line}{Style.RESET_ALL}")
                issues_found += 1
            
            # Success/Up (Green)
            elif "changed state to up" in line_lower:
                print(f"{Fore.GREEN}✅ {line}{Style.RESET_ALL}")
            
            # Metadata/Headers (Grey)
            elif "syslog" in line_lower or "logging" in line_lower or "begin" in line_lower:
                print(f"{Style.DIM}{line}{Style.RESET_ALL}")
            
            else:
                print(f"   {line}")

        print(f"{Style.DIM}" + "-" * 80 + f"{Style.RESET_ALL}")
        
        if issues_found > 0:
            print(f"\n{Fore.YELLOW}💡 Analysis: {issues_found} potential issues found. Review Red/Yellow lines.{Style.RESET_ALL}")
        else:
            print(f"\n{Fore.GREEN}✅ Analysis: Logs appear clean (No critical keywords found).{Style.RESET_ALL}")

    except Exception as e:
        DataPrinter.print_error_details(e, "Log Fetch Failed")

    prompter.pause()