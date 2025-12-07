"""
This module implements the logic for performing security audits on network devices.
"""
"""
Security Compliance Module (Dashboard Edition)
Audits device configuration against security best practices.
"""

import re
from colorama import Fore, Style
from src.interface.prompter import MenuDisplay
from src.interface.printer import DataPrinter

prompter = MenuDisplay()

# Define the "Gold Standard" Security Rules
SECURITY_RULES = [
    {"check": "service password-encryption", "name": "Password Encryption", "desc": "Encrypts plain-text passwords"},
    {"check": "no ip http server", "name": "Disable HTTP Server", "desc": "Prevents insecure web access"},
    {"check": "ip ssh version 2", "name": "SSH Version 2", "desc": "Uses secure SSHv2 protocol"},
    {"check": "no ip domain-lookup", "name": "Disable DNS Lookup", "desc": "Prevents DNS lag on typos"},
    {"check": "login local", "name": "Local Authentication", "desc": "Enforces username/password prompt"},
    {"check": "transport input ssh", "name": "SSH Transport Only", "desc": "Disables Telnet on VTY lines"}
]

def run_security_audit(connection):
    """
    [Menu Option 1] Standard Security Audit
    Checks running-config for presence/absence of critical security commands.
    """
    prompter.display_section("Security Hardening Audit")
    prompter.display_status("Scanning running configuration...", "loading")

    try:
        # Get the full config
        config = connection.send_command("show running-config")
        
        results_table = []
        pass_count = 0
        
        for rule in SECURITY_RULES:
            # Check if the command exists in the config
            # Note: exact match check is simple; for production, regex is better
            if rule["check"] in config:
                status = f"{Fore.GREEN}✅ PASS{Style.RESET_ALL}"
                pass_count += 1
            else:
                status = f"{Fore.RED}❌ FAIL{Style.RESET_ALL}"
            
            results_table.append([rule["name"], rule["desc"], status])

        # Display Report Card
        DataPrinter.print_data_table(
            ["Security Check", "Description", "Status"], 
            results_table, 
            title="Compliance Report Card"
        )

        # Summary Score
        score = (pass_count / len(SECURITY_RULES)) * 100
        color = Fore.GREEN if score == 100 else Fore.YELLOW if score > 70 else Fore.RED
        print(f"\n   🎯 Final Score: {color}{score:.1f}%{Style.RESET_ALL} ({pass_count}/{len(SECURITY_RULES)} passed)")

    except Exception as e:
        DataPrinter.print_error_details(e, "Audit Failed")

    prompter.pause()

def check_port_security(connection):
    """
    [Menu Option 3] Port Security Status
    Parses 'show port-security' to see violations.
    """
    prompter.display_section("Port Security Status")
    
    try:
        output = connection.send_command("show port-security")
        
        if "Invalid" in output:
            prompter.display_status("Port-security not enabled or supported.", "warning")
            return

        table_data = []
        # Example Output:
        # Interface  MaxAddress  CurrentAddr  SecurityViolation  Security Action
        # Gi0/1      1           1            0                  Shutdown
        
        for line in output.splitlines():
            parts = line.split()
            # Look for interface lines (e.g., Gi0/1)
            if len(parts) >= 5 and parts[0][0].isalpha() and parts[1].isdigit():
                interface = parts[0]
                max_mac = parts[1]
                curr_mac = parts[2]
                violations = int(parts[3])
                action = parts[4]

                # Formatting
                violation_display = f"{Fore.RED}{violations}{Style.RESET_ALL}" if violations > 0 else "0"
                
                table_data.append([interface, max_mac, curr_mac, violation_display, action])

        if table_data:
            DataPrinter.print_data_table(
                ["Interface", "Max MACs", "Curr MACs", "Violations", "Action"], 
                table_data, 
                title="Port Security Enforcement"
            )
        else:
            print(f"\n{Fore.YELLOW}ℹ️  No interfaces have Port Security enabled.{Style.RESET_ALL}")

    except Exception as e:
        DataPrinter.print_error_details(e, "Port Security Check Failed")

    prompter.pause()

def audit_user_accounts(connection):
    """
    [Menu Option 4] User Account Audit
    Lists all local users and checks their privilege level.
    """
    prompter.display_section("Local User Account Audit")
    
    try:
        # Filter config for usernames
        output = connection.send_command("show running-config | include username")
        
        table_data = []
        for line in output.splitlines():
            # Format: username admin privilege 15 secret 5 $1$Xy...
            parts = line.split()
            if len(parts) > 1:
                user = parts[1]
                
                # Check Privilege
                priv = "1 (Default)"
                if "privilege" in line:
                    try:
                        idx = parts.index("privilege")
                        priv = parts[idx+1]
                    except: pass
                
                # Check Encryption Type
                enc_type = "Unknown"
                if "secret" in line:
                    enc_type = f"{Fore.GREEN}Secret (MD5/SHA){Style.RESET_ALL}"
                elif "password 7" in line:
                    enc_type = f"{Fore.RED}Type 7 (Weak){Style.RESET_ALL}"
                elif "password" in line and "7" not in line:
                    enc_type = f"{Fore.RED}Clear Text!{Style.RESET_ALL}"

                # Highlight Admin
                if priv == "15":
                    priv = f"{Fore.YELLOW}15 (Admin){Style.RESET_ALL}"

                table_data.append([user, priv, enc_type])

        DataPrinter.print_data_table(["Username", "Privilege Level", "Encryption"], table_data, title="User Accounts")

    except Exception as e:
        DataPrinter.print_error_details(e, "User Audit Failed")

    prompter.pause()