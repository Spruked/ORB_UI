#!/usr/bin/env python3
"""Sentinel Shell bridge for SF-ORB.

Runs the SF-ORB controller in a lightweight stdin/stdout message loop so the
Electron layer can receive cognitive pulses and issue queries.
"""
import json
import sys
import time
import threading
from pathlib import Path

# Fix Windows unicode stdout issues
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).parent.parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

# Add SF-ORB to path for core logic
SF_ORB_PATH = PROJECT_ROOT / "SF-ORB"
if SF_ORB_PATH.exists():
    sys.path.insert(0, str(SF_ORB_PATH))
    print(f"Added SF-ORB to path: {SF_ORB_PATH}", file=sys.stderr)

from orb_controller import SF_ORB_Controller  # noqa: E402
from music_controller import MusicController
import asyncio

class OrbSentinelShell:
    def __init__(self, project_root):
        self.controller = SF_ORB_Controller()
        self.music = MusicController(permission_gate=self)
        self.running = False
        self.last_cursor_pos = (0, 0)
        self.last_orb_pos = (960, 540)
        self.last_time = time.time()

    def start(self):
        self.running = True
        self.cognitive_thread = threading.Thread(target=self._cognitive_loop)
        self.cognitive_thread.daemon = True
        self.cognitive_thread.start()

    def stop(self):
        self.running = False
        if hasattr(self, "cognitive_thread"):
            self.cognitive_thread.join(timeout=1)

    def process_cursor_movement(self, x, y, orb_x=None, orb_y=None):
        current_time = time.time()
        dx = x - self.last_cursor_pos[0]
        dy = y - self.last_cursor_pos[1]
        dt = current_time - self.last_time
        velocity = ((dx**2 + dy**2) ** 0.5) / max(dt, 0.001) if dt > 0 else 0

        self.last_cursor_pos = (x, y)
        self.last_time = current_time

        if orb_x is not None and orb_y is not None:
            self.last_orb_pos = (orb_x, orb_y)

        stimulus = {
            "type": "cursor_movement",
            "coordinates": [x, y],
            "orb_coordinates": [self.last_orb_pos[0], self.last_orb_pos[1]],
            "velocity": min(velocity, 50.0),
            "intent": "navigation",
        }

        thought = self.controller.cognitively_emerge(stimulus)
        if thought:
            pulse = self._build_pulse(thought)
            response = {"type": "cognitive_pulse", "data": pulse}
            print(json.dumps(response), flush=True)
            return pulse
        return None

    def _build_pulse(self, thought):
        if hasattr(thought, "pulse"):
            pulse = thought.pulse()
        else:
            pulse = thought if isinstance(thought, dict) else {}

        logic = getattr(thought, "logic_validity", {}) or {}
        gravity_stats = getattr(thought, "gravity_stats", None)
        internal_state = thought.internal_state() if hasattr(thought, "internal_state") else {}

        if isinstance(logic, dict):
            pulse["bayes"] = {
                "guard": logic.get("bayes_guard_prob"),
                "habit": logic.get("bayes_habit_prob"),
                "jump": logic.get("bayes_jump_prob"),
                "epistemic": logic.get("epistemic_bayes"),
            }

        if gravity_stats:
            pulse["gravity_stats"] = gravity_stats

        ucm = (internal_state or {}).get("ucm_envelope", {}) or {}
        core_4 = ucm.get("core_4", {}) if isinstance(ucm, dict) else {}
        if core_4:
            pulse["core_4"] = {
                "caleon": core_4.get("caleon", {}).get("confidence"),
                "kaygee": core_4.get("kaygee", {}).get("confidence"),
                "cali_x_one": core_4.get("cali_x_one", {}).get("confidence"),
                "ecm": (core_4.get("ecm", {}) or {}).get("convergence_weights"),
            }

        return pulse

    def _cognitive_loop(self):
        while self.running:
            time.sleep(0.1)

    def get_status(self):
        components = {}
        if self.controller:
            components = {
                "gravity_field": {
                    "active": bool(getattr(self.controller.gravity_bridge, "active", False)),
                    "dim": getattr(self.controller.gravity_bridge, "dim", None),
                },
                "hlsf_geometry": {
                    "active": True,
                    "field_nodes": len(getattr(self.controller.engine, "field_map", {}) or {}),
                    "max_density": getattr(self.controller.engine, "max_field_density", None),
                },
                "bayesian_engine": {
                    "active": True,
                    "priors": list(getattr(self.controller.bayes, "priors", {}).keys()),
                },
                "core_4_minds": list(getattr(self.controller.tribunal, "minds", {}).keys()),
            }
        return {
            "running": self.running,
            "controller_status": "active" if self.controller else "inactive",
            "components": components,
        }


__all__ = ["OrbSentinelShell"]


def _main() -> None:
    """Run Orb and respond to simple IPC messages over stdin/stdout (JSON lines)."""
    orb = OrbSentinelShell(PROJECT_ROOT)
    orb.start()

    print(json.dumps({"type": "ready"}), flush=True)

    for line in sys.stdin:
        try:
            msg = json.loads(line.strip())
        except Exception:
            continue

        msg_type = msg.get("type")

        if msg_type == "shutdown":
            orb.stop()
            print(json.dumps({"type": "shutdown_ack"}), flush=True)
            break

        elif msg_type == "cursor_move":
            x = msg.get("x", 0)
            y = msg.get("y", 0)
            orb_x = msg.get("orb_x")
            orb_y = msg.get("orb_y")
            orb.process_cursor_movement(x, y, orb_x=orb_x, orb_y=orb_y)

        elif msg_type == "get_status":
            status = orb.get_status()
            response = {"type": "status_response", "data": status}
            print(json.dumps(response), flush=True)

        elif msg_type == "music_play":
            service = msg.get("service", "youtube")
            query = msg.get("query")
            loop = asyncio.get_event_loop()
            result = loop.run_until_complete(orb.music.play(service, query))
            print(json.dumps({"type": "music_status", "data": result}), flush=True)

        elif msg_type == "query" or msg_type == "tribunal_query":
            text = msg.get("text", "") or msg.get("query", "")
            context = msg.get("context", {})
            stimulus = {
                "type": "text_query",
                "content": text,
                "context": context,
                "coordinates": [0, 0],
                "velocity": 0.0,
            }
            # Route to Core-4 specifically if it's a tribunal_query
            if msg_type == "tribunal_query":
                result = orb.controller.tribunal.deliberate(text, context)
                response = {
                    "type": "tribunal_response",
                    "data": result,
                    "state": orb.get_status()
                }
            else:
                result = orb.controller.cognitively_emerge(stimulus)
                response = {
                    "type": "query_result",
                    "data": {
                        "echo": text,
                        "cognitive_result": orb._build_pulse(result),
                        "state": orb.get_status(),
                    },
                }
            print(json.dumps(response), flush=True)

        elif msg_type == "hlsf_map":
            stimulus = msg.get('stimulus', {})
            orb.controller.engine.map_stimulus(stimulus)
            response = {
                "type": "hlsf_state",
                "state": orb.controller.engine.render_state()
            }
            print(json.dumps(response), flush=True)

        elif msg_type == "vault_store":
            data = msg.get('data', {})
            vault_id = orb.controller.vault.store(data)
            response = {
                "type": "vault_receipt",
                "id": vault_id
            }
            print(json.dumps(response), flush=True)


if __name__ == "__main__":
    _main()
