#!/usr/bin/env python3
"""
ORB Swarm + ORB Integration Example
Demonstrates complete workflow from ORB_X UI through Core 4 to Swarm
"""

import sys
from pathlib import Path
from datetime import datetime

# Add swarm to path
sys.path.insert(0, str(Path(__file__).parent / "orb_swarm"))
sys.path.insert(0, str(Path(__file__).parent / "orb_swarm" / "orb_integration"))

from orb_integration.desktop_orb_connector import start_orb_connector
from orb_integration.orb_orb_bridge import CognitiveDomain, SwarmVerdict

def main():
    print("=" * 60)
    print("ORB Swarm + Core 4 + ORB Integration Demo")
    print("=" * 60)
    
    # Setup paths (adjust to your system)
    vault_system_path = Path.home() / '.orb-vaults'
    orb_x_path = Path(__file__).resolve().parent.parent.parent.parent / "SF-ORB"
    core4_path = Path(__file__).resolve().parent.parent.parent.parent / "Epistemic_Gravity_Field"
    
    # Ensure directories exist
    vault_system_path.mkdir(exist_ok=True)
    
    print(f"\n[Setup]")
    print(f"  Vault System: {vault_system_path.absolute()}")
    print(f"  ORB_X Path: {orb_x_path.absolute()}")
    print(f"  Core 4 Path: {core4_path.absolute()}")
    
    # Start connector service
    print(f"\n[Starting Service]")
    connector = start_orb_connector(vault_system_path, orb_x_path, core4_path)
    
    # Example 1: Simple research query
    print(f"\n[Example 1: Epistemological Research]")
    print("Query: 'What is the nature of justified true belief?'")
    
    result = connector.request_research(
        query="nature of justified true belief",
        domain="epistemology"
    )
    
    print(f"Result:")
    print(f"  Finding ID: {result['assessment']['finding_id']}")
    print(f"  Verdict: {result['assessment']['verdict']}")
    print(f"  SoftMax Confidence: {result['assessment']['confidence']:.2f}")
    print(f"  Peer Votes:")
    for peer, vote in result['assessment']['peer_votes'].items():
        print(f"    {peer}: {vote}")
    print(f"  Integrated into KB: {result['integrated']}")
    
    # Example 2: Technical research
    print(f"\n[Example 2: Technical Implementation Research]")
    print("Query: 'How to implement ChaCha20 encryption in Python?'")
    
    result2 = connector.request_research(
        query="ChaCha20 encryption Python implementation",
        domain="practice"
    )
    
    print(f"Result:")
    print(f"  Verdict: {result2['assessment']['verdict']}")
    print(f"  Confidence: {result2['assessment']['confidence']:.2f}")
    
    # Example 3: Check status
    print(f"\n[Example 3: System Status]")
    status = connector.get_state()
    print(f"  Service Status: {status.get('status', 'unknown')}")
    print(f"  Active Tensions: {len(status.get('tensions', []))}")
    
    # Example 4: Query knowledge base
    print(f"\n[Example 4: Knowledge Base Query]")
    connector.send_command("query", {"query": "justified true belief"})
    print("  (Query queued for processing)")
    
    # Show tension ledger
    print(f"\n[Tension Ledger]")
    print(f"  Total entries: {len(connector.bridge.tension_ledger)}")
    
    # Cleanup
    print(f"\n[Shutting down]")
    connector.stop_service()
    
    print("\n" + "=" * 60)
    print("Demo completed successfully")
    print("=" * 60)
    
    print(f"""
Next Steps:
1. Integrate with actual Core 4 peer systems:
   - Caleon_Genesis_1.12/ (Epistemology)
   - Cali_X_One/ (Ontology)
   - KayGee_1.0/ (Practice)
   - UCM_Core_ECM/ (Reason)

2. Connect to ORB_X UI via:
   - File-based IPC (current)
   - WebSocket
   - Local socket

3. Customize peer callbacks for real validation logic

4. Deploy as background service
""")

if __name__ == "__main__":
    main()
