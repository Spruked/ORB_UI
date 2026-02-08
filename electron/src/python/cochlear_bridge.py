"""
Bridge to Adaptive Cochlear Processor 1.0
Handles audio input (STT) and output (TTS)
"""

import sys
import json
import tempfile
import threading
from pathlib import Path
from typing import Optional, Dict


class CochlearBridge:
    """
    Wrapper around ACP 1.0 for Orb-UI integration.
    """
    
    def __init__(self):
        self.acp = None
        self.pom = None
        self.voice_enabled = False
        self._init_acp()
    
    def _init_acp(self):
        """Lazy load ACP to handle import errors gracefully"""
        try:
            # Add ACP to path
            # Current file: ORB-UI/electron/src/python/cochlear_bridge.py
            # parent: ORB-UI/electron/src/python
            # .parent.parent.parent.parent: ORB-UI/
            # Current file: ORB-UI/electron/src/python/cochlear_bridge.py
            # parent: ORB-UI/electron/src/python
            # .parent.parent.parent.parent: ORB-UI/
            acp_path = Path(__file__).parent.parent.parent.parent / "Adaptive_Cochlear_Processor_1.0" / "acp_1_0"
            if str(acp_path) not in sys.path:
                sys.path.insert(0, str(acp_path))
            
            # These imports depend on the ACP 1.0 repo structure
            try:
                from acp.core import AdaptiveCochlearProcessor
                from acp.voice import ACPSynthesisEngine
                
                self.acp = AdaptiveCochlearProcessor()
                self.pom = ACPSynthesisEngine()  # Placeholder, will raise NotImplemented
                self.voice_enabled = True
                print("✓ Cochlear Processor online", file=sys.stderr)
            except ImportError as ie:
                print(f"⚠️ Cochlear Processor imports failed: {ie}", file=sys.stderr)
                self.voice_enabled = False
            
        except Exception as e:
            print(f"⚠️ Cochlear Processor not available: {e}", file=sys.stderr)
            self.voice_enabled = False
    
    def transcribe_audio(self, audio_path: str) -> Dict:
        """
        STT: Audio file -> Text (legacy, for compatibility)
        """
        if not self.voice_enabled:
            return {"error": "Cochlear Processor not available"}
        
        try:
            result = self.acp.hear(audio_path)
            return {
                "success": True,
                "transcription": result.get("transcript", ""),
                "confidence": result.get("confidence", 0.0),
                "corrections": result.get("corrections", []),
                "perceptual_report": result.get("perceptual_report", {})
            }
        except Exception as e:
            return {"error": str(e)}
    
    def get_cochlear_signals(self, audio_data=None, sample_rate=None, audio_path: str = None) -> Dict:
        """
        Pre-cognitive salience: Audio -> Frequency-energy map for HLSF
        Provides structured acoustic energy injection prior to symbolic parsing.
        Accepts either raw audio data or file path.
        """
        if not self.voice_enabled:
            return {"error": "Cochlear Processor not available"}
        
        try:
            import librosa
            import numpy as np
            
            # Load audio from file or use provided data
            if audio_path:
                audio, sr = librosa.load(audio_path, sr=16000)
            elif audio_data is not None and sample_rate:
                audio = np.array(audio_data, dtype=np.float32)
                sr = sample_rate
                # Resample if needed
                if sr != 16000:
                    audio = librosa.resample(audio, orig_sr=sr, target_sr=16000)
                    sr = 16000
            else:
                return {"error": "Must provide either audio_path or audio_data with sample_rate"}
            
            # Compute mel spectrogram (frequency-energy map)
            mel_spec = librosa.feature.melspectrogram(y=audio, sr=sr, n_mels=32, fmax=8000)
            mel_spec_db = librosa.power_to_db(mel_spec, ref=np.max)
            
            # Normalize to 0-1 range for HLSF compatibility
            mel_normalized = (mel_spec_db - mel_spec_db.min()) / (mel_spec_db.max() - mel_spec_db.min() + 1e-8)
            
            # Extract key features for HLSF projection
            energy_profile = np.mean(mel_normalized, axis=1)  # Average energy per frequency band
            peak_frequencies = np.argmax(mel_normalized, axis=0)  # Dominant frequencies over time
            
            # Create HLSF-ready "cochlear return"
            cochlear_return = {
                "frequency_energy_map": mel_normalized.tolist(),
                "energy_profile": energy_profile.tolist(),
                "peak_frequencies": peak_frequencies.tolist(),
                "temporal_length": len(peak_frequencies),
                "sample_rate": sr,
                "n_mels": 32
            }
            
            # Optional: Get perceptual report from ACP
            try:
                if audio_path:  # Only call ACP.hear if we have a file path
                    perceptual_result = self.acp.hear(audio_path)
                    cochlear_return["perceptual_report"] = perceptual_result.get("perceptual_report", {})
            except:
                pass
            
            return {
                "success": True,
                "cochlear_signals": cochlear_return,
                "raw_transcript": perceptual_result.get("transcript", "") if 'perceptual_result' in locals() else ""
            }
        except Exception as e:
            return {"error": str(e)}
    
    def synthesize_speech(self, text: str, voice_profile: str = "default") -> Dict:
        """
        TTS: Text -> Audio file
        """
        if not self.voice_enabled:
            return {"error": "Phonatory Output Module not available"}
        
        try:
            # Use Coqui TTS directly since ACP voice is placeholder
            from TTS.api import TTS
            import tempfile
            
            # Initialize TTS (this might be slow first time)
            if not hasattr(self, '_tts'):
                self._tts = TTS("tts_models/en/ljspeech/tacotron2-DDC_ph")
            
            # Generate audio
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
                output_path = tmp.name
            
            self._tts.tts_to_file(text=text, file_path=output_path)
            
            return {
                "success": True,
                "audio_path": output_path,
                "duration": 0  # Could calculate
            }
        except Exception as e:
            return {"error": str(e)}
    
    def speak(self, text: str, voice_profile: str = "default") -> Dict:
        """
        TTS + Playback: Text -> Audio -> Speakers
        """
        result = self.synthesize_speech(text, voice_profile)
        if not result.get("success"):
            return result
        
        try:
            # Simple playback using sounddevice or similar
            import soundfile as sf
            import sounddevice as sd
            
            data, samplerate = sf.read(result["audio_path"])
            sd.play(data, samplerate)
            sd.wait()  # Wait for playback to finish
            
            return {
                "success": True,
                "spoken": text,
                "voice": voice_profile
            }
        except Exception as e:
            return {"error": str(e)}
    
    def listen_and_transcribe(self, duration: int = 5) -> Dict:
        """
        Record from microphone -> Transcribe
        """
        if not self.voice_enabled:
            return {"error": "Cochlear Processor not available"}
        
        try:
            import soundfile as sf
            import sounddevice as sd
            import numpy as np
            import tempfile
            
            # Record audio
            samplerate = 16000
            recording = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='float32')
            sd.wait()
            
            # Save to temp file
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
                audio_path = tmp.name
            sf.write(audio_path, recording, samplerate)
            
            # Transcribe
            return self.transcribe_audio(audio_path)
            
        except Exception as e:
            return {"error": str(e)}
    
    def get_voice_profiles(self) -> Dict:
        """Get available TTS voice profiles"""
        if not self.voice_enabled:
            return {"profiles": ["default"]}
        
        try:
            return {
                "profiles": self.pom.list_voice_profiles(),
                "active": self.pom.get_active_profile()
            }
        except:
            return {"profiles": ["default"]}
