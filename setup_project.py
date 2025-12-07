import os

def create_project_structure():
    """
    Creates the directory structure and files for the Network Automation Tool.
    """
    project_root = "AUTOMATION_TOOL"

    if os.path.exists(project_root):
        print(f"Error: Directory '{project_root}' already exists. Aborting to prevent overwrites.")
        return

    print(f"Creating project directory: {project_root}")
    os.makedirs(project_root)

    # Define the directory structure and file contents
    structure = {
        "main.py": """\"\"\"
This is the entry point for the CLI-based Network Automation Tool.
Run this file to start the tool and access its functionalities.
\"\"\"
""",
        ".env": "NET_USERNAME=\nNET_PASSWORD=\n",
        "requirements.txt": "netmiko\ncolorama\ntabulate\npython-dotenv\n",
        "config": {
            "devices.csv": "# Your list of IP addresses for Bulk mode\n"
        },
        "output": {
            "configs": {},
            "logs": {},
            "reports": {}
        },
        "src": {
            "__init__.py": """\"\"\"
This __init__.py file marks the 'src' directory as a Python package.
It can be used for package-wide initialization.
\"\"\"
""",
            "core": {
                "__init__.py": """\"\"\"
This __init__.py file marks the 'core' directory as a Python package.
It contains low-level functionalities, often referred to as the "plumbing" of the tool.
\"\"\"
""",
                "connection.py": """\"\"\"
This module handles Netmiko/SSH connections to network devices.
It provides functions for establishing and managing SSH sessions.
\"\"\"
""",
                "exceptions.py": """\"\"\"
This module defines custom exception classes for handling specific errors,
such as "Connection Refused" errors during network operations.
\"\"\"
"""
            },
            "interface": {
                "__init__.py": """\"\"\"
This __init__.py file marks the 'interface' directory as a Python package.
It contains modules responsible for CLI interaction and user interface elements.
\"\"\"
""",
                "menu_map.py": """\"\"\"
This module defines the dictionary containing the 8 menu items for the CLI.
It maps menu options to their corresponding functionalities.
\"\"\"
""",
                "printer.py": """\"\"\"
This module provides functions for printing formatted output to the console,
including pretty tables and colored text, enhancing the CLI's user experience.
\"\"\"
""",
                "prompter.py": """\"\"\"
This module contains functions for interacting with the user,
such as prompting for input like "Enter IP:" or "Select Option:".
\"\"\"
"""
            },
            "modules": {
                "__init__.py": """\"\"\"
This __init__.py file marks the 'modules' directory as a Python package.
It contains the logic blocks for the 8 main menu options of the network automation tool.
\"\"\"
""",
                "config_mgmt": {
                    "__init__.py": """\"\"\"
This __init__.py file marks the 'config_mgmt' directory as a Python package.
It contains modules related to configuration management functionalities.
\"\"\"
""",
                    "viewer.py": """\"\"\"
This module implements the logic for viewing device configurations (e.g., "Show Run").
\"\"\"
""",
                    "backup.py": """\"\"\"
This module implements the logic for backing up device configurations.
\"\"\"
""",
                    "change.py": """\"\"\"
This module implements the logic for pushing configuration changes to devices.
\"\"\"
"""
                },
                "monitoring": {
                    "__init__.py": """\"\"\"
This __init__.py file marks the 'monitoring' directory as a Python package.
It contains modules for performance and health monitoring of network devices.
\"\"\"
""",
                    "interface.py": """\"\"\"
This module implements the logic for displaying live interface metrics.
\"\"\"
""",
                    "resources.py": """\"\"\"
This module implements the logic for monitoring CPU and memory utilization on devices.
\"\"\"
"""
                },
                "compliance": {
                    "__init__.py": """\"\"\"
This __init__.py file marks the 'compliance' directory as a Python package.
It contains modules for compliance and security auditing of network devices.
\"\"\"
""",
                    "security.py": """\"\"\"
This module implements the logic for performing security audits on network devices.
\"\"\"
""",
                    "standards.py": """\"\"\"
This module implements the logic for checking firmware versions and other standards.
\"\"\"
"""
                },
                "troubleshooting": {
                    "__init__.py": """\"\"\"
This __init__.py file marks the 'troubleshooting' directory as a Python package.
It contains modules for operational diagnostics and troubleshooting network issues.
\"\"\"
""",
                    "logs.py": """\"\"\"
This module implements the logic for displaying device logging information.
\"\"\"
""",
                    "protocols.py": """\"\"\"
This module implements the logic for troubleshooting routing protocols like OSPF and Spanning-Tree.
\"\"\"
"""
                },
                "connectivity": {
                    "__init__.py": """\"\"\"
This __init__.py file marks the 'connectivity' directory as a Python package.
It contains modules for checking network reachability.
\"\"\"
""",
                    "ping_trace.py": """\"\"\"
This module implements the logic for performing Ping and Traceroute operations.
\"\"\"
"""
                },
                "inventory": {
                    "__init__.py": """\"\"\"
This __init__.py file marks the 'inventory' directory as a Python package.
It contains modules for asset and inventory management.
\"\"\"
""",
                    "hardware.py": """\"\"\"
This module implements the logic for gathering hardware inventory and neighbor information.
\"\"\"
"""
                },
                "reporting": {
                    "__init__.py": """\"\"\"
This __init__.py file marks the 'reporting' directory as a Python package.
It contains modules for generating reports and analytics.
\"\"\"
""",
                    "report_gen.py": """\"\"\"
This module compiles collected data into text summaries and reports.
\"\"\"
"""
                },
                "maintenance": {
                    "__init__.py": """\"\"\"
This __init__.py file marks the 'maintenance' directory as a Python package.
It contains modules for system maintenance tasks on network devices.
\"\"\"
""",
                    "file_sys.py": """\"\"\"
This module implements the logic for file system operations like flash management and device reloading.
\"\"\"
"""
                }
            }
        }
    }

    def create_from_structure(base_path, current_structure):
        for name, content in current_structure.items():
            path = os.path.join(base_path, name)
            if isinstance(content, dict):
                os.makedirs(path, exist_ok=True)
                print(f"Created directory: {path}")
                create_from_structure(path, content)
            else:
                with open(path, "w") as f:
                    f.write(content)
                print(f"Created file: {path}")

    create_from_structure(project_root, structure)
    print("\nProject structure created successfully!")

if __name__ == "__main__":
    create_project_structure()
