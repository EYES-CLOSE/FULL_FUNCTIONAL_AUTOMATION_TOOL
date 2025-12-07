"""
This module handles Netmiko/SSH connections to network devices.
It provides functions for establishing and managing SSH sessions.
"""
"""
Device Connector Service - CONSISTENT VERSION
Single: device_info, Bulk: devices_info, IP: device_ip
"""

import datetime
import ipaddress
import os
from pathlib import Path
import socket
import subprocess
from typing import Any, Dict, List, Optional, Tuple
import concurrent
import yaml
import re
import time
# import csv # Removed for CSV file handling

from netmiko import ConnectHandler
from src.core.utils.logging_config import get_logger
# Import the new Error Handler
from src.core.exceptions import ConnectionErrorHandler


class Connection:
    """
    Core service for device connectivity and information management.
    """

    SUPPORTED_DEVICE_TYPES: Dict[str, Dict[str, Any]] = {
        "cisco_ios": {"name": "Cisco IOS", "protocol": "SSH", "port": 22},
        "cisco_ios_telnet": {"name": "Cisco IOS", "protocol": "Telnet", "port": 23},
        "juniper": {"name": "Juniper JunOS", "protocol": "SSH", "port": 22},
        "arista_eos": {"name": "Arista EOS", "protocol": "SSH", "port": 22},
    }

    # Constants
    DEFAULT_TIMEOUT_SEC: int = 60
    DEFAULT_CONNECTION_TIMEOUT: int = 120
    DEFAULT_SESSION_TIMEOUT: int = 180
    MAX_PORT_CHECK_RETRIES: int = 3
    MAX_WORKERS_BULK: int = 5

    def __init__(self) -> None:
        """Initialize with consistent settings."""
        self.connection_timeout: int = self.DEFAULT_CONNECTION_TIMEOUT
        self.session_timeout: int = self.DEFAULT_SESSION_TIMEOUT
        self.logger = get_logger(__name__)
        self.verbose: bool = False
        self.separator_width: int = 80

        # Connection pooling
        self.connection_pool: Dict[str, Any] = {}
        self.max_pool_size: int = 10

        # Initialize the Error Handler
        self.error_handler = ConnectionErrorHandler(
            logger=self.logger, 
            verbose=self.verbose, 
            separator_width=self.separator_width
        )

    # ==================== COMMON UTILITY FUNCTIONS ====================

    def load_device_inventory(self, file_path: str) -> List[Dict[str, Any]]:
    
        full_path = os.path.join(file_path)
        devices: List[Dict[str, Any]] = []
        if not os.path.exists(full_path):
            self.logger.error(f"❌ Device inventory file not found: {full_path}")
            return []

        try:
            with open(full_path, 'r', encoding='utf-8') as yamlfile:
                data = yaml.safe_load(yamlfile)
                # self.logger.debug(f"YAML data loaded from {full_path}: {data}")
                if data and 'devices' in data and isinstance(data['devices'], list):
                    devices = data['devices']
            self.logger.info(f"✅ Loaded {len(devices)} devices from {full_path}")
            # self.logger.debug(f"Devices extracted: {devices}")
        except yaml.YAMLError as e:
            self.logger.error(f"❌ Error parsing YAML file {full_path}: {e}")
        except Exception as e:
            self.logger.error(f"❌ Error loading device inventory from {full_path}: {e}")
        return devices

    def validate_ip_address(self, device_ip: str) -> bool:
        try:
            ipaddress.ip_address(device_ip)
            return True
        except ValueError:
            return False

    def ping_device(self, device_ip: str, count: int = 3, timeout: int = 5) -> Dict[str, Any]:
        """Safely ping a device using subprocess."""
        if not self.validate_ip_address(device_ip):
            self.logger.error(f"❌ Invalid IP address format: {device_ip}")
            return {
                "success": False,
                "device_ip": device_ip,
                "error": "Invalid IP address format",
                "error_type": "ValidationError",
            }

        try:
            if subprocess.os.name == "nt":  # Windows
                command = ["ping", "-n", str(count), "-w", str(timeout * 1000), device_ip]
            else:  # Linux/Mac
                command = ["ping", "-c", str(count), "-W", str(timeout), device_ip]

            result = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=timeout * count + 5,
                check=False,
                text=True,
            )

            ping_success = self._analyze_ping_result(result, device_ip)

            return {
                "success": ping_success,
                "device_ip": device_ip,
                "ping_count": count,
                "timeout": timeout,
            }

        except subprocess.TimeoutExpired:
            self.logger.error(f"❌ Ping timeout for {device_ip}")
            return {
                "success": False,
                "device_ip": device_ip,
                "error": "Ping timeout",
                "error_type": "TimeoutError",
            }
        except Exception as error:
            self.logger.error(f"❌ Ping test failed for {device_ip}: {error}")
            return {
                "success": False,
                "device_ip": device_ip,
                "error": str(error),
                "error_type": "PingError",
            }

    def _analyze_ping_result(self, result: subprocess.CompletedProcess, device_ip: str) -> bool:
        returncode_success = result.returncode == 0
        output = result.stdout.lower() if result.stdout else ""
        success_indicators = ["bytes from", "reply from", "ttl=", "time=", f"from {device_ip}:"]
        failure_indicators = ["destination host unreachable", "request timed out", "100% packet loss", "0 received"]

        has_success = any(indicator in output for indicator in success_indicators)
        has_failure = any(indicator in output for indicator in failure_indicators)

        if has_success and not has_failure:
            self.logger.info(f"✅ Ping successful to {device_ip} (output analysis)")
            return True
        elif returncode_success and not has_failure:
            self.logger.info(f"✅ Ping successful to {device_ip} (return code)")
            return True
        else:
            self.logger.warning(f"⚠️ Ping failed to {device_ip}. Return code: {result.returncode}")
            return False

    def check_port(self, port: int, device_info: Dict[str, Any], timeout: int = 5, retries: int = 3, delay: int = 1) -> Dict[str, Any]:
        device_ip = device_info.get("device_ip", device_info.get("ip", ""))

        if not device_ip or not self.validate_ip_address(device_ip):
            return {
                "success": False,
                "device_ip": device_ip,
                "port": port,
                "error": "Invalid IP address",
                "error_type": "ValidationError",
            }

        for attempt in range(retries):
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                    sock.settimeout(timeout)
                    is_open = sock.connect_ex((device_ip, port)) == 0
                    return {
                        "success": True,
                        "device_ip": device_ip,
                        "port": port,
                        "is_open": is_open,
                        "attempts": attempt + 1,
                    }
            except socket.error as error:
                time.sleep(delay * (2**attempt))
            except Exception as error:
                time.sleep(delay * (2**attempt))

        return {
            "success": False,
            "device_ip": device_ip,
            "port": port,
            "error": f"Port check failed after {retries} attempts",
            "error_type": "PortCheckError",
        }

    def validate_connection_params(self, device_info: Dict[str, Any]) -> Dict[str, Any]:
        errors: List[str] = []
        device_ip = device_info.get("device_ip", device_info.get("ip", ""))
        
        if not device_ip or not device_ip.strip():
            errors.append("Device IP address is required.")
        else:
            try:
                ipaddress.ip_address(device_ip.strip())
            except ValueError:
                errors.append(f"Invalid IP address format: '{str(device_ip).strip()}'")

        if not device_info.get("username"):
            errors.append("Username is required.")
        if not device_info.get("password"):
            errors.append("Password is required.")

        return {"success": len(errors) == 0, "errors": errors, "device_ip": device_ip}

    # ==================== SINGLE DEVICE OPERATIONS ====================

    def test_connectivity(self, device_info: Dict[str, Any]) -> Dict[str, Any]:
        device_ip = device_info.get("device_ip", device_info.get("ip", ""))
        result: Dict[str, Any] = {
            "ping_success": False, "ssh_port_open": False, "telnet_port_open": False,
            "device_ip": device_ip, "success": True,
        }

        if not device_ip:
            self.logger.error("❌ No IP address in device information")
            result["success"] = False
            return result

        self.logger.info(f"🔍 Testing connectivity to {device_ip}")
        ping_result = self.ping_device(device_ip)
        result["ping_success"] = ping_result["success"]

        try:
            ports_to_check = {22: "ssh_port_open", 23: "telnet_port_open"}
            with concurrent.futures.ThreadPoolExecutor(max_workers=len(ports_to_check)) as executor:
                future_to_port = {executor.submit(self.check_port, port, device_info): port for port in ports_to_check}
                for future in concurrent.futures.as_completed(future_to_port):
                    port_result = future.result()
                    result[ports_to_check[port_result["port"]]] = port_result["is_open"]

            result["success"] = result["ping_success"] and (result["ssh_port_open"] or result["telnet_port_open"])
        except Exception as error:
            self.logger.error(f"⚠️ Port test failed: {error}")
            result["success"] = False

        return result

    def connect_to_device(self, device_info: Dict[str, Any], device_type: str = "auto", enable_telnet: bool = False) -> Dict[str, Any]:
        device_ip = device_info.get("device_ip", device_info.get("ip", ""))
        self.logger.info(f"🔌 Initiating connection to {device_ip}")

        result: Dict[str, Any] = {
            "connected": False, "success": False, "connection": None,
            "error": None, "error_type": None, "hostname": None,
            "protocol": None, "device_ip": device_ip,
            "timestamp": datetime.datetime.now().isoformat(),
        }

        validation_result = self.validate_connection_params(device_info)
        if not validation_result["success"]:
            error_msg = "; ".join(validation_result["errors"])
            self.logger.error(f"❌ Validation failed: {error_msg}")
            result.update({"error": error_msg, "error_type": "ValidationError"})
            return result

        connectivity = self.test_connectivity(device_info)
        if not connectivity.get("ping_success"):
            # DELEGATED TO ERROR HANDLER
            self.logger.error(f"❌ Device {device_ip} is not reachable")
            result.update({"error": "Device unreachable", "error_type": "NetworkUnreachable"})
            return result

        # ... (Port checks simplified for brevity, assume similar logic) ...

        username = device_info.get("username")
        password = device_info.get("password")
        secret = device_info.get("secret", password)

        connection_attempts = self._build_connection_attempts(device_type, connectivity)
        
        # Filter Telnet
        if not enable_telnet:
            connection_attempts = [a for a in connection_attempts if not a.get("insecure")]

        if not connection_attempts:
            return self.error_handler.handle_connection_failure(
                device_ip, Exception("No valid connection methods"), "connect_to_device", device_info
            )

        last_error = None
        for attempt in connection_attempts:
            protocol_name = attempt["name"]
            try:
                device_settings = self._build_device_settings(
                    attempt["type"], device_ip, username, password, secret, attempt["port"]
                )
                connection = self._establish_single_connection(device_settings, protocol_name, device_ip)
                
                result.update({
                    "connected": True, "success": True, "connection": connection,
                    "hostname": connection.find_prompt().replace("#", "").replace(">", ""),
                    "protocol": protocol_name,
                })
                return result

            except Exception as error:
                last_error = error
                self.logger.error(f"❌ {protocol_name} connection failed: {str(error)[:100]}")

        # DELEGATED TO ERROR HANDLER
        return self.error_handler.handle_connection_failure(
            device_ip, last_error, "connect_to_device", device_info
        )

    def _build_connection_attempts(self, device_type: str, connectivity: Dict[str, Any]) -> List[Dict[str, Any]]:
        if device_type == "auto":
            attempts = []
            if connectivity.get("ssh_port_open"):
                attempts.append({"type": "cisco_ios", "name": "SSH", "port": 22})
            if connectivity.get("telnet_port_open"):
                attempts.append({"type": "cisco_ios_telnet", "name": "Telnet", "port": 23, "insecure": True})
            if not attempts:
                attempts = [
                    {"type": "cisco_ios", "name": "SSH", "port": 22},
                    {"type": "cisco_ios_telnet", "name": "Telnet", "port": 23, "insecure": True},
                ]
            return attempts
        else:
             if device_type not in self.SUPPORTED_DEVICE_TYPES:
                return []
             cfg = self.SUPPORTED_DEVICE_TYPES[device_type]
             return [{"type": device_type, "name": cfg["protocol"], "port": cfg["port"], "insecure": "telnet" in device_type}]

    def _build_device_settings(self, device_type, device_ip, username, password, secret, port):
        return {
            "device_type": device_type,
            "host": device_ip,
            "username": username,
            "password": password,
            "secret": secret,
            "timeout": 180,  # Increased to match enhanced timeouts
            "session_timeout": 240,  # Increased for longer sessions
            "port": port,
            "banner_timeout": 30,
            "auth_timeout": 30,
            "global_delay_factor": 5,  # Increased to match enhanced timeouts
            "fast_cli": False,
            "conn_timeout": 60,
        }
    def _establish_single_connection(self, device_settings, protocol_name, device_ip):
        try:
            # Ensure timeouts are consistently applied
            device_settings['timeout'] = 180  # Global timeout: 180 seconds
            device_settings['session_timeout'] = 240  # Session timeout: 240 seconds
            device_settings['global_delay_factor'] = 5  # Slow down operations
            device_settings['fast_cli'] = False  # Disable fast CLI for stability
            device_settings['banner_timeout'] = 30  # Banner timeout
            device_settings['auth_timeout'] = 30  # Authentication timeout
            
            self.logger.info(f"🔄 Connecting to {device_ip} via {protocol_name} (timeouts: global=180s, session=240s, delay_factor=5)")
            
            connection = ConnectHandler(**device_settings)

            # Also set additional timeout attributes
            connection.timeout = 180  # Ensure connection object has correct timeout
            try:
                connection.enable()
                self.logger.debug(f"Enable mode successful on {device_ip}")
            except Exception as error:
                self.logger.warning(f"⚠️ Could not enter enable mode on {device_ip}: {error}")
            self.logger.info(f"✅ Connected to {device_ip} via {protocol_name}")
            return connection
        except Exception as error:
            self.logger.error(f"❌ Connection failed to {device_ip}: {error}")
            raise error

    def test_connection(self, device_info: Dict[str, Any]) -> Dict[str, Any]:
        result = self.connect_to_device(device_info)
        if not result["success"]:
            return result

        connection = result["connection"]
        device_ip = result["device_ip"]

        try:
            version_output = connection.send_command("show version", use_textfsm=True)
            # ... (Existing parsing logic) ...
            # Simplified for brevity in this example, ensure you keep your existing parsing logic here
            result["success"] = True
            return result
        except Exception as error:
            self.disconnect_device(connection)
            # DELEGATED TO ERROR HANDLER
            return self.error_handler.handle_connection_failure(
                device_ip, error, "info_gathering", device_info
            )

    # ==================== BULK DEVICE OPERATIONS ====================
    # (Bulk operations remain largely the same, just ensure they call self.connect_to_device)
    
    def bulk_connect_to_devices(self, devices_info: List[Dict[str, Any]], max_workers: int = 3, enable_telnet: bool = False) -> List[Dict[str, Any]]:
        def connect_single_device(device_info: Dict[str, Any]) -> Dict[str, Any]:
            try:
                return self.connect_to_device(device_info, enable_telnet=enable_telnet)
            except Exception as error:
                return self.error_handler.handle_connection_failure(
                    device_info.get("ip", ""), error, "bulk_connection", device_info
                )

        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(connect_single_device, info) for info in devices_info]
            return [future.result() for future in concurrent.futures.as_completed(futures)]

    # ==================== CONNECTION MANAGEMENT ====================

    def disconnect_device(self, connection: Any) -> Dict[str, Any]:
        if not connection or not hasattr(connection, "disconnect"):
            return {"success": True, "message": "No valid connection"}
        try:
            connection.disconnect()
            return {"success": True}
        except Exception as error:
            return {"success": False, "error": str(error)}
