#!/usr/bin/env python3
"""
SF-ORB Controller - Fixed Consolidated Version
Single entry point for Electron IPC
"""

import time
import sys
import json
import math
import hashlib
import asyncio
import threading
from pathlib import Path
from collections import deque

# Path setup
ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

# Also add current src dir for local imports
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

# Core imports
try:
    from bayesian_engine import BayesianEngine
except ImportError:
    BayesianEngine = None
    print("Warning: BayesianEngine not available", file=sys.stderr)

# Add SF-ORB to path for internal modules
SFORB_PATH = ROOT / "SF-ORB"
if str(SFORB_PATH) not in sys.path:
    sys.path.append(str(SFORB_PATH))

try:
    # Check if music_controller is in parent or current dir
    try:
        from music_controller import MusicController
    except ImportError:
        import sys
        sys.path.append(str(SRC_DIR))
        from music_controller import MusicController
except ImportError:
    MusicController = None
    print("Warning: MusicController not available", file=sys.stderr)

# HLSF Geometry
try:
    from hlsf_geometry.engine import hlsf_singleton
    HLSF_AVAILABLE = True
except ImportError:
    HLSF_AVAILABLE = False
    print("Warning: HLSF geometry not available", file=sys.stderr)

# Core-4 Tribunal
try:
    from core_4_minds.tribunal import FourMindTribunal
    TRIBUNAL_AVAILABLE = True
except ImportError:
    TRIBUNAL_AVAILABLE = False
    print("Warning: Core-4 Tribunal not available", file=sys.stderr)

# Vault System
try:
    from vault_system.manager import VaultManager
    VAULT_AVAILABLE = True
except ImportError:
    VAULT_AVAILABLE = False
    print("Warning: Vault system not available", file=sys.stderr)

# Epistemic Gravity Field
try:
    EGF_PATH = ROOT / 'Epistemic_Gravity_Field'
    if str(EGF_PATH) not in sys.path:
        sys.path.append(str(EGF_PATH))
    from space_field import SpaceFieldCognition
    import torch
    TORCH_AVAILABLE = True
except ImportError as e:
    TORCH_AVAILABLE = False
    print(f"Warning: Epistemic Gravity Field not loaded: {e}", file=sys.stderr)


# =============================================================================
# SUPPORTING CLASSES
# =============================================================================

class EpistemicGravityBridge:
    def __init__(self):
        self.active = TORCH_AVAILABLE
        self.dim = 32
        if self.active:
            print("Wiring Epistemic Gravity Field...", file=sys.stderr)
            try:
                self.field = SpaceFieldCognition(device="cpu")
                self.dim = self.field.config.DIM
                print("✓ Epistemic Gravity Online (32³ Tensor)", file=sys.stderr)
            except Exception as e:
                print(f"Error initializing SpaceField: {e}", file=sys.stderr)
                self.active = False

    def process_stimulus(self, stimulus):
        if not self.active:
            return {}
        
        self.field.step()

        if stimulus.get("type") == "cursor_movement":
            coords = stimulus.get("coordinates", [0, 0])
            x = int((coords[0] / 1920.0) * (self.dim - 1))
            y = int((coords[1] / 1080.0) * (self.dim - 1))
            x = max(0, min(x, self.dim - 1))
            y = max(0, min(y, self.dim - 1))
            
            signal = torch.zeros(self.dim, self.dim, self.dim, 4)
            z = self.dim // 2
            intensity = min(stimulus.get("velocity", 1.0) / 10.0, 1.0)
            signal[x, y, z, :] = intensity
            
            self.field.broadcast_to_field(signal)
            
        return self.field.get_field_stats()


class HabitTracker:
    """Humean constant conjunction tracker"""
    
    def __init__(self, vault_manager):
        self.vault = vault_manager
        if self.vault and not hasattr(self.vault, "posteriori_cache"):
            self.vault.posteriori_cache = {}
        self.sequence_buffer = deque(maxlen=5)
        self.pattern_cache = {}

    def record_observation(self, stimulus):
        if stimulus.get("type") != "cursor_movement":
            return None
        coords = stimulus.get("coordinates", [0, 0])
        quadrant = self._coords_to_quadrant(coords)
        observation = {
            "quadrant": quadrant,
            "coords": coords,
            "velocity": stimulus.get("velocity", 0.0),
            "timestamp": time.time()
        }
        self.sequence_buffer.append(observation)
        if len(self.sequence_buffer) >= 3:
            pattern_key = self._serialize_pattern(list(self.sequence_buffer))
            self._update_conjunction_frequency(pattern_key)
        return observation

    def predict_next(self):
        if len(self.sequence_buffer) < 3:
            return None
        current_pattern = self._serialize_pattern(list(self.sequence_buffer)[-3:])
        cached = getattr(self.vault, "posteriori_cache", {}).get(f"habit_{current_pattern}") if self.vault else None
        if cached:
            return {
                "prediction_type": "QUADRANT_TRANSITION",
                "target": cached.get("predicted_next"),
                "confidence": cached.get("frequency", 0.0),
                "hume_vivacity": min(cached.get("frequency", 0) * 1.2, 1.0)
            }
        return {"prediction_type": "UNSURE", "confidence": 0.3, "hume_vivacity": 0.4}

    def _coords_to_quadrant(self, coords):
        x, y = coords[0], coords[1]
        grid_x = 1920 / 2
        grid_y = 1080 / 2
        col = 0 if x < grid_x else 1
        row = 0 if y < grid_y else 1
        return ["NW", "NE", "SW", "SE"][row * 2 + col]

    def _serialize_pattern(self, sequence):
        return "_".join([s["quadrant"] for s in sequence])

    def _update_conjunction_frequency(self, pattern_key):
        if pattern_key not in self.pattern_cache:
            self.pattern_cache[pattern_key] = {"count": 0}
        self.pattern_cache[pattern_key]["count"] += 1
        if self.vault:
            self.vault.crystallize(f"habit_{pattern_key}", {
                "pattern": pattern_key,
                "frequency": min(self.pattern_cache[pattern_key]["count"] / 10.0, 1.0),
                "predicted_next": self._extrapolate_next_quadrant(pattern_key),
                "temporal_decay": 0.95
            })

    def _extrapolate_next_quadrant(self, pattern_key):
        parts = pattern_key.split("_")
        return parts[-1] if len(parts) >= 2 else "UNKNOWN"

    def get_quadrant_heat(self, quadrant_code):
        heat = 0
        for pattern, data in self.pattern_cache.items():
            if quadrant_code in pattern:
                heat += data.get("count", 0)
        return min(heat / 100.0, 1.0)


class IntuitiveRecognizer:
    """Spinozan necessity recognizer"""
    
    def __init__(self, hlsf_engine):
        self.hlsf = hlsf_engine
        self.symmetry_threshold = 0.9
        self.density_threshold = 50

    def check_necessity(self, stimulus, current_node):
        field_density = len(self.hlsf.field_map) if self.hlsf and hasattr(self.hlsf, 'field_map') else 0
        if field_density > self.density_threshold:
            symmetry_score = self._calculate_bilateral_symmetry()
            if symmetry_score > self.symmetry_threshold:
                necessity_vector = self._calculate_substance_vector(current_node)
                return {
                    "jump_triggered": True,
                    "necessity_vector": necessity_vector,
                    "substance_unity_score": symmetry_score,
                    "bypass_steps": field_density // 10,
                    "spinozan_certainty": 0.98,
                    "field_density": field_density
                }
        return {
            "jump_triggered": False,
            "field_density": field_density,
            "spinozan_certainty": 0.0,
            "substance_unity_score": self._calculate_bilateral_symmetry()
        }

    def _calculate_bilateral_symmetry(self):
        if not self.hlsf or not hasattr(self.hlsf, 'field_map') or not self.hlsf.field_map:
            return 0.0
        nodes = list(self.hlsf.field_map.values())
        if len(nodes) < 2:
            return 0.0
        mirror_count = 0
        coords_list = [n.coordinates for n in nodes]
        for i, c1 in enumerate(coords_list):
            for c2 in coords_list[i + 1:]:
                if len(c1) >= 2 and len(c2) >= 2:
                    if abs(c1[0] + c2[0]) < 0.2 and abs(c1[1] - c2[1]) < 0.2:
                        mirror_count += 1
        total_pairs = len(nodes) * (len(nodes) - 1) / 2
        return mirror_count / total_pairs if total_pairs > 0 else 0.0

    def _calculate_substance_vector(self, current_node):
        if not self.hlsf or not hasattr(self.hlsf, 'field_map') or not self.hlsf.field_map:
            return (0.0, 0.0)
        centroid = [0.0] * min(self.hlsf.dimension, 18)
        for node in self.hlsf.field_map.values():
            for i in range(len(centroid)):
                if i < len(node.coordinates):
                    centroid[i] += node.coordinates[i]
        count = len(self.hlsf.field_map)
        centroid = [c / count for c in centroid]
        return (centroid[0], centroid[1])


class ProprioceptionSystem:
    """Tracks Orb's physical state"""
    
    def __init__(self, start_pos=[960, 540]):
        self.position = list(start_pos)
        self.target_safe_distance = 250.0
        self.min_safe_distance = 150.0
        self.velocity = [0.0, 0.0]
        self.last_update = time.time()

    def update_physics(self, current_pos, dt):
        dx = current_pos[0] - self.position[0]
        dy = current_pos[1] - self.position[1]
        self.velocity = [dx/dt if dt > 0 else 0, dy/dt if dt > 0 else 0]
        self.position = list(current_pos)
        self.last_update = time.time()

    def calculate_navigation_vector(self, cursor_pos, habit_heatmap, gravity_density):
        dx = cursor_pos[0] - self.position[0]
        dy = cursor_pos[1] - self.position[1]
        dist = (dx**2 + dy**2)**0.5
        
        if dist == 0:
            return [0, 0]

        force_mag = 0.0
        if dist < self.min_safe_distance:
            force_mag = -1.0 * (self.min_safe_distance - dist) / self.min_safe_distance
        elif dist > self.target_safe_distance:
            force_mag = 0.5 * (dist - self.target_safe_distance) / 1000.0
        
        nx, ny = dx/dist, dy/dist
        nav_vector = [nx * force_mag, ny * force_mag]

        if habit_heatmap and habit_heatmap > 0.5:
            import random
            nav_vector[0] += (random.random() - 0.5) * habit_heatmap
            nav_vector[1] += (random.random() - 0.5) * habit_heatmap
        
        if gravity_density > 0.0:
            nav_vector[0] -= nx * gravity_density * 0.5
            nav_vector[1] -= ny * gravity_density * 0.5

        return nav_vector


class CrossDomainPredicate:
    """Emergent thought-object"""
    
    def __init__(self, epistemic, spatial, logic, synthesis_confidence):
        self.epistemic_traces = epistemic
        self.hlsf_node = spatial
        self.logic_validity = logic
        self.confidence = synthesis_confidence
        self.timestamp = time.time()
        self.gravity_stats = None
        self.navigation_vector = None
        self.ucm_envelope = None
        self.cali_reflection = None
        self.final_verdict = None
        self.final_verdict_source = None

    def pulse(self):
        mode = self.logic_validity.get("active_mode") or "GUARD"
        result = {
            "glow_intensity": self.confidence,
            "cognitive_mode": mode,
            "spatial_coordinate": self.hlsf_node,
            "epistemic_alignment": self._calculate_axiomatic_alignment(),
            "deterministic": self.confidence > 0.95,
            "predictive_intent": self.logic_validity.get("inductive_prediction", {}),
            "jump_vector": self.logic_validity.get("necessity_vector", []),
        }
        if self.navigation_vector:
            result["navigation_vector"] = self.navigation_vector
        if self.final_verdict:
            result["final_verdict"] = self.final_verdict
            result["final_verdict_source"] = self.final_verdict_source
        return result

    def internal_state(self):
        return {
            "ucm_envelope": self.ucm_envelope,
            "cali_reflection": self.cali_reflection,
        }

    def _calculate_axiomatic_alignment(self):
        if not self.epistemic_traces:
            return 0.0
        confidences = [trace.get("confidence", 0.5) for trace in self.epistemic_traces.values()]
        return sum(confidences) / len(confidences)


# =============================================================================
# MAIN CONTROLLER
# =============================================================================

class SF_ORB_Controller:
    """Canonical Triple Triple Controller"""
    
    def __init__(self):
        print("Initializing SF-ORB Sovereign Logic...", file=sys.stderr)
        
        self.engine = hlsf_singleton if HLSF_AVAILABLE else None
        self.tribunal = FourMindTribunal(skg_path="core_4_minds") if TRIBUNAL_AVAILABLE else None
        self.vaults = VaultManager() if VAULT_AVAILABLE else None
        
        self.habit_tracker = HabitTracker(self.vaults)
        self.intuitive_recognizer = IntuitiveRecognizer(self.engine)
        self.gravity_bridge = EpistemicGravityBridge()
        self.proprioception = ProprioceptionSystem()
        self.bayes = BayesianEngine(alpha=1.5, beta=1.0) if BayesianEngine else None
        self.music = MusicController(permission_gate=self) if MusicController else None
        
        self._initialize_bayesian_priors()
        print("✓ Triple Triple Architecture Online", file=sys.stderr)

    def _initialize_bayesian_priors(self):
        if not self.bayes:
            return
        seed_priors = {
            "habit_continues": (0.6, 1.2),
            "jump_necessary": (0.3, 0.8),
            "guard_sufficient": (0.7, 1.5),
        }
        for hyp, (prob, strength) in seed_priors.items():
            self.bayes.set_prior(hyp, prob, evidence_strength=strength)

    def cognitively_emerge(self, stimulus):
        start_time = time.time()

        if not self._check_sovereignty(stimulus):
            return None

        if self.habit_tracker:
            self.habit_tracker.record_observation(stimulus)
        
        gravity_stats = self.gravity_bridge.process_stimulus(stimulus)
        
        orb_pos = stimulus.get("orb_coordinates", self.proprioception.position)
        self.proprioception.update_physics(orb_pos, 0.1)
        
        cursor_pos = stimulus.get("coordinates", [0, 0])
        gravity_density = gravity_stats.get("renewal_pressure", 0.0)
        
        current_orb_quad = self.habit_tracker._coords_to_quadrant(self.proprioception.position) if self.habit_tracker else "NW"
        habit_heat = self.habit_tracker.get_quadrant_heat(current_orb_quad) if self.habit_tracker else 0.0
        
        nav_vector = self.proprioception.calculate_navigation_vector(cursor_pos, habit_heat, gravity_density)

        node = self.engine.map_adjacency(stimulus) if self.engine else None

        intuition = self.intuitive_recognizer.check_necessity(stimulus, node) if self.intuitive_recognizer else {"jump_triggered": False}
        inductive = None if intuition.get("jump_triggered") else (self.habit_tracker.predict_next() if self.habit_tracker else None)

        shadows = self.tribunal.generate_epistemic_shadow(stimulus) if self.tribunal else {}
        bayes_shadows = self._update_bayesian_shadows(shadows)

        logic_state = self._synthesize_logic_triad(inductive, intuition, bayes_shadows)

        confidence = 0.85  # Simplified
        spatial_coord = {"node_id": "NODE_0", "coordinates": [0, 0]} if not node else {
            "node_id": f"NODE_{node.n}_{node.k}",
            "recursion_depth": node.k,
            "coordinates": node.coordinates,
        }

        thought = CrossDomainPredicate(
            epistemic=shadows,
            spatial=spatial_coord,
            logic=logic_state,
            synthesis_confidence=confidence
        )
        thought.gravity_stats = gravity_stats
        thought.navigation_vector = nav_vector

        elapsed = (time.time() - start_time) * 1000
        mode = logic_state.get("active_mode", "GUARD")
        # print(f"🧠 [{mode}] {elapsed:.1f}ms", file=sys.stderr)

        return thought

    def _check_sovereignty(self, stimulus):
        if stimulus.get("meta", {}).get("test_mode") is True:
            return True
        if stimulus.get("type") == "surveillance_probe":
            print("⛔ SOVEREIGNTY VIOLATION", file=sys.stderr)
            return False
        return True

    def process_cochlear_signals(self, cochlear_data: dict):
        """
        Pre-cognitive salience activation: Project ACP signals into HLSF field.
        Injects structured acoustic energy for sensory reactivity.
        """
        if not self.engine:
            return {"error": "HLSF engine not available"}
        
        try:
            # Project signals into HLSF field
            audio_nodes = self.engine.project_cochlear_signals(cochlear_data)
            
            # Generate immediate salience response
            stimulus = {
                "type": "cochlear_signal",
                "audio_nodes": len(audio_nodes),
                "energy_profile": cochlear_data.get("cochlear_signals", {}).get("energy_profile", []),
                "temporal_length": cochlear_data.get("cochlear_signals", {}).get("temporal_length", 0),
                "coordinates": [0, 0],  # Default position
                "velocity": 0.0,
                "intent": "audio_processing",
                "meta": {"pre_cognitive": True}
            }
            
            # Quick salience activation for audio
            thought = self.cognitively_emerge(stimulus)
            
            return {
                "success": True,
                "audio_nodes_created": len(audio_nodes),
                "salience_response": build_pulse(thought) if thought else {},
                "field_density": len(self.engine.field_map)
            }
        except Exception as e:
            return {"error": str(e)}

    def _synthesize_logic_triad(self, inductive, intuitive, bayes_shadows):
        state = {"field_density": 0, "active_mode": "GUARD"}
        
        if intuitive.get("jump_triggered"):
            state.update({
                "intuitive_jump_triggered": True,
                "necessity_vector": intuitive.get("necessity_vector"),
                "spinozan_certainty": intuitive.get("spinozan_certainty"),
                "active_mode": "INTUITION-JUMP"
            })
            return state
            
        if inductive:
            confidence = inductive.get("confidence", 0)
            state.update({
                "inductive_prediction": inductive,
                "hume_vivacity": inductive.get("hume_vivacity", 0),
                "custom_habit_active": confidence > 0.35,
                "active_mode": "HABIT" if confidence > 0.35 else "GUARD-HABIT"
            })
        
        return state

    def _update_bayesian_shadows(self, shadows):
        return {}
    
    async def request(self, permission_type, data):
        """Async permission request proxy for music controller"""
        # In this shell, we auto-grant or handle via IPC
        return True


# =============================================================================
# IPC MAIN LOOP
# =============================================================================

def build_pulse(thought):
    """Convert thought to pulse format"""
    if not thought:
        return {}
    
    pulse = thought.pulse()
    logic = thought.logic_validity or {}
    
    pulse["bayes"] = {
        "guard": logic.get("bayes_guard_prob"),
        "habit": logic.get("bayes_habit_prob"),
        "jump": logic.get("bayes_jump_prob"),
    }
    
    if thought.gravity_stats:
        pulse["gravity_stats"] = thought.gravity_stats
    
    return pulse


async def main_async():
    """Main IPC loop for Electron (Async)"""
    # Fix Windows unicode
    if sys.platform == "win32":
        import io
        try:
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
            sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
        except:
            pass

    print("Starting SF-ORB Controller...", file=sys.stderr)
    controller = SF_ORB_Controller()
    
    # Ready signal
    print(json.dumps({"type": "ready", "status": "active"}), flush=True)

    # Robust async stdin for Windows/Linux
    input_queue = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def read_stdin():
        while True:
            try:
                line = sys.stdin.readline()
                if not line:
                    break
                loop.call_soon_threadsafe(input_queue.put_nowait, line)
            except:
                break

    input_thread = threading.Thread(target=read_stdin, daemon=True)
    input_thread.start()

    while True:
        line = await input_queue.get()
        if not line:
            break
            
        try:
            msg = json.loads(line.strip())
        except Exception as e:
            print(json.dumps({"type": "error", "message": f"JSON error: {str(e)}"}), flush=True)
            continue

        msg_type = msg.get("type")

        if msg_type == "shutdown":
            print(json.dumps({"type": "shutdown_ack"}), flush=True)
            break

        elif msg_type in ("cursor_move", "cursor_movement"):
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
            
            thought = controller.cognitively_emerge(stimulus)
            if thought:
                pulse = build_pulse(thought)
                print(json.dumps({"type": "cognitive_pulse", "data": pulse}), flush=True)

        elif msg_type == "get_status":
            status = {
                "running": True,
                "controller_status": "active",
                "components": {
                    "gravity_field": {"active": controller.gravity_bridge.active},
                    "hlsf_geometry": {"active": HLSF_AVAILABLE},
                    "bayesian_engine": {"active": bool(controller.bayes)},
                    "core_4_minds": TRIBUNAL_AVAILABLE,
                    "music_integration": {"active": bool(controller.music)}
                }
            }
            print(json.dumps({"type": "status_response", "data": status}), flush=True)

        elif msg_type in ("query", "text_query", "tribunal_query"):
            text = msg.get("text", msg.get("content", ""))
            
            if msg_type == "tribunal_query" and controller.tribunal:
                result = controller.tribunal.deliberate(text, msg.get("context", {}))
                print(json.dumps({"type": "tribunal_response", "data": result}), flush=True)
            else:
                stimulus = {
                    "type": "text_query",
                    "content": text,
                    "coordinates": [0, 0],
                    "velocity": 0.0,
                    "meta": {"test_mode": True}
                }
                result = controller.cognitively_emerge(stimulus)
                print(json.dumps({
                    "type": "query_result",
                    "data": {"echo": text, "cognitive_result": build_pulse(result)}
                }), flush=True)

        elif msg_type == "music_play":
            if controller.music:
                service = msg.get("service", "youtube")
                query = msg.get("query")
                result = await controller.music.play(service, query)
                print(json.dumps({"type": "music_status", "data": result}), flush=True)
            else:
                print(json.dumps({"type": "error", "message": "Music controller not available"}), flush=True)
            
        elif msg_type == "music_pause":
            if controller.music:
                service = msg.get("service", "youtube")
                result = controller.music.pause(service)
                print(json.dumps({"type": "music_status", "data": result}), flush=True)
            else:
                print(json.dumps({"type": "error", "message": "Music controller not available"}), flush=True)

        elif msg_type == "apply_config":
            # Config application logic
            print(json.dumps({"type": "config_applied"}), flush=True)

        else:
            print(json.dumps({"type": "error", "message": f"Unknown type: {msg_type}"}), flush=True)


if __name__ == "__main__":
    try:
        asyncio.run(main_async())
    except KeyboardInterrupt:
        pass
