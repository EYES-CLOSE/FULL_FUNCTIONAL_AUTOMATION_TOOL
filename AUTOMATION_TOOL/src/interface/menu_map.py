"""
Menu Definitions Module
Contains the static data structures for all application menus.
This separates the 'Text' from the 'Logic'.
"""

# ==============================================================================
# MAIN MENU DEFINITIONS
# ==============================================================================

MAIN_MENU = {
    "1": {
        "label": "Configuration Management",
        "desc": "View, Backup, Diff, and Rollback Device Configurations.",
        "icon": "🛠️"
    },
    "2": {
        "label": "Performance & Health Monitoring",
        "desc": "Real-time CPU, Memory, Interface metrics, and Environment status.",
        "icon": "📊"
    },
    "3": {
        "label": "Compliance & Security Auditing",
        "desc": "Audit firmware versions, open ports, and security hardening standards.",
        "icon": "🛡️"
    },
    "4": {
        "label": "Operational Diagnostics (Troubleshooting)",
        "desc": "Deep dive tools: Logs, Spanning-Tree, OSPF/EIGRP states.",
        "icon": "🩺"
    },
    "5": {
        "label": "Network Reachability & Connectivity",
        "desc": "Ping, Traceroute, and Path Verification tools.",
        "icon": "🌐"
    },
    "6": {
        "label": "Asset & Inventory Management",
        "desc": "Hardware serials, Licenses, and CDP/LLDP Neighbor mapping.",
        "icon": "📦"
    },
    "7": {
        "label": "Reporting & Analytics",
        "desc": "Generate summary PDF/CSV reports for management.",
        "icon": "📑"
    },
    "8": {
        "label": "System Maintenance",
        "desc": "File system management (Flash) and Device Reloads.",
        "icon": "🔧"
    },
    "0": {
        "label": "Disconnect & Exit",
        "desc": "Close connections and quit the application.",
        "icon": "🚪"
    }
}

# ==============================================================================
# SUB-MENU DEFINITIONS
# ==============================================================================

SUB_MENUS = {
    # --- [Menu 1] Configuration Management ---
    "config_mgmt": {
        "title": "Configuration Management",
        "options": {
            "1": {"label": "View Active Config (Running)", "icon": "🏃", "command": "show running-config"},
            "2": {"label": "View Saved Config (Startup)", "icon": "💾", "command": "show startup-config"},
            "3": {"label": "Compare Configs (Drift)", "icon": "⚖️ ", "command": "show archive config differences"},
            "4": {"label": "Backup Configuration", "icon": "📥", "action": "save_file"},
            "5": {"label": "Rollback Configuration", "icon": "🔙", "action": "critical_change"},
            "6": {"label": "Deploy Configuration (Push)", "icon": "🚀", "action": "push_config"},
            "0": {"label": "Back to Main Menu", "icon": "⬅️ ", "action": "back"}
        }
    },

    # --- [Menu 2] Performance & Health ---
    "monitoring": {
        "title": "Performance Monitoring",
        "options": {
            "1": {"label": "Live Interface Metrics", "icon": "📉", "command": "show interfaces"},
            "2": {"label": "CPU & Memory Usage", "icon": "🧠", "command": "show processes cpu | show processes memory"},
            "3": {"label": "Environmental Status", "icon": "🌡️ ", "command": "show environment all"},
            "4": {"label": "Optical Transceiver Levels", "icon": "🔦", "command": "show interfaces transceiver detail"},
            "0": {"label": "Back to Main Menu", "icon": "⬅️ ", "action": "back"}
        }
    },

    # --- [Menu 3] Compliance ---
    "compliance": {
        "title": "Security & Compliance",
        "options": {
            "1": {"label": "Run Security Audit", "icon": "🕵️ ", "desc": "Checks SSH, Passwords, Services"},
            "2": {"label": "Firmware Check", "icon": "💿", "command": "show version"},
            "3": {"label": "Port Security Status", "icon": "🔒", "command": "show port-security"},
            "4": {"label": "User Account Audit", "icon": "👤", "command": "show run | include username"},
            "0": {"label": "Back to Main Menu", "icon": "⬅️ ", "action": "back"}
        }
    },

    # --- [Menu 4] Troubleshooting ---
    "troubleshooting": {
        "title": "Operational Diagnostics",
        "options": {
            "1": {"label": "Analyze Device Logs", "icon": "📜", "command": "show logging"},
            "2": {"label": "Spanning-Tree Status", "icon": "🌲", "command": "show spanning-tree summary"},
            "3": {"label": "Routing Neighbors", "icon": "🤝", "command": "show ip ospf neighbor"},
            "4": {"label": "Interface Summary", "icon": "🚦", "command": "show ip interface brief"},
            "0": {"label": "Back to Main Menu", "icon": "⬅️ ", "action": "back"}
        }
    },

    # --- [Menu 5] Reachability ---
    "connectivity": {
        "title": "Reachability Tools",
        "options": {
            "1": {"label": "Interactive Ping Test", "icon": "🏓", "action": "interactive"},
            "2": {"label": "Trace Route", "icon": "👣", "action": "interactive"},
            "3": {"label": "Find IP (ARP Table)", "icon": "🔎", "command": "show ip arp"},
            "4": {"label": "Find MAC (Layer 2)", "icon": "🗺️ ", "command": "show mac address-table"},
            "0": {"label": "Back to Main Menu", "icon": "⬅️ ", "action": "back"}
        }
    },

    # --- [Menu 6] Inventory ---
    "inventory": {
        "title": "Asset Management",
        "options": {
            "1": {"label": "Hardware Inventory", "icon": "🖥️ ", "command": "show inventory"},
            "2": {"label": "CDP Neighbors", "icon": "🏢", "command": "show cdp neighbors detail"},
            "3": {"label": "LLDP Neighbors", "icon": "🌐", "command": "show lldp neighbors detail"},
            "4": {"label": "License Usage", "icon": "🔑", "command": "show license summary"},
            "0": {"label": "Back to Main Menu", "icon": "⬅️ ", "action": "back"}
        }
    },

    # --- [Menu 7] Reporting ---
    "reporting": {
        "title": "Reporting & Analytics",
        "options": {
            "1": {"label": "Device Health Scorecard", "icon": "📋", "action": "generate_report"},
            "2": {"label": "Export Inventory Report (CSV)", "icon": "📊", "action": "export_csv"},
            "3": {"label": "Export Interface Stats (CSV)", "icon": "📈", "action": "export_csv"},
            "4": {"label": "Generate Tech-Support Dump", "icon": "📦", "action": "save_file"},
            "0": {"label": "Back to Main Menu", "icon": "⬅️ ", "action": "back"}
        }
    },
    
    # --- [Menu 8] Maintenance ---
    "maintenance": {
        "title": "System Maintenance",
        "options": {
            "1": {"label": "Check Flash Storage", "icon": "💾", "command": "show flash:"},
            "2": {"label": "Verify Image (MD5)", "icon": "✅", "action": "input_required"},
            "3": {"label": "Reload Device", "icon": "🔄", "action": "critical_change"},
            "0": {"label": "Back to Main Menu", "icon": "⬅️ ", "action": "back"}
        }
    }
}

def get_menu_title(menu_key: str) -> str:
    """Helper to get the title of a specific submenu."""
    return SUB_MENUS.get(menu_key, {}).get("title", "Menu")