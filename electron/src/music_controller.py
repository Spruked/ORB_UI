# music_controller.py
# Music service integration with permission gates

import webbrowser
import subprocess
import platform
import os
import json
from typing import Optional

class MusicController:
    SERVICES = {
        'amazon': {
            'url': 'https://music.amazon.com',
            'app': 'Amazon Music',
            'win_path': r'%LOCALAPPDATA%\Amazon Music\Amazon Music.exe',
            'mac_path': '/Applications/Amazon Music.app'
        },
        'youtube': {
            'url': 'https://music.youtube.com',
            'app': 'YouTube Music',
            'win_path': None,  # Web-only
            'mac_path': None
        },
        'pandora': {
            'url': 'https://www.pandora.com',
            'app': 'Pandora',
            'win_path': None,
            'mac_path': None
        }
    }
    
    def __init__(self, permission_gate):
        self.permission_gate = permission_gate
        self.authorized_services = set()
    
    async def play(self, service: str, query: Optional[str] = None) -> dict:
        """Play music via verbal request with permission check"""
        service = service.lower()
        
        if service not in self.SERVICES:
            return {'error': f'Unknown service: {service}'}
        
        # Check permission
        if service not in self.authorized_services:
            # We assume permission_gate is an object that can handle async requests to UI
            permitted = await self.permission_gate.request(
                'music:play',
                {'service': service, 'query': query}
            )
            if not permitted:
                return {'status': 'denied', 'message': 'User declined permission'}
            self.authorized_services.add(service)
        
        # Launch service
        config = self.SERVICES[service]
        
        # Try native app first, fall back to web
        if self._launch_native(config):
            return {'status': 'playing', 'service': service, 'via': 'native_app'}
        
        # Web fallback with search
        url = config['url']
        if query:
            url += f'/search?q={query.replace(" ", "+")}'
        
        webbrowser.open(url)
        return {'status': 'playing', 'service': service, 'via': 'web', 'url': url}
    
    def _launch_native(self, config: dict) -> bool:
        """Attempt to launch native app"""
        system = platform.system()
        path = None
        
        if system == 'Windows' and config['win_path']:
            path = os.path.expandvars(config['win_path'])
            if os.path.exists(path):
                try:
                    subprocess.Popen(path, shell=True)
                    return True
                except:
                    return False
        
        elif system == 'Darwin' and config['mac_path']:
            path = config['mac_path']
            if os.path.exists(path):
                try:
                    subprocess.Popen(['open', path])
                    return True
                except:
                    return False
        
        return False
    
    def pause(self, service: str) -> dict:
        """Pause playback (OS-level media key)"""
        # Simulate media key press
        system = platform.system()
        if system == 'Windows':
            import ctypes
            ctypes.windll.user32.keybd_event(0xB3, 0, 0, 0)  # VK_MEDIA_PLAY_PAUSE
        elif system == 'Darwin':
            # AppleScript for media keys
            subprocess.run(['osascript', '-e', 'tell application "System Events" to key code 103'])
        return {'status': 'paused'}
