"""
Vault Forge API client for upsell integration
"""

import requests
import json
import time
from typing import Dict, Optional


class VaultForgeClient:
    """
    Client for Vault Forge API.
    Handles authentication, storage, and upsell prompts.
    """
    
    def __init__(self, base_url: str = "https://vault.spruked.com/api"):
        self.base_url = base_url
        self.api_key = None
        self.authenticated = False
    
    def check_availability(self) -> Dict:
        """
        Check if Vault Forge is available for this user.
        Returns upsell prompt if not subscribed.
        """
        # Check local config for subscription
        # If not found, return upsell info
        
        return {
            "available": False,  # Would check actual subscription
            "tier": "none",
            "upsell": {
                "title": "Vault Forge Base Edition",
                "price": "$199 one-time",
                "features": [
                    "Encrypted vault storage",
                    "Workflow permanence",
                    "Provenance tracking",
                    "Chain-of-custody",
                    "TrueMark mint integration"
                ],
                "cta": "Upgrade to Vault Forge",
                "url": "https://spruked.com/vault-forge"
            }
        }
    
    def store_secure(self, data: Dict, encryption: bool = True) -> Dict:
        """
        Store data in Vault Forge.
        If not subscribed, return upsell prompt.
        """
        availability = self.check_availability()
        if not availability["available"]:
            return {
                "stored": False,
                "upsell": availability["upsell"],
                "local_fallback": True,
                "local_path": self._store_local(data)
            }
        
        # Actual API call to Vault Forge
        try:
            response = requests.post(
                f"{self.base_url}/vault/store",
                json={
                    "data": data,
                    "encryption": encryption,
                    "timestamp": time.time()
                },
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                return {
                    "stored": True,
                    "vault_id": result["vault_id"],
                    "encrypted": encryption,
                    "url": result.get("vault_url")
                }
            else:
                return {
                    "stored": False,
                    "error": response.text,
                    "local_fallback": True
                }
                
        except Exception as e:
            return {
                "stored": False,
                "error": str(e),
                "local_fallback": True,
                "local_path": self._store_local(data)
            }
    
    def _store_local(self, data: Dict) -> str:
        """Fallback local storage"""
        import tempfile
        import json
        
        fd, path = tempfile.mkstemp(suffix='.vault.json')
        with open(fd, 'w') as f:
            json.dump(data, f, indent=2)
        
        return path
    
    def prepare_truemark_mint(self, data: Dict) -> Dict:
        """
        Prepare data for TrueMark minting.
        Requires Vault Forge subscription.
        """
        availability = self.check_availability()
        
        return {
            "prepared": True,
            "mint_ready_package": {
                "data_hash": self._hash_data(data),
                "timestamp": time.time(),
                "provenance": data.get("provenance", {}),
                "vault_forge_required": not availability["available"],
                "estimated_mint_cost": "$14.88"
            },
            "upsell": None if availability["available"] else availability["upsell"]
        }
    
    def _hash_data(self, data: Dict) -> str:
        import hashlib
        return hashlib.sha256(
            json.dumps(data, sort_keys=True).encode()
        ).hexdigest()[:16]
