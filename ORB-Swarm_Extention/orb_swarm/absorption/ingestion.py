#!/usr/bin/env python3
"""
CALI Absorption Engine (Ingestion System)
Processes research findings into vault_system_1.0 storage
Organizes knowledge into:
  - A Priori Vault (deductive, axiomatic)
  - A Posteriori Vault (inductive, empirical)
  - Synthesis Vault (abductive, conclusions)
"""

import json
import hashlib
import time
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import threading

from permission_gate import PermissionGate, PermissionLevel, ResearchDomain, get_gate

class KnowledgeType(Enum):
    A_PRIORI = "a_priori"       # Deductive, axiomatic, universal
    A_POSTERIORI = "a_posteriori"  # Inductive, empirical, contextual
    SYNTHESIS = "synthesis"     # Abductive, inferred, conjectural
    META = "meta"               # Self-referential, system knowledge

class CertaintyLevel(Enum):
    AXIOMATIC = 1.0      # Self-evident, definitional
    DEDUCTIVE = 0.9      # Logically necessary
    EMPIRICAL = 0.7      # Observationally supported
    INDUCTIVE = 0.6      # Pattern-based, probable
    ABDUCTIVE = 0.5      # Best explanation, plausible
    SPECULATIVE = 0.3    # Hypothetical, tentative
    UNCERTAIN = 0.1      # Unknown, flagged

@dataclass
class KnowledgeNode:
    node_id: str
    content: str
    knowledge_type: KnowledgeType
    certainty: CertaintyLevel
    source_session: str
    source_urls: List[str]
    created_at: float
    dependencies: List[str]  # Other node_ids
    contradictions: List[str]
    tags: List[str]
    context: Dict[str, Any]
    
    def to_dict(self) -> Dict:
        return {
            "node_id": self.node_id,
            "content": self.content,
            "knowledge_type": self.knowledge_type.value,
            "certainty": self.certainty.value,
            "source_session": self.source_session,
            "source_urls": self.source_urls,
            "created_at": self.created_at,
            "dependencies": self.dependencies,
            "contradictions": self.contradictions,
            "tags": self.tags,
            "context": self.context
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "KnowledgeNode":
        data["knowledge_type"] = KnowledgeType(data["knowledge_type"])
        data["certainty"] = CertaintyLevel(data["certainty"])
        return cls(**data)

@dataclass
class LogicalConclusion:
    conclusion_id: str
    premise_ids: List[str]
    conclusion_type: str  # deduction, induction, abduction
    statement: str
    confidence: float
    derived_at: float
    verification_status: str  # pending, verified, falsified

class AbsorptionEngine:
    """
    CALI's knowledge absorption system
    Transforms raw research into structured, epistemologically-organized vaults
    """
    
    def __init__(self, vault_system_path: Path):
        self.vault_path = vault_system_path
        
        # Vault directories following vault_system_1.0 structure
        self.vaults = {
            KnowledgeType.A_PRIORI: vault_system_path / "vaults" / "a_priori",
            KnowledgeType.A_POSTERIORI: vault_system_path / "vaults" / "a_posteriori",
            KnowledgeType.SYNTHESIS: vault_system_path / "vaults" / "synthesis",
            KnowledgeType.META: vault_system_path / "vaults" / "meta"
        }
        
        for vault_dir in self.vaults.values():
            vault_dir.mkdir(parents=True, exist_ok=True)
        
        # Indices for fast lookup
        self.tag_index: Dict[str, List[str]] = {}
        self.source_index: Dict[str, List[str]] = {}
        self.certainty_index: Dict[str, List[str]] = {}
        
        self.lock = threading.RLock()
        self._load_indices()
    
    def _load_indices(self):
        """Load or rebuild indices from vaults"""
        for k_type, vault_dir in self.vaults.items():
            if not vault_dir.exists():
                continue
            for node_file in vault_dir.glob("*.json"):
                try:
                    with open(node_file, 'r') as f:
                        node = KnowledgeNode.from_dict(json.load(f))
                        self._index_node(node)
                except Exception as e:
                    print(f"Error loading {node_file}: {e}")
    
    def _index_node(self, node: KnowledgeNode):
        """Add node to indices"""
        for tag in node.tags:
            if tag not in self.tag_index:
                self.tag_index[tag] = []
            if node.node_id not in self.tag_index[tag]:
                self.tag_index[tag].append(node.node_id)
        
        for url in node.source_urls:
            if url not in self.source_index:
                self.source_index[url] = []
            if node.node_id not in self.source_index[url]:
                self.source_index[url].append(node.node_id)
        
        certainty_key = f"{node.knowledge_type.value}_{node.certainty.value}"
        if certainty_key not in self.certainty_index:
            self.certainty_index[certainty_key] = []
        if node.node_id not in self.certainty_index[certainty_key]:
            self.certainty_index[certainty_key].append(node.node_id)
    
    def _save_node(self, node: KnowledgeNode):
        """Save node to appropriate vault"""
        vault_dir = self.vaults[node.knowledge_type]
        node_file = vault_dir / f"{node.node_id}.json"
        
        with open(node_file, 'w') as f:
            json.dump(node.to_dict(), f, indent=2)
    
    def absorb_findings(
        self,
        token_id: str,
        session_report: Dict,
        auto_classify: bool = True
    ) -> Tuple[bool, List[str], str]:
        """
        Absorb research findings into vaults
        Returns (success, node_ids, message)
        """
        gate = get_gate()
        
        # Validate permission
        allowed, reason = gate.validate_action(
            token_id, 
            "research", 
            ResearchDomain(session_report.get("domain", "general"))
        )
        
        if not allowed:
            return False, [], f"Permission denied: {reason}"
        
        with self.lock:
            node_ids = []
            findings = session_report.get("findings", [])
            
            for finding in findings:
                # Classify knowledge type
                if auto_classify:
                    k_type, certainty = self._classify_finding(finding, session_report)
                else:
                    k_type = KnowledgeType.A_POSTERIORI
                    certainty = CertaintyLevel.EMPIRICAL
                
                # Create knowledge node
                node_id = self._generate_node_id(finding, session_report)
                
                node = KnowledgeNode(
                    node_id=node_id,
                    content=finding.get("excerpt", ""),
                    knowledge_type=k_type,
                    certainty=certainty,
                    source_session=session_report.get("session_id", ""),
                    source_urls=[finding.get("source", "")],
                    created_at=time.time(),
                    dependencies=[],
                    contradictions=[],
                    tags=self._extract_tags(finding, session_report),
                    context={
                        "title": finding.get("title", ""),
                        "relevance": finding.get("relevance", 0),
                        "query": session_report.get("query", "")
                    }
                )
                
                # Check for contradictions before saving
                contradictions = self._detect_contradictions(node)
                node.contradictions = contradictions
                
                # Save to vault
                self._save_node(node)
                self._index_node(node)
                node_ids.append(node_id)
                
                # If contradictions found, create meta-knowledge
                if contradictions:
                    self._create_contradiction_record(node, contradictions)
            
            # Attempt synthesis if enough nodes
            if len(node_ids) >= 2:
                self._attempt_synthesis(node_ids, session_report)
            
            return True, node_ids, f"Absorbed {len(node_ids)} knowledge nodes"
    
    def _classify_finding(
        self, 
        finding: Dict, 
        session_report: Dict
    ) -> Tuple[KnowledgeType, CertaintyLevel]:
        """
        Classify finding into epistemological category
        """
        content = finding.get("excerpt", "").lower()
        query = session_report.get("query", "").lower()
        
        # A Priori indicators (definitions, mathematics, logic)
        a_priori_indicators = [
            "is defined as", "by definition", "necessarily", "logically",
            "implies", "if and only if", "tautology", "axiom",
            "mathematically", "proven theorem", "identity"
        ]
        
        # A Posteriori indicators (observation, measurement)
        a_posteriori_indicators = [
            "observed", "measured", "detected", "recorded",
            "study found", "data shows", "experiment",
            "survey", "reported", "witnessed"
        ]
        
        # Check indicators
        a_priori_score = sum(1 for ind in a_priori_indicators if ind in content)
        a_posteriori_score = sum(1 for ind in a_posteriori_indicators if ind in content)
        
        # Determine type
        if a_priori_score > a_posteriori_score and a_priori_score > 0:
            k_type = KnowledgeType.A_PRIORI
            certainty = CertaintyLevel.DEDUCTIVE
        elif a_posteriori_score > 0:
            k_type = KnowledgeType.A_POSTERIORI
            certainty = CertaintyLevel.EMPIRICAL
        else:
            k_type = KnowledgeType.A_POSTERIORI
            certainty = CertaintyLevel.INDUCTIVE
        
        # Adjust certainty based on source reliability (simplified)
        relevance = finding.get("relevance", 1)
        if relevance >= 3:
            certainty = CertaintyLevel(min(certainty.value + 0.1, 1.0))
        elif relevance == 1:
            certainty = CertaintyLevel(max(certainty.value - 0.1, 0.1))
        
        return k_type, certainty
    
    def _generate_node_id(self, finding: Dict, session_report: Dict) -> str:
        """Generate unique node ID"""
        content = finding.get("excerpt", "")[:100]
        source = finding.get("source", "")
        data = f"{content}{source}{time.time()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def _extract_tags(self, finding: Dict, session_report: Dict) -> List[str]:
        """Extract tags from content and query"""
        tags = []
        content = finding.get("excerpt", "")
        query = session_report.get("query", "")
        
        # Extract key terms (simplified)
        words = re.findall(r'\b[A-Z][a-z]+\b', content)
        word_freq = {}
        for word in words:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        # Top frequent capitalized words as tags
        top_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:5]
        tags.extend([w[0].lower() for w in top_words])
        
        # Add query terms
        query_terms = query.lower().split()[:3]
        tags.extend(query_terms)
        
        # Deduplicate
        return list(set(tags))
    
    def _detect_contradictions(self, new_node: KnowledgeNode) -> List[str]:
        """Detect contradictions with existing knowledge"""
        contradictions = []
        
        # Check nodes with similar tags
        for tag in new_node.tags:
            if tag in self.tag_index:
                for existing_id in self.tag_index[tag]:
                    if existing_id == new_node.node_id:
                        continue
                    
                    # Load existing node
                    existing = self._load_node_by_id(existing_id)
                    if not existing:
                        continue
                    
                    # Simple contradiction detection (negation patterns)
                    if self._are_contradictory(new_node.content, existing.content):
                        contradictions.append(existing_id)
        
        return contradictions
    
    def _are_contradictory(self, content1: str, content2: str) -> bool:
        """Simple contradiction detection"""
        # Look for negation patterns
        negation_patterns = [
            (r"\bis\b", r"\bis not\b"),
            (r"\bdoes\b", r"\bdoes not\b"),
            (r"\bcan\b", r"\bcannot\b"),
            (r"\bwill\b", r"\bwill not\b"),
            (r"\ball\b", r"\bno\b"),
            (r"\balways\b", r"\bnever\b")
        ]
        
        c1_lower = content1.lower()
        c2_lower = content2.lower()
        
        for pos, neg in negation_patterns:
            if re.search(pos, c1_lower) and re.search(neg, c2_lower):
                # Check if subjects match (simplified)
                return True
            if re.search(neg, c1_lower) and re.search(pos, c2_lower):
                return True
        
        return False
    
    def _load_node_by_id(self, node_id: str) -> Optional[KnowledgeNode]:
        """Load node from any vault"""
        for k_type, vault_dir in self.vaults.items():
            node_file = vault_dir / f"{node_id}.json"
            if node_file.exists():
                with open(node_file, 'r') as f:
                    return KnowledgeNode.from_dict(json.load(f))
        return None
    
    def _create_contradiction_record(self, node: KnowledgeNode, contradictions: List[str]):
        """Create meta-knowledge about contradictions"""
        meta_node = KnowledgeNode(
            node_id=f"meta_{node.node_id}",
            content=f"Contradiction detected: Node {node.node_id} contradicts {contradictions}",
            knowledge_type=KnowledgeType.META,
            certainty=CertaintyLevel.AXIOMATIC,
            source_session=node.source_session,
            source_urls=node.source_urls,
            created_at=time.time(),
            dependencies=[node.node_id] + contradictions,
            contradictions=[],
            tags=["contradiction", "meta"] + node.tags,
            context={"type": "contradiction_record", "parties": [node.node_id] + contradictions}
        )
        
        self._save_node(meta_node)
        self._index_node(meta_node)
    
    def _attempt_synthesis(self, node_ids: List[str], session_report: Dict):
        """Attempt to create synthetic conclusions"""
        nodes = [self._load_node_by_id(nid) for nid in node_ids]
        nodes = [n for n in nodes if n is not None]
        
        if len(nodes) < 2:
            return
        
        # Look for patterns that suggest abductive conclusions
        a_posteriori_nodes = [n for n in nodes if n.knowledge_type == KnowledgeType.A_POSTERIORI]
        
        if len(a_posteriori_nodes) >= 2:
            # Create abductive hypothesis
            common_tags = set(a_posteriori_nodes[0].tags)
            for node in a_posteriori_nodes[1:]:
                common_tags &= set(node.tags)
            
            if common_tags:
                conclusion = LogicalConclusion(
                    conclusion_id=f"synth_{hashlib.sha256(str(time.time()).encode()).hexdigest()[:12]}",
                    premise_ids=[n.node_id for n in a_posteriori_nodes],
                    conclusion_type="abduction",
                    statement=f"Hypothesis based on common tags {list(common_tags)}: Pattern observed across {len(a_posteriori_nodes)} empirical findings",
                    confidence=0.5,  # Abductive confidence
                    derived_at=time.time(),
                    verification_status="pending"
                )
                
                # Save as synthesis node
                synth_node = KnowledgeNode(
                    node_id=conclusion.conclusion_id,
                    content=conclusion.statement,
                    knowledge_type=KnowledgeType.SYNTHESIS,
                    certainty=CertaintyLevel.ABDUCTIVE,
                    source_session=session_report.get("session_id", ""),
                    source_urls=[],
                    created_at=time.time(),
                    dependencies=conclusion.premise_ids,
                    contradictions=[],
                    tags=list(common_tags) + ["synthesis", "abduction"],
                    context={
                        "conclusion_type": "abduction",
                        "premise_count": len(a_posteriori_nodes),
                        "verification": "pending"
                    }
                )
                
                self._save_node(synth_node)
                self._index_node(synth_node)
    
    def query_knowledge(
        self,
        query: str,
        k_types: List[KnowledgeType] = None,
        min_certainty: float = 0.0,
        tags: List[str] = None,
        limit: int = 10
    ) -> List[KnowledgeNode]:
        """
        Query absorbed knowledge
        """
        results = []
        
        # Search by tags first
        candidate_ids = set()
        if tags:
            for tag in tags:
                if tag in self.tag_index:
                    candidate_ids.update(self.tag_index[tag])
        
        # If no tags, search all
        if not candidate_ids:
            for k_type, vault_dir in self.vaults.items():
                if k_types and k_type not in k_types:
                    continue
                for node_file in vault_dir.glob("*.json"):
                    candidate_ids.add(node_file.stem)
        
        # Filter and score
        for node_id in candidate_ids:
            node = self._load_node_by_id(node_id)
            if not node:
                continue
            
            # Filter by knowledge type
            if k_types and node.knowledge_type not in k_types:
                continue
            
            # Filter by certainty
            if node.certainty.value < min_certainty:
                continue
            
            # Simple relevance scoring
            score = self._score_relevance(node, query)
            results.append((score, node))
        
        # Sort by score and return top
        results.sort(key=lambda x: x[0], reverse=True)
        return [r[1] for r in results[:limit]]
    
    def _score_relevance(self, node: KnowledgeNode, query: str) -> float:
        """Score relevance of node to query"""
        query_terms = query.lower().split()
        content_lower = node.content.lower()
        
        score = 0
        for term in query_terms:
            if term in content_lower:
                score += 1
        
        # Boost by certainty
        score *= node.certainty.value
        
        return score
    
    def get_vault_statistics(self) -> Dict:
        """Get statistics about vault contents"""
        stats = {}
        for k_type, vault_dir in self.vaults.items():
            count = len(list(vault_dir.glob("*.json")))
            stats[k_type.value] = count
        return stats

# Singleton
absorption_instance = None

def initialize_absorption(vault_system_path: Path):
    global absorption_instance
    absorption_instance = AbsorptionEngine(vault_system_path)
    return absorption_instance

def get_absorption() -> AbsorptionEngine:
    if absorption_instance is None:
        raise RuntimeError("AbsorptionEngine not initialized")
    return absorption_instance
