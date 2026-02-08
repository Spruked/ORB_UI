#!/usr/bin/env python3
"""
CALI Swarm SKG Bridge
Connects absorption vaults to Super-Knowledge Graph
Enables CALI to learn from research while maintaining SKG structure
"""

import json
import hashlib
import time
from pathlib import Path
from typing import Dict, List, Optional, Set, Any
from dataclasses import dataclass
from datetime import datetime

from permission_gate import PermissionGate, get_gate
from absorption.ingestion import AbsorptionEngine, KnowledgeNode, KnowledgeType, get_absorption

@dataclass
class SKGEdge:
    source: str  # node_id
    target: str  # node_id
    relation: str
    weight: float
    evidence: List[str]  # source URLs
    created_at: float

class SKGBridge:
    """
    Bridges vault_system_1.0 storage with SKG graph structure
    Creates edges between knowledge nodes based on:
      - Shared tags
      - Logical dependencies
      - Contradictions (negative edges)
      - Synthesis relationships
    """
    
    def __init__(
        self,
        vault_system_path: Path,
        skg_output_path: Path
    ):
        self.vault_path = vault_system_path
        self.skg_path = skg_output_path
        self.edges_file = skg_output_path / "swarm_edges.json"
        self.nodes_index_file = skg_output_path / "swarm_nodes_index.json"
        
        self.skg_path.mkdir(parents=True, exist_ok=True)
        
        # Edge cache
        self.edges: Dict[str, SKGEdge] = {}
        self.node_to_edges: Dict[str, Set[str]] = {}
        
        self._load_edges()
    
    def _load_edges(self):
        """Load existing edges"""
        if self.edges_file.exists():
            with open(self.edges_file, 'r') as f:
                data = json.load(f)
                for edge_id, edge_data in data.items():
                    self.edges[edge_id] = SKGEdge(**edge_data)
                    # Build index
                    if edge_data["source"] not in self.node_to_edges:
                        self.node_to_edges[edge_data["source"]] = set()
                    if edge_data["target"] not in self.node_to_edges:
                        self.node_to_edges[edge_data["target"]] = set()
                    self.node_to_edges[edge_data["source"]].add(edge_id)
                    self.node_to_edges[edge_data["target"]].add(edge_id)
    
    def _save_edges(self):
        """Persist edges"""
        data = {eid: {
            "source": edge.source,
            "target": edge.target,
            "relation": edge.relation,
            "weight": edge.weight,
            "evidence": edge.evidence,
            "created_at": edge.created_at
        } for eid, edge in self.edges.items()}
        
        with open(self.edges_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def integrate_new_knowledge(
        self,
        token_id: str,
        node_ids: List[str]
    ) -> Dict[str, Any]:
        """
        Integrate new knowledge nodes into SKG
        Creates edges, updates indices
        """
        gate = get_gate()
        allowed, reason = gate.validate_action(token_id, "research", None)
        
        if not allowed:
            return {"success": False, "error": reason}
        
        absorption = get_absorption()
        new_edges = []
        
        for node_id in node_ids:
            node = absorption._load_node_by_id(node_id)
            if not node:
                continue
            
            # Find related nodes and create edges
            edges = self._create_edges_for_node(node, absorption)
            new_edges.extend(edges)
        
        # Save updated edges
        self._save_edges()
        
        # Update node index
        self._update_node_index(node_ids)
        
        return {
            "success": True,
            "nodes_integrated": len(node_ids),
            "edges_created": len(new_edges),
            "edge_ids": [e for e in new_edges]
        }
    
    def _create_edges_for_node(
        self,
        node: KnowledgeNode,
        absorption: AbsorptionEngine
    ) -> List[str]:
        """Create edges for a knowledge node"""
        created_edges = []
        
        # 1. Tag-based edges (similarity)
        for tag in node.tags:
            if tag in absorption.tag_index:
                for other_id in absorption.tag_index[tag]:
                    if other_id == node.node_id:
                        continue
                    
                    edge_id = self._create_edge(
                        source=node.node_id,
                        target=other_id,
                        relation="shares_tag",
                        weight=0.3,  # Base weight for tag similarity
                        evidence=node.source_urls
                    )
                    created_edges.append(edge_id)
        
        # 2. Dependency edges
        for dep_id in node.dependencies:
            edge_id = self._create_edge(
                source=node.node_id,
                target=dep_id,
                relation="depends_on",
                weight=0.9,  # Strong dependency
                evidence=node.source_urls
            )
            created_edges.append(edge_id)
        
        # 3. Contradiction edges (negative)
        for contra_id in node.contradictions:
            edge_id = self._create_edge(
                source=node.node_id,
                target=contra_id,
                relation="contradicts",
                weight=-0.8,  # Negative weight
                evidence=node.source_urls
            )
            created_edges.append(edge_id)
        
        # 4. Knowledge type hierarchy edges
        if node.knowledge_type == KnowledgeType.SYNTHESIS:
            # Connect synthesis to its premises
            for dep_id in node.dependencies:
                edge_id = self._create_edge(
                    source=node.node_id,
                    target=dep_id,
                    relation="synthesized_from",
                    weight=0.7,
                    evidence=[]
                )
                created_edges.append(edge_id)
        
        return created_edges
    
    def _create_edge(
        self,
        source: str,
        target: str,
        relation: str,
        weight: float,
        evidence: List[str]
    ) -> str:
        """Create and store edge"""
        edge_id = hashlib.sha256(
            f"{source}{target}{relation}{time.time()}".encode()
        ).hexdigest()[:16]
        
        edge = SKGEdge(
            source=source,
            target=target,
            relation=relation,
            weight=weight,
            evidence=evidence,
            created_at=time.time()
        )
        
        self.edges[edge_id] = edge
        
        # Update index
        if source not in self.node_to_edges:
            self.node_to_edges[source] = set()
        if target not in self.node_to_edges:
            self.node_to_edges[target] = set()
        
        self.node_to_edges[source].add(edge_id)
        self.node_to_edges[target].add(edge_id)
        
        return edge_id
    
    def _update_node_index(self, node_ids: List[str]):
        """Update SKG node index"""
        index_data = {}
        if self.nodes_index_file.exists():
            with open(self.nodes_index_file, 'r') as f:
                index_data = json.load(f)
        
        for node_id in node_ids:
            index_data[node_id] = {
                "added_at": time.time(),
                "edge_count": len(self.node_to_edges.get(node_id, set()))
            }
        
        with open(self.nodes_index_file, 'w') as f:
            json.dump(index_data, f, indent=2)
    
    def query_graph(
        self,
        start_node: str,
        depth: int = 2,
        min_weight: float = 0.0
    ) -> Dict[str, Any]:
        """
        Query subgraph starting from node
        """
        visited = set()
        queue = [(start_node, 0)]
        subgraph_nodes = set()
        subgraph_edges = []
        
        while queue:
            current, current_depth = queue.pop(0)
            
            if current in visited or current_depth > depth:
                continue
            
            visited.add(current)
            subgraph_nodes.add(current)
            
            if current in self.node_to_edges:
                for edge_id in self.node_to_edges[current]:
                    edge = self.edges[edge_id]
                    
                    if abs(edge.weight) < min_weight:
                        continue
                    
                    subgraph_edges.append({
                        "id": edge_id,
                        "source": edge.source,
                        "target": edge.target,
                        "relation": edge.relation,
                        "weight": edge.weight
                    })
                    
                    # Add neighbor to queue
                    neighbor = edge.target if edge.source == current else edge.source
                    if neighbor not in visited:
                        queue.append((neighbor, current_depth + 1))
        
        return {
            "start_node": start_node,
            "depth": depth,
            "nodes": list(subgraph_nodes),
            "edges": subgraph_edges,
            "node_count": len(subgraph_nodes),
            "edge_count": len(subgraph_edges)
        }
    
    def find_contradiction_clusters(self) -> List[Dict]:
        """
        Find clusters of contradicting knowledge
        Returns list of contradiction sets
        """
        clusters = []
        processed = set()
        
        for edge_id, edge in self.edges.items():
            if edge.relation == "contradicts" and edge_id not in processed:
                # Find all connected contradictions
                cluster = self._traverse_contradictions(edge.source, processed)
                if len(cluster) > 1:
                    clusters.append({
                        "nodes": cluster,
                        "contradiction_count": len(cluster),
                        "requires_resolution": True
                    })
        
        return clusters
    
    def _traverse_contradictions(self, start: str, processed: Set[str]) -> List[str]:
        """Find all nodes in contradiction cluster"""
        cluster = []
        queue = [start]
        
        while queue:
            current = queue.pop(0)
            if current in processed:
                continue
            
            processed.add(current)
            cluster.append(current)
            
            if current in self.node_to_edges:
                for edge_id in self.node_to_edges[current]:
                    if edge_id in self.edges:
                        edge = self.edges[edge_id]
                        if edge.relation == "contradicts":
                            neighbor = edge.target if edge.source == current else edge.source
                            if neighbor not in processed:
                                queue.append(neighbor)
        
        return cluster
    
    def export_to_skg_format(self, output_file: Path):
        """
        Export to standard SKG format for CALI consumption
        """
        skg_data = {
            "metadata": {
                "exported_at": time.time(),
                "node_count": len(self.node_to_edges),
                "edge_count": len(self.edges)
            },
            "nodes": {},
            "edges": {}
        }
        
        # Load all nodes
        absorption = get_absorption()
        for node_id in self.node_to_edges.keys():
            node = absorption._load_node_by_id(node_id)
            if node:
                skg_data["nodes"][node_id] = node.to_dict()
        
        # Add edges
        for edge_id, edge in self.edges.items():
            skg_data["edges"][edge_id] = {
                "source": edge.source,
                "target": edge.target,
                "relation": edge.relation,
                "weight": edge.weight,
                "evidence": edge.evidence
            }
        
        with open(output_file, 'w') as f:
            json.dump(skg_data, f, indent=2)
        
        return output_file

# Singleton
bridge_instance = None

def initialize_bridge(vault_system_path: Path, skg_output_path: Path):
    global bridge_instance
    bridge_instance = SKGBridge(vault_system_path, skg_output_path)
    return bridge_instance

def get_bridge() -> SKGBridge:
    if bridge_instance is None:
        raise RuntimeError("SKGBridge not initialized")
    return bridge_instance
