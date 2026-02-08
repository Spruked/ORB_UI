"""
VisiData integration for data organization tasks
"""

import subprocess
import json
import tempfile
from pathlib import Path
from typing import Dict, List, Optional


class VisiDataBridge:
    """
    Bridge to VisiData for folder/file organization.
    """
    
    def __init__(self):
        self.vd_available = self._check_visidata()
    
    def _check_visidata(self) -> bool:
        """Check if visidata is installed"""
        try:
            result = subprocess.run(
                ["vd", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except:
            return False
    
    def organize_folder(self, folder_path: str, organize_by: str = "type") -> Dict:
        """
        Analyze folder contents, suggest organization.
        """
        if not self.vd_available:
            return {"error": "VisiData not installed"}
        
        path = Path(folder_path)
        if not path.exists():
            return {"error": f"Path not found: {folder_path}"}
        
        # Scan folder
        files = list(path.iterdir())
        
        # Categorize
        categories = {}
        for f in files:
            if f.is_file():
                ext = f.suffix.lower() or "no_extension"
                cat = self._categorize_extension(ext)
                categories.setdefault(cat, []).append(str(f.name))
        
        # Generate organization script
        script = self._generate_org_script(folder_path, categories, organize_by)
        
        return {
            "path": folder_path,
            "file_count": len(files),
            "categories": categories,
            "suggested_script": script,
            "can_execute": True
        }
    
    def _categorize_extension(self, ext: str) -> str:
        """Map extension to category"""
        categories = {
            ".txt": "documents", ".md": "documents", ".pdf": "documents",
            ".py": "code", ".js": "code", ".html": "code", ".css": "code",
            ".jpg": "images", ".png": "images", ".gif": "images",
            ".mp3": "audio", ".wav": "audio",
            ".mp4": "video", ".mov": "video",
            ".csv": "data", ".json": "data", ".xlsx": "data"
        }
        return categories.get(ext, "other")
    
    def _generate_org_script(self, folder: str, categories: Dict, method: str) -> str:
        """Generate bash script for organization"""
        lines = ["#!/bin/bash", f"cd '{folder}'", ""]
        
        for cat, files in categories.items():
            lines.append(f"mkdir -p {cat}")
            for f in files:
                lines.append(f"mv '{f}' {cat}/")
        
        return "\n".join(lines)
    
    def open_in_visidata(self, file_path: str) -> Dict:
        """
        Launch VisiData with file.
        """
        if not self.vd_available:
            return {"error": "VisiData not installed"}
        
        try:
            subprocess.Popen(
                ["vd", file_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            return {"success": True, "launched": file_path}
        except Exception as e:
            return {"error": str(e)}
    
    def analyze_data(self, file_path: str) -> Dict:
        """
        Quick analysis of data file (CSV, JSON, etc.)
        """
        path = Path(file_path)
        if not path.exists():
            return {"error": "File not found"}
        
        # Basic stats
        try:
            if path.suffix == '.csv':
                import csv
                with open(path) as f:
                    reader = csv.reader(f)
                    headers = next(reader)
                    row_count = sum(1 for _ in reader)
                
                return {
                    "type": "csv",
                    "columns": len(headers),
                    "rows": row_count,
                    "headers": headers,
                    "can_open_visidata": self.vd_available
                }
            
            elif path.suffix == '.json':
                with open(path) as f:
                    data = json.load(f)
                
                return {
                    "type": "json",
                    "structure": type(data).__name__,
                    "keys": list(data.keys()) if isinstance(data, dict) else None,
                    "length": len(data) if hasattr(data, '__len__') else None,
                    "can_open_visidata": self.vd_available
                }
            
            else:
                return {
                    "type": "unknown",
                    "size": path.stat().st_size,
                    "can_open_visidata": self.vd_available
                }
                
        except Exception as e:
            return {"error": str(e)}
