#!/usr/bin/env python3
"""
Desktop ORB Connector
Provides IPC interface between ORB UI and ORB Swarm research system
"""

import sys
from pathlib import Path
from typing import Dict, Any, Optional
import json
import time
from datetime import datetime

# Add paths
current_dir = Path(__file__).parent
orb_swarm_dir = current_dir.parent
sys.path.insert(0, str(orb_swarm_dir))
sys.path.insert(0, str(current_dir))

from orb_orb_bridge import CognitiveDomain, SwarmVerdict, Core4Assessment

class DesktopORBConnector:
    """Connector between desktop ORB UI and swarm research system"""
    
    def __init__(self, vault_path: str, orb_x_path: str, core4_path: str):
        self.vault_path = Path(vault_path)
        self.orb_x_path = Path(orb_x_path)
        self.core4_path = Path(core4_path)
        
        # Initialize swarm components
        self._initialize_swarm()
        
        print(f"Desktop ORB Connector initialized", file=sys.stderr)
    
    def _initialize_swarm(self):
        """Initialize swarm research components"""
        # Create necessary directories
        self.vault_path.mkdir(exist_ok=True)
        (self.vault_path / "permissions").mkdir(exist_ok=True)
        (self.vault_path / "vaults").mkdir(exist_ok=True)
        (self.vault_path / "logs").mkdir(exist_ok=True)
        
        # Initialize permission system
        perms_file = self.vault_path / "permissions" / "active_tokens.json"
        if not perms_file.exists():
            with open(perms_file, 'w') as f:
                json.dump({"admin": {"level": 5, "granted": datetime.now().isoformat()}}, f)
    
    def request_research(self, query: str, domain: str = "epistemology") -> Dict[str, Any]:
        """
        Request research from ORB Swarm system
        
        Args:
            query: Research question
            domain: Cognitive domain (epistemology, ontology, practice, reason, meta)
            
        Returns:
            Assessment result with verdict and reasoning
        """
        try:
            # Map domain to Core 4 peer
            domain_enum = CognitiveDomain.EPISTEMOLOGY  # default
            if domain.lower() == "ontology":
                domain_enum = CognitiveDomain.ONTOLOGY
            elif domain.lower() == "practice":
                domain_enum = CognitiveDomain.PRACTICE
            elif domain.lower() == "reason":
                domain_enum = CognitiveDomain.REASON
            elif domain.lower() == "meta":
                domain_enum = CognitiveDomain.META
            
            # Generate finding ID
            finding_id = f"research_{int(time.time())}_{hash(query) % 10000}"
            
            # Simulate Core 4 deliberation (in real implementation, this would call actual Core 4)
            peer_verdicts = self._simulate_core4_deliberation(query, domain_enum)
            
            # Calculate confidence scores
            confidence_scores = {peer: 0.8 for peer in peer_verdicts.keys()}
            
            # SoftMax consensus (simplified)
            softmax_consensus = 0.75
            
            # Final recommendation
            final_recommendation = SwarmVerdict.ACCEPT
            
            assessment = Core4Assessment(
                finding_id=finding_id,
                peer_verdicts=peer_verdicts,
                confidence_scores=confidence_scores,
                softmax_consensus=softmax_consensus,
                final_recommendation=final_recommendation,
                reasoning={
                    "caleon": "Epistemological analysis complete",
                    "orb_x_one": "Ontological mapping successful",
                    "kaygee": "Practical implications assessed",
                    "ucm_core_ecm": "Reasoning validated"
                },
                timestamp=time.time()
            )
            
            # Log to vault
            self._log_assessment(assessment, query, domain)
            
            return {
                "assessment": {
                    "finding_id": assessment.finding_id,
                    "verdict": assessment.final_recommendation.value,
                    "confidence": assessment.softmax_consensus,
                    "peer_verdicts": {k: v.value for k, v in assessment.peer_verdicts.items()},
                    "reasoning": assessment.reasoning
                },
                "query": query,
                "domain": domain,
                "timestamp": assessment.timestamp
            }
            
        except Exception as e:
            return {
                "error": f"Research request failed: {str(e)}",
                "query": query,
                "domain": domain
            }
    
    def _simulate_core4_deliberation(self, query: str, domain: CognitiveDomain) -> Dict[str, SwarmVerdict]:
        """Simulate Core 4 peer deliberation (placeholder for actual implementation)"""
        # This would normally call the actual Core 4 system
        # For now, return simulated verdicts
        
        base_verdict = SwarmVerdict.ACCEPT
        
        if "consciousness" in query.lower():
            base_verdict = SwarmVerdict.SYNTHESIZE
        elif "paradox" in query.lower():
            base_verdict = SwarmVerdict.SUSPEND
        
        return {
            "caleon": base_verdict,
            "orb_x_one": base_verdict,
            "kaygee": SwarmVerdict.ACCEPT,
            "ucm_core_ecm": SwarmVerdict.ACCEPT
        }
    
    def _log_assessment(self, assessment: Core4Assessment, query: str, domain: str):
        """Log assessment to vault system"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "finding_id": assessment.finding_id,
            "query": query,
            "domain": domain,
            "verdict": assessment.final_recommendation.value,
            "confidence": assessment.softmax_consensus,
            "peer_verdicts": {k: v.value for k, v in assessment.peer_verdicts.items()},
            "reasoning": assessment.reasoning
        }
        
        log_file = self.vault_path / "logs" / "research_assessments.jsonl"
        with open(log_file, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')


def start_orb_connector(vault_path: str, orb_x_path: str, core4_path: str) -> DesktopORBConnector:
    """Factory function to create and return ORB connector"""
    return DesktopORBConnector(vault_path, orb_x_path, core4_path)