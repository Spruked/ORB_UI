#!/usr/bin/env python3
"""
CALI Swarm Permission Gate
Controls all access to swarm capabilities
Integrates with vault_system_1.0 security model
"""

import json
import hashlib
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import threading

class PermissionLevel(Enum):
    DENIED = 0
    QUERY_ONLY = 1      # Can ask questions, no research
    SUPERVISED_RESEARCH = 2  # Research with human approval
    AUTONOMOUS_RESEARCH = 3  # Full research privileges
    ADMIN = 4           # Can modify permissions

class ResearchDomain(Enum):
    GENERAL = "general"
    TECHNICAL = "technical"
    PHILOSOPHICAL = "philosophical"
    SCIENTIFIC = "scientific"
    NEWS = "news"
    ARCHIVE = "archive"

@dataclass
class PermissionToken:
    token_id: str
    level: PermissionLevel
    domains: List[ResearchDomain]
    granted_by: str
    granted_at: float
    expires_at: float
    max_queries: int
    queries_used: int
    restrictions: List[str]
    
    def is_valid(self) -> bool:
        return time.time() < self.expires_at and self.queries_used < self.max_queries
    
    def can_access_domain(self, domain: ResearchDomain) -> bool:
        return domain in self.domains

class PermissionGate:
    """
    Central permission controller for CALI Swarm
    All swarm actions must pass through this gate
    """
    
    def __init__(self, vault_system_path: Path):
        self.vault_path = vault_system_path
        self.permissions_dir = vault_system_path / "permissions"
        self.tokens_file = self.permissions_dir / "active_tokens.json"
        self.audit_log = self.permissions_dir / "permission_audit.log"
        self.lock = threading.RLock()
        
        # Ensure directories exist
        self.permissions_dir.mkdir(parents=True, exist_ok=True)
        
        # Load or initialize
        self.active_tokens: Dict[str, PermissionToken] = {}
        self._load_tokens()
        
    def _load_tokens(self):
        """Load active tokens from vault_system_1.0"""
        if self.tokens_file.exists():
            with open(self.tokens_file, 'r') as f:
                data = json.load(f)
                for token_id, token_data in data.items():
                    token_data['level'] = PermissionLevel(token_data['level'])
                    token_data['domains'] = [ResearchDomain(d) for d in token_data['domains']]
                    self.active_tokens[token_id] = PermissionToken(**token_data)
    
    def _save_tokens(self):
        """Persist tokens to vault_system_1.0"""
        with self.lock:
            data = {}
            for tid, token in self.active_tokens.items():
                token_dict = asdict(token)
                token_dict['level'] = token.level.value
                token_dict['domains'] = [d.value for d in token.domains]
                data[tid] = token_dict
            
            with open(self.tokens_file, 'w') as f:
                json.dump(data, f, indent=2)
    
    def _log_audit(self, action: str, token_id: str, details: str):
        """Log all permission actions"""
        timestamp = datetime.now().isoformat()
        log_entry = f"[{timestamp}] {action} | Token: {token_id} | {details}\n"
        with open(self.audit_log, 'a') as f:
            f.write(log_entry)
    
    def request_permission(
        self,
        requester: str,
        level: PermissionLevel,
        domains: List[ResearchDomain],
        duration_hours: int = 24,
        max_queries: int = 100,
        restrictions: List[str] = None,
        admin_token: Optional[str] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Request permission to use swarm capabilities
        Returns (granted, token_id)
        """
        with self.lock:
            # Check if admin approval needed
            if level.value >= PermissionLevel.AUTONOMOUS_RESEARCH.value:
                if not admin_token or not self._validate_admin_token(admin_token):
                    self._log_audit("PERMISSION_DENIED", "NEW", f"Admin required for {level.name}")
                    return False, None
            
            # Generate token
            token_data = f"{requester}{time.time()}{level.name}"
            token_id = hashlib.sha256(token_data.encode()).hexdigest()[:16]
            
            token = PermissionToken(
                token_id=token_id,
                level=level,
                domains=domains,
                granted_by=requester if not admin_token else self.active_tokens.get(admin_token, PermissionToken("", PermissionLevel.DENIED, [], "", 0, 0, 0, 0, [])).granted_by,
                granted_at=time.time(),
                expires_at=time.time() + (duration_hours * 3600),
                max_queries=max_queries,
                queries_used=0,
                restrictions=restrictions or []
            )
            
            self.active_tokens[token_id] = token
            self._save_tokens()
            self._log_audit("PERMISSION_GRANTED", token_id, f"Level: {level.name}, Domains: {[d.value for d in domains]}")
            
            return True, token_id
    
    def validate_action(
        self,
        token_id: str,
        action: str,
        domain: ResearchDomain,
        requires_approval: bool = False
    ) -> Tuple[bool, str]:
        """
        Validate if action is permitted
        Returns (allowed, reason)
        """
        with self.lock:
            if token_id not in self.active_tokens:
                return False, "Invalid or expired token"
            
            token = self.active_tokens[token_id]
            
            if not token.is_valid():
                return False, "Token expired or query limit reached"
            
            if not token.can_access_domain(domain):
                return False, f"Domain {domain.value} not permitted"
            
            # Check level restrictions
            if action == "research":
                if token.level.value < PermissionLevel.SUPERVISED_RESEARCH.value:
                    return False, "Research requires SUPERVISED_RESEARCH level or higher"
                
                if requires_approval and token.level.value < PermissionLevel.AUTONOMOUS_RESEARCH.value:
                    return False, "APPROVAL_REQUIRED"
            
            if action == "browse" and token.level.value < PermissionLevel.SUPERVISED_RESEARCH.value:
                return False, "Browsing requires SUPERVISED_RESEARCH level or higher"
            
            # Increment usage
            token.queries_used += 1
            self._save_tokens()
            
            self._log_audit("ACTION_VALIDATED", token_id, f"Action: {action}, Domain: {domain.value}")
            return True, "OK"
    
    def _validate_admin_token(self, token_id: str) -> bool:
        """Check if token has admin privileges"""
        if token_id not in self.active_tokens:
            return False
        return self.active_tokens[token_id].level == PermissionLevel.ADMIN
    
    def revoke_token(self, token_id: str, admin_token: str) -> bool:
        """Revoke a permission token"""
        if not self._validate_admin_token(admin_token):
            return False
        
        with self.lock:
            if token_id in self.active_tokens:
                del self.active_tokens[token_id]
                self._save_tokens()
                self._log_audit("TOKEN_REVOKED", token_id, "By admin")
                return True
        return False
    
    def get_token_status(self, token_id: str) -> Optional[Dict]:
        """Get current token status"""
        if token_id not in self.active_tokens:
            return None
        
        token = self.active_tokens[token_id]
        return {
            "token_id": token.token_id,
            "level": token.level.name,
            "domains": [d.value for d in token.domains],
            "queries_remaining": token.max_queries - token.queries_used,
            "expires_in_hours": (token.expires_at - time.time()) / 3600,
            "is_valid": token.is_valid()
        }

# Singleton instance
gate = None

def initialize_gate(vault_system_path: Path):
    global gate
    gate = PermissionGate(vault_system_path)
    return gate

def get_gate() -> PermissionGate:
    if gate is None:
        raise RuntimeError("PermissionGate not initialized")
    return gate
