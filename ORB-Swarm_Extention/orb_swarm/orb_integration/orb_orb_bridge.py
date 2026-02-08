#!/usr/bin/env python3
"""
ORB-ORB Swarm Integration Bridge
Connects ORB Swarm System to Core 4 + SoftMax Advisor Architecture
"""

import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum
import threading

class CognitiveDomain(Enum):
    """Domains mapped to Core 4 peers"""
    EPISTEMOLOGY = "caleon"
    ONTOLOGY = "orb_x_one"
    PRACTICE = "kaygee"
    REASON = "ucm_core_ecm"
    META = "softmax"

class SwarmVerdict(Enum):
    ACCEPT = "accept"
    REJECT = "reject"
    SUSPEND = "suspend"
    CONTRADICT = "contradict"
    SYNTHESIZE = "synthesize"

@dataclass
class Core4Assessment:
    finding_id: str
    peer_verdicts: Dict[str, SwarmVerdict]
    confidence_scores: Dict[str, float]
    softmax_consensus: float
    final_recommendation: SwarmVerdict
    reasoning: Dict[str, str]
    timestamp: float

class SoftMaxAdvisor:
    """Deterministic, stateless consensus advisor"""
    
    def compute_consensus(self, confidence_scores: Dict[str, float]) -> float:
        import math
        if not confidence_scores:
            return 0.0
        values = list(confidence_scores.values())
        exp_values = [math.exp(v) for v in values]
        sum_exp = sum(exp_values)
        if sum_exp == 0:
            return 0.0
        weights = [ev / sum_exp for ev in exp_values]
        weighted = sum(w * v for w, v in zip(weights, values))
        # Cap at 0.75 under tension
        if len([v for v in values if v < 0.5]) > len(values) / 2:
            return min(weighted, 0.75)
        return weighted
    
    def detect_outliers(self, confidence_scores: Dict[str, float]) -> List[str]:
        if len(confidence_scores) < 3:
            return []
        values = list(confidence_scores.values())
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        std_dev = variance ** 0.5
        outliers = []
        for peer, score in confidence_scores.items():
            if abs(score - mean) > 2 * std_dev:
                outliers.append(peer)
        return outliers

class CALISwarmOrbBridge:
    """Bridge between CALI Swarm and Core 4 + SoftMax"""
    
    def __init__(self, vault_path: Path, orb_path: Path, core4_path: Path):
        self.vault_path = vault_path
        self.orb_path = orb_path
        self.core4_path = core4_path
        self.softmax = SoftMaxAdvisor()
        self.peer_callbacks: Dict[str, Callable] = {}
        self.tension_ledger_path = vault_path / "tension_ledger.json"
        self.tension_ledger = self._load_tension_ledger()
        self.lock = threading.RLock()
    
    def _load_tension_ledger(self) -> List[Dict]:
        if self.tension_ledger_path.exists():
            with open(self.tension_ledger_path, 'r') as f:
                return json.load(f)
        return []
    
    def _append_tension(self, record: Dict):
        with self.lock:
            self.tension_ledger.append(record)
            with open(self.tension_ledger_path, 'w') as f:
                json.dump(self.tension_ledger, f, indent=2)
    
    def register_peer(self, peer_name: str, callback: Callable):
        self.peer_callbacks[peer_name] = callback
    
    def assess_findings(self, findings: Dict, domain: CognitiveDomain) -> Core4Assessment:
        finding_id = f"finding_{int(time.time())}"
        verdicts = {}
        scores = {}
        reasoning = {}
        
        for peer, callback in self.peer_callbacks.items():
            if callback:
                try:
                    resp = callback({"finding": findings, "domain": domain})
                    verdicts[peer] = SwarmVerdict(resp["verdict"])
                    scores[peer] = resp["confidence"]
                    reasoning[peer] = resp["reasoning"]
                except Exception as e:
                    verdicts[peer] = SwarmVerdict.SUSPEND
                    scores[peer] = 0.0
                    reasoning[peer] = str(e)
        
        softmax_conf = self.softmax.compute_consensus(scores)
        final_rec = self._determine_final(verdicts, scores, softmax_conf)
        
        return Core4Assessment(
            finding_id=finding_id,
            peer_verdicts=verdicts,
            confidence_scores=scores,
            softmax_consensus=softmax_conf,
            final_recommendation=final_rec,
            reasoning=reasoning,
            timestamp=time.time()
        )
    
    def _determine_final(self, verdicts, scores, softmax_conf) -> SwarmVerdict:
        counts = {v: 0 for v in SwarmVerdict}
        for v in verdicts.values():
            counts[v] += 1
        if counts[SwarmVerdict.ACCEPT] == len(verdicts):
            return SwarmVerdict.ACCEPT
        if counts[SwarmVerdict.REJECT] == len(verdicts):
            return SwarmVerdict.REJECT
        if softmax_conf > 0.75:
            return max(counts, key=counts.get)
        if counts[SwarmVerdict.CONTRADICT] > 0:
            return SwarmVerdict.CONTRADICT
        return SwarmVerdict.SUSPEND
