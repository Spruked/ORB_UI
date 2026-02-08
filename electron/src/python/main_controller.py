"""
Main IPC router - delegates to specialized modules
"""

import sys
import json
import time
from pathlib import Path

# Fix Windows unicode
if sys.platform == "win32":
    import io
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
    except:
        pass

# Add all paths
PARENT = Path(__file__).resolve().parent
ROOT = PARENT.parent.parent.parent
# Add current dir for local imports
if str(PARENT) not in sys.path:
    sys.path.insert(0, str(PARENT))

# Import modules
try:
    from sf_orb_controller import SF_ORB_Controller
except ImportError as e:
    print(f"Error importing SF_ORB_Controller: {e}", file=sys.stderr)
    SF_ORB_Controller = None

try:
    from cochlear_bridge import CochlearBridge
except ImportError:
    CochlearBridge = None

try:
    from visidata_bridge import VisiDataBridge
except ImportError:
    VisiDataBridge = None

try:
    from vault_forge_client import VaultForgeClient
except ImportError:
    VaultForgeClient = None

try:
    # ORB Swarm integration
    import sys
    swarm_path = Path(__file__).resolve().parent.parent.parent.parent / "ORB-Swarm_Extention" / "orb_swarm"
    if str(swarm_path) not in sys.path:
        sys.path.insert(0, str(swarm_path))
    from orb_integration.desktop_orb_connector import start_orb_connector
    ORB_SWARM_AVAILABLE = True
except ImportError:
    start_orb_connector = None
    ORB_SWARM_AVAILABLE = False
    print("Warning: ORB Swarm not available", file=sys.stderr)

try:
    from softmax_advisor import SoftMaxAdvisor, MindVerdict
except ImportError:
    SoftMaxAdvisor = None

import json
import os
from datetime import datetime

class UserVaultManager:
    def __init__(self):
        self.vault_dir = os.path.join(os.path.expanduser('~'), '.orb-vaults')
        os.makedirs(self.vault_dir, exist_ok=True)
    
    def create_vault(self, user_data):
        safe_email = user_data['userEmail'].replace('@', '_at_').replace('.', '_')
        vault_file = os.path.join(self.vault_dir, f"{safe_email}.vault.json")
        
        vault_data = {
            'user_info': {
                'name': user_data['userName'],
                'email': user_data['userEmail'],
                'info': user_data.get('userInfo', ''),
                'created_at': datetime.now().isoformat()
            },
            'orb_config': {
                'name': user_data['orbName'],
                'gender': user_data['orbGender'],
                'color': user_data['orbColor']
            },
            'legal': {
                'terms_accepted': user_data['acceptedTerms'],
                'privacy_accepted': user_data['acceptedPrivacy'],
                'accepted_at': datetime.now().isoformat()
            },
            'interactions': [],
            'preferences': {}
        }
        
        with open(vault_file, 'w') as f:
            json.dump(vault_data, f, indent=2)
        
        print(f"User vault created: {vault_file}")
        return {'status': 'success', 'vault_path': vault_file}


class MainController:
    """Routes IPC messages to appropriate modules"""
    
    def __init__(self):
        print("Initializing ORB-UI Controller...", file=sys.stderr)
        
        # Core cognition
        self.orb = SF_ORB_Controller() if SF_ORB_Controller else None
        
        # Extensions - with error handling
        # Temporarily disable cochlear bridge to avoid import hangs
        self.cochlear = None  # CochlearBridge() if CochlearBridge else None
            
        try:
            self.visidata = VisiDataBridge() if VisiDataBridge else None
        except Exception as e:
            print(f"⚠️ VisiData Bridge failed to initialize: {e}", file=sys.stderr)
            self.visidata = None
            
        try:
            self.vault_forge = VaultForgeClient() if VaultForgeClient else None
        except Exception as e:
            print(f"⚠️ Vault Forge failed to initialize: {e}", file=sys.stderr)
            self.vault_forge = None
        
        # ORB Swarm
        try:
            if ORB_SWARM_AVAILABLE:
                # Initialize swarm connector with vault path
                vault_path = Path.home() / '.orb-vaults'
                orb_x_path = Path(__file__).resolve().parent.parent.parent.parent / "SF-ORB"
                core4_path = Path(__file__).resolve().parent.parent.parent.parent / "Epistemic_Gravity_Field"
                self.orb_swarm = start_orb_connector(str(vault_path), str(orb_x_path), str(core4_path))
                print("✓ ORB Swarm connected", file=sys.stderr)
            else:
                self.orb_swarm = None
        except Exception as e:
            print(f"⚠️ ORB Swarm failed to initialize: {e}", file=sys.stderr)
            self.orb_swarm = None
        
        # User vault manager
        self.vault_manager = UserVaultManager()
        
        print("✓ All modules loaded", file=sys.stderr)
    
    def handle(self, msg: dict) -> dict:
        """Route message to handler"""
        msg_type = msg.get("type")
        
        # Core cognition
        if msg_type in ("cursor_move", "cursor_movement"):
            return self._handle_cursor(msg)
        
        elif msg_type == "tribunal_query":
            return self._handle_tribunal(msg)
        
        # Voice/Audio
        elif msg_type == "speak":
            if self.cochlear:
                return self.cochlear.speak(
                    msg.get("text"),
                    msg.get("voice", "default")
                )
            return {"error": "Cochlear module not loaded"}
        
        elif msg_type == "listen":
            if self.cochlear:
                return self.cochlear.listen_and_transcribe(
                    msg.get("duration", 5)
                )
            return {"error": "Cochlear module not loaded"}
        
        # VisiData
        elif msg_type == "organize_folder":
            if self.visidata:
                return self.visidata.organize_folder(
                    msg.get("path"),
                    msg.get("by", "type")
                )
            return {"error": "VisiData module not loaded"}
        
        elif msg_type == "analyze_data":
            if self.visidata:
                return self.visidata.analyze_data(msg.get("path"))
            return {"error": "VisiData module not loaded"}
        
        elif msg_type == "open_visidata":
            if self.visidata:
                return self.visidata.open_in_visidata(msg.get("path"))
            return {"error": "VisiData module not loaded"}
        
        # Vault Forge
        elif msg_type == "vault_store":
            if self.vault_forge:
                return self.vault_forge.store_secure(msg.get("data"))
            return {"error": "Vault Forge module not loaded"}
        
        elif msg_type == "prepare_mint":
            if self.vault_forge:
                return self.vault_forge.prepare_truemark_mint(msg.get("data"))
            return {"error": "Vault Forge module not loaded"}
        
        elif msg_type == "check_vault_status":
            if self.vault_forge:
                return self.vault_forge.check_availability()
            return {"error": "Vault Forge module not loaded"}
        
        # User Vault
        elif msg_type == "create-user-vault":
            return self.vault_manager.create_vault(msg.get("data", {}))
        
        # Voice Command
        elif msg_type == "voice-command":
            return self._handle_voice_command(msg)
        
        # ORB Swarm Research
        elif msg_type == "request_research":
            if self.orb_swarm:
                return self.orb_swarm.request_research(
                    msg.get("query"),
                    msg.get("domain", "epistemology")
                )
            return {"error": "ORB Swarm not available"}
        
        # Cochlear Signals (Pre-cognitive)
        elif msg_type == "process_audio_signals":
            if self.orb:
                return self.orb.process_cochlear_signals(msg.get("cochlear_data", {}))
            return {"error": "ORB controller not loaded"}
        
        elif msg_type == "get_cochlear_signals":
            if self.cochlear:
                audio_path = msg.get("audio_path")
                if audio_path:
                    return self.cochlear.get_cochlear_signals(audio_path)
                return {"error": "No audio_path provided"}
            return {"error": "Cochlear module not loaded"}
        
        # Status
        elif msg_type == "get_status":
            return {
                "type": "status_response",
                "data": {
                    "cognition": "active" if self.orb else "inactive",
                    "voice": self.cochlear.voice_enabled if self.cochlear else False,
                    "visidata": self.visidata.vd_available if self.visidata else False,
                    "vault_forge": self.vault_forge.check_availability() if self.vault_forge else {}
                }
            }
        
        elif msg_type == "shutdown":
            return {"type": "shutdown_ack"}
        
        else:
            return {"type": "error", "message": f"Unknown: {msg_type}"}
    
    def _handle_cursor(self, msg):
        """Delegate to SF-ORB"""
        if not self.orb:
            return {"type": "error", "message": "Orb controller not available"}
        
        x = msg.get("x", msg.get("coordinates", [0,0])[0])
        y = msg.get("y", msg.get("coordinates", [0,0])[1])
        orb_x = msg.get("orb_x")
        orb_y = msg.get("orb_y")
        
        stimulus = {
            "type": "cursor_movement",
            "coordinates": [x, y],
            "orb_coordinates": [orb_x, orb_y] if orb_x else [0,0],
            "velocity": msg.get("velocity", 1.0),
            "intent": "navigation",
            "meta": {"test_mode": True}
        }
        
        thought = self.orb.cognitively_emerge(stimulus)
        if thought:
            # Reusing the build_pulse logic from sf_orb_controller if possible
            # For now, a simple placeholder or import if we can
            from sf_orb_controller import build_pulse
            pulse = build_pulse(thought)
            return {"type": "cognitive_pulse", "data": pulse}
        return {"type": "error", "message": "No thought emerged"}
    
    def _handle_tribunal(self, msg):
        """Delegate to Core-4 + SoftMax"""
        if not self.orb or not self.orb.tribunal:
            return {"type": "error", "message": "Tribunal not available"}
            
        # Get Core-4 verdicts
        verdicts = self.orb.tribunal.deliberate(
            msg.get("query"),
            msg.get("context", {})
        )
        
        # Get SoftMax advisory
        if SoftMaxAdvisor:
            advisor = SoftMaxAdvisor()
            
            mind_verdicts = [
                MindVerdict(
                    mind=m,
                    verdict=v.get("verdict", "defer"),
                    confidence=v.get("confidence", 0.5),
                    rationale=v.get("rationale", "")
                )
                for m, v in verdicts.items()
            ]
            
            advisory = advisor.advise(mind_verdicts)
        else:
            advisory = {"error": "SoftMax Advisor not loaded"}
        
        return {
            "type": "tribunal_response",
            "core_4_verdicts": verdicts,
            "softmax_advisory": advisory,
            "final_note": "Advisory only - human decides"
        }
    
    def _handle_voice_command(self, msg):
        """Process voice command through ORB cognition"""
        command = msg.get("command", "").lower()
        
        # Simple command processing - can be expanded
        if "status" in command:
            return {"type": "voice_response", "response": "All systems operational"}
        elif "help" in command:
            return {"type": "voice_response", "response": "I can help with queries, data analysis, and secure storage"}
        else:
            # Delegate to tribunal for complex queries
            return self._handle_tribunal({"query": command})


def main():
    """IPC loop"""
    controller = MainController()
    
    print(json.dumps({"type": "ready"}), flush=True)
    
    for line in sys.stdin:
        try:
            msg = json.loads(line.strip())
            response = controller.handle(msg)
            print(json.dumps(response), flush=True)
            
            if response.get("type") == "shutdown_ack":
                break
                
        except Exception as e:
            print(json.dumps({"type": "error", "message": str(e)}), flush=True)


if __name__ == "__main__":
    main()
