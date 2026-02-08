#!/usr/bin/env python3
"""
CALI Browser Agent
Lightweight web research tool for CALI Swarm
Permission-controlled, audit-logged, vault_system_1.0 integrated
"""

import json
import time
import re
import urllib.request
import urllib.error
import urllib.parse
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import hashlib
import html

from permission_gate import PermissionGate, PermissionLevel, ResearchDomain, get_gate

@dataclass
class ResearchSession:
    session_id: str
    token_id: str
    query: str
    domain: ResearchDomain
    start_time: float
    pages_accessed: List[Dict]
    findings: List[Dict]
    status: str  # active, completed, failed, revoked

@dataclass
class PageContent:
    url: str
    title: str
    content: str
    accessed_at: float
    content_hash: str
    size_bytes: int

class CALIBrowser:
    """
    CALI's research browser
    - No Selenium/Playwright (too heavy for CPU)
    - Uses urllib + regex parsing (lightweight)
    - All actions permission-validated
    - Results stored in vault_system_1.0
    """
    
    def __init__(self, vault_system_path: Path, temp_path: Path):
        self.vault_path = vault_system_path
        self.temp_path = temp_path
        self.browser_dir = vault_system_path / "browser_sessions"
        self.browser_dir.mkdir(parents=True, exist_ok=True)
        
        self.active_sessions: Dict[str, ResearchSession] = {}
        self.rate_limit_delay = 1.0  # seconds between requests
        self.last_request_time = 0
        
        # User agent rotation
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        ]
        self.ua_index = 0
    
    def _get_headers(self) -> Dict[str, str]:
        """Rotate user agents"""
        headers = {
            "User-Agent": self.user_agents[self.ua_index % len(self.user_agents)],
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "identity",
            "Connection": "keep-alive",
        }
        self.ua_index += 1
        return headers
    
    def _rate_limit(self):
        """Respect rate limits"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        self.last_request_time = time.time()
    
    def _fetch_page(self, url: str) -> Optional[PageContent]:
        """Fetch and parse a web page"""
        try:
            self._rate_limit()
            
            req = urllib.request.Request(url, headers=self._get_headers())
            with urllib.request.urlopen(req, timeout=15) as response:
                content = response.read()
                
                # Decode
                try:
                    text = content.decode('utf-8')
                except UnicodeDecodeError:
                    text = content.decode('latin-1')
                
                # Extract title
                title_match = re.search(r'<title[^>]*>(.*?)</title>', text, re.IGNORECASE | re.DOTALL)
                title = html.unescape(title_match.group(1).strip()) if title_match else url
                
                # Extract main content (simplified)
                # Remove scripts and styles
                text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
                text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.IGNORECASE | re.DOTALL)
                
                # Extract text from common content tags
                content_parts = []
                for tag in ['article', 'main', 'div', 'section']:
                    matches = re.findall(rf'<{tag}[^>]*>(.*?)</{tag}>', text, re.IGNORECASE | re.DOTALL)
                    for match in matches:
                        # Strip remaining tags
                        clean = re.sub(r'<[^>]+>', ' ', match)
                        clean = html.unescape(clean)
                        clean = re.sub(r'\s+', ' ', clean).strip()
                        if len(clean) > 100:
                            content_parts.append(clean)
                
                # Fallback to body
                if not content_parts:
                    body_match = re.search(r'<body[^>]*>(.*?)</body>', text, re.IGNORECASE | re.DOTALL)
                    if body_match:
                        clean = re.sub(r'<[^>]+>', ' ', body_match.group(1))
                        clean = html.unescape(clean)
                        clean = re.sub(r'\s+', ' ', clean).strip()
                        content_parts.append(clean)
                
                full_content = '\n\n'.join(content_parts[:3])  # Top 3 content blocks
                
                return PageContent(
                    url=url,
                    title=title,
                    content=full_content[:50000],  # Limit size
                    accessed_at=time.time(),
                    content_hash=hashlib.sha256(full_content.encode()).hexdigest()[:16],
                    size_bytes=len(full_content.encode())
                )
                
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def start_research(
        self,
        token_id: str,
        query: str,
        domain: ResearchDomain = ResearchDomain.GENERAL,
        max_pages: int = 5
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Start a research session
        Returns (success, message, session_id)
        """
        gate = get_gate()
        
        # Validate permission
        allowed, reason = gate.validate_action(token_id, "research", domain)
        if not allowed:
            return False, f"Permission denied: {reason}", None
        
        # Check if approval needed
        if reason == "APPROVAL_REQUIRED":
            return False, "This research requires human approval", None
        
        # Create session
        session_id = hashlib.sha256(f"{token_id}{query}{time.time()}".encode()).hexdigest()[:16]
        
        session = ResearchSession(
            session_id=session_id,
            token_id=token_id,
            query=query,
            domain=domain,
            start_time=time.time(),
            pages_accessed=[],
            findings=[],
            status="active"
        )
        
        self.active_sessions[session_id] = session
        
        # Save session to vault
        self._save_session(session)
        
        return True, "Research session started", session_id
    
    def execute_search(
        self,
        session_id: str,
        search_terms: List[str],
        sources: List[str] = None
    ) -> List[PageContent]:
        """
        Execute search within session
        Uses DuckDuckGo-lite or direct URL access
        """
        if session_id not in self.active_sessions:
            return []
        
        session = self.active_sessions[session_id]
        results = []
        
        gate = get_gate()
        allowed, reason = gate.validate_action(
            session.token_id, 
            "browse", 
            ResearchDomain(session.domain)
        )
        
        if not allowed:
            session.status = "revoked"
            self._save_session(session)
            return []
        
        # For now, use provided sources or construct search URLs
        urls_to_fetch = sources or []
        
        # Simple search URL construction (DuckDuckGo HTML version)
        if not urls_to_fetch and search_terms:
            for term in search_terms[:3]:  # Limit terms
                search_url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(term)}"
                page = self._fetch_page(search_url)
                if page:
                    # Extract result links
                    links = re.findall(r'class="result__a" href="([^"]+)"', page.content)
                    for link in links[:2]:  # Top 2 results per term
                        if link.startswith('http'):
                            urls_to_fetch.append(link)
        
        # Fetch actual pages
        for url in urls_to_fetch[:5]:  # Max 5 pages per session
            page = self._fetch_page(url)
            if page:
                results.append(page)
                session.pages_accessed.append({
                    "url": page.url,
                    "title": page.title,
                    "hash": page.content_hash,
                    "time": page.accessed_at
                })
                
                # Extract key findings
                findings = self._extract_findings(page, session.query)
                session.findings.extend(findings)
        
        session.status = "completed"
        self._save_session(session)
        
        return results
    
    def _extract_findings(self, page: PageContent, query: str) -> List[Dict]:
        """Extract relevant findings from page content"""
        findings = []
        sentences = re.split(r'(?<=[.!?])\s+', page.content)
        
        query_terms = query.lower().split()
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            # Check relevance
            relevance_score = sum(1 for term in query_terms if term in sentence_lower)
            
            if relevance_score >= 1 and len(sentence) > 50:
                findings.append({
                    "source": page.url,
                    "title": page.title,
                    "excerpt": sentence[:500],
                    "relevance": relevance_score,
                    "timestamp": time.time()
                })
        
        # Return top findings by relevance
        findings.sort(key=lambda x: x["relevance"], reverse=True)
        return findings[:10]
    
    def _save_session(self, session: ResearchSession):
        """Save session to vault_system_1.0"""
        session_file = self.browser_dir / f"{session.session_id}.json"
        with open(session_file, 'w') as f:
            json.dump(asdict(session), f, indent=2, default=str)
    
    def get_session(self, session_id: str) -> Optional[ResearchSession]:
        """Retrieve session"""
        if session_id in self.active_sessions:
            return self.active_sessions[session_id]
        
        # Load from vault
        session_file = self.browser_dir / f"{session_id}.json"
        if session_file.exists():
            with open(session_file, 'r') as f:
                data = json.load(f)
                return ResearchSession(**data)
        return None
    
    def get_findings_report(self, session_id: str) -> Optional[Dict]:
        """Get formatted findings for absorption"""
        session = self.get_session(session_id)
        if not session:
            return None
        
        return {
            "session_id": session_id,
            "query": session.query,
            "domain": session.domain,
            "pages_accessed": len(session.pages_accessed),
            "findings_count": len(session.findings),
            "findings": session.findings,
            "duration": time.time() - session.start_time,
            "status": session.status
        }

# Singleton
browser_instance = None

def initialize_browser(vault_system_path: Path, temp_path: Path):
    global browser_instance
    browser_instance = CALIBrowser(vault_system_path, temp_path)
    return browser_instance

def get_browser() -> CALIBrowser:
    if browser_instance is None:
        raise RuntimeError("CALIBrowser not initialized")
    return browser_instance
