"""
This module defines custom exception classes for handling specific errors,
such as "Connection Refused" errors during network operations.
"""
"""
Network Automation Exception Handler
Handles error classification, user tips, and failure display.
"""

import datetime
import socket
import subprocess
from typing import Dict, Any, Optional, List
from paramiko import SSHException
from netmiko.exceptions import (
    NetmikoTimeoutException,
    NetmikoAuthenticationException
)

# ==================== CONSTANTS & MAPS ====================

CONNECTION_ERROR_TIPS: Dict[str, Dict[str, Any]] = {
    "AuthenticationFailure": {
        "message": "Authentication failed",
        "tips": [
            "Verify username/password credentials and case sensitivity.",
            "Check if an **enable secret** is required.",
            "Ensure user has the appropriate **privilege level**.",
            "Confirm external **TACACS/RADIUS** server status.",
        ],
    },
    "UploadError": {
        "message": "Configuration upload failed",
        "tips": [
            "Verify the configuration file exists and is accessible.",
            "Check if the configuration syntax is valid for the device type.",
            "Ensure the device has enough memory to receive the configuration.",
            "Verify file transfer protocols (SCP/SFTP) are enabled.",
        ],
    },
    "ConfigurationError": {
        "message": "Configuration validation or application failed",
        "tips": [
            "Verify configuration syntax and command compatibility.",
            "Check for missing dependencies or prerequisites.",
            "Review configuration safety validation results.",
        ],
    },
    "ValidationError": {
        "message": "Configuration validation failed",
        "tips": [
            "Check IP address matches between device and configuration.",
            "Verify configuration template matches device role.",
            "Ensure configuration passes all security validations.",
        ],
    },
    "TimeoutError": {
        "message": "Connection attempt or command timed out.",
        "tips": [
            "Verify device is **powered on** and responsive.",
            "Check network congestion or high CPU usage on the device.",
            "Confirm **SSH/Telnet service** is running.",
            "Temporarily increase the connection timeout setting.",
        ],
    },
    "NetworkUnreachable": {
        "message": "Network is unreachable (No route or destination host down).",
        "tips": [
            "Verify the device **IP address** is correct.",
            "Check **routing tables** between management station and device.",
            "Test basic connectivity using **ping/traceroute**.",
            "Confirm **subnet mask and gateway** settings.",
        ],
    },
    "ServiceUnreachable": {
        "message": "Connection refused by device (port is closed).",
        "tips": [
            "Verify **SSH/Telnet port (22/23) is open**.",
            "Ensure the SSH/Telnet service is **enabled**.",
            "Check device ACLs or VTY line access restrictions.",
        ],
    },
    "PingError": {
        "message": "Ping test failed",
        "tips": [
            "Verify the device **IP address** is correct.",
            "Check network connectivity (cables, routing).",
            "Ensure device firewall is not blocking ICMP.",
        ],
    },
    "PortCheckError": {
        "message": "Port check failed",
        "tips": [
            "Verify the target port is open on the device.",
            "Check device firewall rules for port filtering.",
            "Confirm no intermediate firewalls are blocking the port.",
        ],
    },
    "ConnectivityError": {
        "message": "General connectivity issue",
        "tips": [
            "Review ping and port check results.",
            "Check network path and device status.",
            "Verify credentials and device configuration.",
        ],
    },
    "UnexpectedError": {
        "message": "An unexpected error occurred during operation.",
        "tips": [
            "Review the raw error message for clues.",
            "Check device logs for any related events.",
            "Contact support with full error details.",
        ],
    },
    "UnknownError": {
        "message": "An unexpected error occurred.",
        "tips": [
            "Review the raw error message for clues.",
            "Check device logs.",
        ],
    },
}

EXCEPTION_MAP: Dict[Any, str] = {
    NetmikoAuthenticationException: "AuthenticationFailure",
    NetmikoTimeoutException: "TimeoutError",
    SSHException: "SSHError",
    EOFError: "SessionTermination",
    socket.timeout: "TimeoutError",
    socket.gaierror: "NetworkUnreachable",
    ConnectionRefusedError: "ServiceUnreachable",
    ConnectionResetError: "SessionTermination",
    OSError: "NetworkUnreachable",
    ValueError: "ValidationError",
    subprocess.CalledProcessError: "PingError",
    socket.error: "PortCheckError",
}


class ConnectionErrorHandler:
    """
    Handles logic for classifying errors and displaying them to the CLI.
    """

    def __init__(self, logger, verbose: bool = False, separator_width: int = 80):
        self.logger = logger
        self.verbose = verbose
        self.separator_width = separator_width

    def classify_error(self, error: Exception) -> str:
        """Classify exceptions into standardized error types."""
        # Check exact exception type matches
        for exc_type, error_type in EXCEPTION_MAP.items():
            if isinstance(error, exc_type):
                return error_type

        # Fallback: String pattern matching
        error_str = str(error).lower()

        if any(term in error_str for term in ["authentication", "invalid username", "invalid password"]):
            return "AuthenticationFailure"
        elif any(term in error_str for term in ["timed out", "timeout"]):
            return "TimeoutError"
        elif any(term in error_str for term in ["no route", "unreachable"]):
            return "NetworkUnreachable"
        elif "connection refused" in error_str:
            return "ServiceUnreachable"

        return "UnknownError"

    def display_connection_failure(
        self, result: Dict[str, Any], device_info: Optional[Dict[str, Any]] = None
    ) -> None:
        """Display formatted connection failure information to user."""
        try:
            # Consolidate device information
            device_details = result.get("device_info", {})
            if device_info and isinstance(device_info, dict):
                device_details.update(device_info)

            # Extract display values
            hostname = result.get("hostname") or device_details.get("hostname") or "Unknown"
            device_ip = result.get("device_ip") or device_details.get("device_ip") or "Unknown"
            operation = result.get("operation", "Connection Attempt")
            raw_error = result.get("raw_error", "No detailed exception message available.")
            error_type = result.get("error_type", "UnknownError")

            # Get error details
            error_info = CONNECTION_ERROR_TIPS.get(
                error_type, CONNECTION_ERROR_TIPS["UnknownError"]
            )

            # Build formatted display
            sep = "═" * self.separator_width

            print("\n" + sep)
            print(f"🛑 CRITICAL FAILURE: {hostname} ({device_ip})")
            print(f"Operation: {operation}")
            print(sep)
            print(f"Type:        {error_type}")
            print(f"Category:    {error_info['message']}")

            # Show raw error in verbose mode
            if self.verbose or error_type == "UnknownError":
                print(f"Raw Error:   {raw_error}")

            # Display troubleshooting tips
            print(f"\n🔧 Troubleshooting Tips for {error_type}:")
            for i, tip in enumerate(error_info["tips"], 1):
                print(f"   {i}. {tip}")

            print(sep + "\n")

        except Exception as error:
            print(f"🚨 FATAL: Error displaying connection failure: {str(error)}")
            self.logger.error(f"Error display function failed: {error}")

    def handle_connection_failure(
        self,
        device_ip: str,
        error: Exception,
        operation: str = "connection",
        device_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Standardize error handling for connection failures."""
        
        # 1. Classify
        error_type = self.classify_error(error)
        error_str = str(error)

        # 2. Get Definition
        error_def = CONNECTION_ERROR_TIPS.get(
            error_type, CONNECTION_ERROR_TIPS["UnknownError"]
        )

        # 3. Build Result
        result: Dict[str, Any] = {
            "success": False,
            "device_ip": device_ip,
            "operation": operation,
            "error_type": error_type,
            "error": error_def["message"],
            "raw_error": error_str,
            "timestamp": datetime.datetime.now().isoformat(),
        }

        if device_info:
            result["device_info"] = device_info

        # 4. Log
        self.logger.error(
            f"Operation '{operation}' failed on {device_ip} | "
            f"Type: {error_type} | Error: {error_str[:200]}"
        )

        # 5. Display
        self.display_connection_failure(result, device_info)

        return result