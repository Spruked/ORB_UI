#!/usr/bin/env python3
"""
CALI Swarm Controller
Central orchestrator for CALI's autonomous research capabilities
Integrates: Permission Gate → Browser → Absorption → SKG Bridge
"""

import json
import time
import threading
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

# Import components
from permission_gate import (
    PermissionGate, PermissionLevel, ResearchDomain,
    initialize_gate, get_gate
)
from browser.cali_browser import (
    CALIBrowser, initialize_browser, get_browser
)
from absorption.ingestion import (
    AbsorptionEngine, initialize_absorption, get_absorption,
    KnowledgeType, CertaintyLevel
)
from skg.skg_bridge import (
    SKGBridge, initialize_bridge, get_bridge
)

class SwarmStatus(Enum):
    IDLE = "idle"
    RESEARCHING = "researching"
    ABSORBING = "absorbing"
    SYNTHESIZING = "synthesizing"
    ERROR = "error"

@dataclass
class SwarmTask:
    task_id: str
    query: str
    domain: ResearchDomain
    token_id: str
    status: str
    created_at: float
    completed_at: Optional[float]
    results: Dict[str, Any]
    error: Optional[str]

class CALISwarm:
    """
    CALI's research swarm controller
    Manages permission-controlled autonomous research
    """
    
    def __init__(
        self,
        vault_system_path: Path,
        temp_path: Path,
        skg_output_path: Path
    ):
        self.vault_path = vault_system_path
        self.temp_path = temp_path
        self.skg_path = skg_output_path
        
        # Initialize all components
        self.gate = initialize_gate(vault_system_path)
        self.browser = initialize_browser(vault_system_path, temp_path)
        self.absorption = initialize_absorption(vault_system_path)
        self.bridge = initialize_bridge(vault_system_path, skg_output_path)
        
        # Task management
        self.active_tasks: Dict[str, SwarmTask] = {}
        self.task_history: List[str] = []
        self.max_concurrent = 3
        self.currently_researching = 0
        
        # Status
        self.status = SwarmStatus.IDLE
        self.lock = threading.RLock()
        
        # Callbacks
        self.on_findings: Optional[Callable] = None
        self.on_contradiction: Optional[Callable] = None
        self.on_synthesis: Optional[Callable] = None
        
        # Logging
        self.swarm_log = vault_system_path / "logs" / "swarm_activity.log"
        self.swarm_log.parent.mkdir(parents=True, exist_ok=True)
    
    def _log(self, message: str):
        """Log swarm activity"""
        timestamp = datetime.now().isoformat()
        entry = f"[{timestamp}] {message}\n"
        with open(self.swarm_log, 'a') as f:
            f.write(entry)
        print(f"[CALI Swarm] {message}")
    
    def request_research_permission(
        self,
        requester: str,
        level: PermissionLevel,
        domains: List[ResearchDomain],
        duration_hours: int = 24,
        max_queries: int = 50
    ) -> Dict[str, Any]:
        """
        Request permission to use swarm research
        Returns token if granted
        """
        # For high levels, require admin approval (simulated)
        admin_token = None
        if level.value >= PermissionLevel.AUTONOMOUS_RESEARCH.value:
            # In production, this would require human approval
            self._log(f"ADMIN APPROVAL REQUIRED for {requester} - Level {level.name}")
            # For now, auto-approve with restrictions
            level = PermissionLevel.SUPERVISED_RESEARCH
        
        granted, token_id = self.gate.request_permission(
            requester=requester,
            level=level,
            domains=domains,
            duration_hours=duration_hours,
            max_queries=max_queries,
            restrictions=["no_personal_data", "no_illegal_content"]
        )
        
        if granted:
            self._log(f"Permission granted to {requester}: {token_id}")
            return {
                "granted": True,
                "token_id": token_id,
                "level": level.name,
                "domains": [d.value for d in domains],
                "expires_in": f"{duration_hours}h",
                "max_queries": max_queries
            }
        else:
            return {"granted": False, "error": "Permission denied"}
    
    def execute_research_task(
        self,
        token_id: str,
        query: str,
        domain: ResearchDomain = ResearchDomain.GENERAL,
        max_pages: int = 5,
        async_mode: bool = False
    ) -> Dict[str, Any]:
        """
        Execute full research pipeline
        1. Browse → 2. Absorb → 3. Integrate to SKG
        """
        task_id = f"task_{int(time.time())}_{hash(query) % 10000}"
        
        task = SwarmTask(
            task_id=task_id,
            query=query,
            domain=domain,
            token_id=token_id,
            status="starting",
            created_at=time.time(),
            completed_at=None,
            results={},
            error=None
        )
        
        with self.lock:
            self.active_tasks[task_id] = task
            self.currently_researching += 1
        
        self._log(f"Starting research task {task_id}: {query}")
        
        try:
            # Phase 1: Browse
            self.status = SwarmStatus.RESEARCHING
            task.status = "browsing"
            
            success, msg, session_id = self.browser.start_research(
                token_id=token_id,
                query=query,
                domain=domain,
                max_pages=max_pages
            )
            
            if not success:
                raise PermissionError(msg)
            
            # Execute search
            pages = self.browser.execute_search(
                session_id=session_id,
                search_terms=[query],
                sources=[]
            )
            
            self._log(f"Retrieved {len(pages)} pages for task {task_id}")
            
            # Get findings report
            report = self.browser.get_findings_report(session_id)
            
            # Phase 2: Absorb
            self.status = SwarmStatus.ABSORBING
            task.status = "absorbing"
            
            success, node_ids, msg = self.absorption.absorb_findings(
                token_id=token_id,
                session_report=report
            )
            
            if not success:
                raise RuntimeError(f"Absorption failed: {msg}")
            
            self._log(f"Absorbed {len(node_ids)} knowledge nodes for task {task_id}")
            
            # Phase 3: Integrate to SKG
            self.status = SwarmStatus.SYNTHESIZING
            task.status = "integrating"
            
            integration = self.bridge.integrate_new_knowledge(token_id, node_ids)
            
            self._log(f"Created {integration.get('edges_created', 0)} SKG edges for task {task_id}")
            
            # Check for contradictions
            contradictions = self.bridge.find_contradiction_clusters()
            if contradictions and self.on_contradiction:
                self.on_contradiction(contradictions)
            
            # Complete
            task.status = "completed"
            task.completed_at = time.time()
            task.results = {
                "session_id": session_id,
                "pages_accessed": len(pages),
                "knowledge_nodes": node_ids,
                "integration": integration,
                "contradictions_found": len(contradictions),
                "vault_stats": self.absorption.get_vault_statistics()
            }
            
            self._log(f"Task {task_id} completed successfully")
            
            # Callback
            if self.on_findings:
                self.on_findings(task.results)
            
            return {
                "success": True,
                "task_id": task_id,
                "results": task.results
            }
            
        except Exception as e:
            task.status = "failed"
            task.error = str(e)
            self.status = SwarmStatus.ERROR
            self._log(f"Task {task_id} failed: {e}")
            return {
                "success": False,
                "task_id": task_id,
                "error": str(e)
            }
            
        finally:
            with self.lock:
                self.currently_researching -= 1
                if self.currently_researching == 0:
                    self.status = SwarmStatus.IDLE
    
    def query_knowledge_base(
        self,
        query: str,
        k_types: List[str] = None,
        min_certainty: float = 0.0,
        tags: List[str] = None,
        include_graph: bool = False
    ) -> Dict[str, Any]:
        """
        Query CALI's accumulated knowledge
        """
        # Convert string types to enums
        type_map = {
            "a_priori": KnowledgeType.A_PRIORI,
            "a_posteriori": KnowledgeType.A_POSTERIORI,
            "synthesis": KnowledgeType.SYNTHESIS,
            "meta": KnowledgeType.META
        }
        
        k_type_enums = None
        if k_types:
            k_type_enums = [type_map.get(t, KnowledgeType.A_POSTERIORI) for t in k_types]
        
        # Query absorption engine
        nodes = self.absorption.query_knowledge(
            query=query,
            k_types=k_type_enums,
            min_certainty=min_certainty,
            tags=tags,
            limit=20
        )
        
        results = {
            "query": query,
            "results_count": len(nodes),
            "knowledge_nodes": [n.to_dict() for n in nodes]
        }
        
        # Include graph context if requested
        if include_graph and nodes:
            node_id = nodes[0].node_id
            subgraph = self.bridge.query_graph(node_id, depth=2)
            results["graph_context"] = subgraph
        
        return results
    
    def get_contradiction_report(self) -> Dict[str, Any]:
        """
        Get report of all knowledge contradictions
        """
        clusters = self.bridge.find_contradiction_clusters()
        
        return {
            "contradiction_clusters": len(clusters),
            "clusters": clusters,
            "requires_attention": len(clusters) > 0,
            "recommendation": "Review contradiction clusters for resolution" if clusters else "No contradictions detected"
        }
    
    def export_skg(self, filename: str = "cali_swarm_skg.json") -> Path:
        """
        Export full SKG to file
        """
        output_file = self.skg_path / filename
        self.bridge.export_to_skg_format(output_file)
        self._log(f"Exported SKG to {output_file}")
        return output_file
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get current swarm status
        """
        return {
            "status": self.status.value,
            "active_tasks": len(self.active_tasks),
            "currently_researching": self.currently_researching,
            "vault_statistics": self.absorption.get_vault_statistics(),
            "contradictions": len(self.bridge.find_contradiction_clusters())
        }
    
    def shutdown(self):
        """
        Graceful shutdown
        """
        self._log("Shutting down CALI Swarm")
        # Export final SKG
        self.export_skg("cali_swarm_final.json")
        self.status = SwarmStatus.IDLE

# Desktop Orb Bridge
class OrbBridge:
    """
    Bridge between CALI Swarm and Desktop Orb
    Allows Orb UI to trigger research and display findings
    """
    
    def __init__(self, swarm: CALISwarm):
        self.swarm = swarm
        self.orb_callbacks: Dict[str, Callable] = {}
    
    def register_orb_callback(self, event: str, callback: Callable):
        """Register callback for Orb events"""
        self.orb_callbacks[event] = callback
    
    def handle_orb_request(self, request: Dict) -> Dict:
        """
        Handle request from Desktop Orb
        """
        action = request.get("action")
        
        if action == "research":
            token = request.get("token_id")
            query = request.get("query")
            domain = ResearchDomain(request.get("domain", "general"))
            
            return self.swarm.execute_research_task(token, query, domain)
            
        elif action == "query":
            return self.swarm.query_knowledge_base(
                query=request.get("query"),
                k_types=request.get("k_types"),
                min_certainty=request.get("min_certainty", 0.0)
            )
            
        elif action == "status":
            return self.swarm.get_status()
            
        elif action == "contradictions":
            return self.swarm.get_contradiction_report()
            
        elif action == "export":
            filepath = self.swarm.export_skg()
            return {"exported": True, "path": str(filepath)}
            
        else:
            return {"error": f"Unknown action: {action}"}

# Convenience initialization
def initialize_swarm(
    vault_system_path: Path,
    temp_path: Path = None,
    skg_output_path: Path = None
) -> CALISwarm:
    """
    Initialize complete CALI Swarm system
    """
    if temp_path is None:
        temp_path = vault_system_path / "temp"
    if skg_output_path is None:
        skg_output_path = vault_system_path / "skg_output"
    
    return CALISwarm(vault_system_path, temp_path, skg_output_path)
