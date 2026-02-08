#!/usr/bin/env python3
"""
ORB Swarm System Initializer
Sets up vault_system_1.0 integration
"""

import sys
from pathlib import Path
import json

def initialize_orb_swarm(vault_system_path: str):
    """Initialize ORB Swarm in vault_system_1.0"""
    
    vault_path = Path(vault_system_path)
    
    print("ORB Swarm System Initializer")
    print("=" * 50)
    
    # Create vault structure
    dirs = [
        "permissions",
        "browser_sessions", 
        "vaults/a_priori",
        "vaults/a_posteriori",
        "vaults/synthesis",
        "vaults/meta",
        "skg_output",
        "logs"
    ]
    
    print("\n[Creating Vault Structure]")
    for d in dirs:
        (vault_path / d).mkdir(parents=True, exist_ok=True)
        print(f"  ✓ {d}/")
    
    # Initialize permission system
    print("\n[Initializing Permission System]")
    perms_file = vault_path / "permissions" / "active_tokens.json"
    if not perms_file.exists():
        with open(perms_file, 'w') as f:
            json.dump({}, f)
        print("  ✓ Created active_tokens.json")
    
    audit_file = vault_path / "permissions" / "permission_audit.log"
    if not audit_file.exists():
        audit_file.touch()
        print("  ✓ Created permission_audit.log")
    
    # Initialize tension ledger
    print("\n[Initializing Tension Ledger]")
    tension_file = vault_path / "tension_ledger.json"
    if not tension_file.exists():
        with open(tension_file, 'w') as f:
            json.dump([], f)
        print("  ✓ Created tension_ledger.json")
    
    # Create default config
    print("\n[Creating Configuration]")
    config = {
        "vault_system_path": str(vault_path.absolute()),
        "initialized_at": str(Path().stat().st_mtime),
        "version": "1.0.0",
        "core4_peers": [
            "caleon",
            "cali_x_one", 
            "kaygee",
            "ucm_core_ecm"
        ]
    }
    
    config_file = vault_path / "cali_swarm_config.json"
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=2)
    print(f"  ✓ Created cali_swarm_config.json")
    
    print("\n" + "=" * 50)
    print("Initialization Complete!")
    print(f"Vault System: {vault_path.absolute()}")
    print("\nNext steps:")
    print("1. Run: python example_cali_swarm_orb.py")
    print("2. Integrate with your Core 4 peers")
    print("3. Connect to ORB_X UI")
    print("=" * 50)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python initialize.py <vault_system_path>")
        print("Example: python initialize.py ./vault_system_1.0")
        sys.exit(1)
    
    initialize_cali_swarm(sys.argv[1])
