#!/usr/bin/env python3
"""Real-time audio salience test: clap / silence / clap"""

import time
import numpy as np
import sounddevice as sd
from scipy.io.wavfile import write
from pathlib import Path
import sys

# Add project paths
PROJECT_ROOT = Path(__file__).parent.parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT / "electron" / "src"))
sys.path.insert(0, str(PROJECT_ROOT / "SF-ORB"))

from python.cochlear_bridge import CochlearBridge
from SF_ORB.hlsf_geometry.engine import HLSFEngine

class AudioSalienceTester:
    def __init__(self):
        self.cochlear_bridge = CochlearBridge()
        self.hlsf_engine = HLSFEngine(dimension=18)
        self.sample_rate = 44100
        self.duration = 0.5  # 500ms windows
        self.clap_threshold = 0.3  # Energy threshold for clap detection
        self.silence_threshold = 0.05  # Energy threshold for silence
        
    def record_audio_window(self):
        """Record a short audio window"""
        print("Recording audio window...")
        audio_data = sd.rec(int(self.sample_rate * self.duration), 
                          samplerate=self.sample_rate, channels=1)
        sd.wait()
        return audio_data.flatten()
    
    def calculate_energy(self, audio_data):
        """Calculate RMS energy of audio signal"""
        return np.sqrt(np.mean(audio_data**2))
    
    def test_clap_silence_clap(self):
        """Test sequence: clap / silence / clap"""
        print("🎤 Starting real-time audio salience test...")
        print("Instructions: Clap once, wait for silence, clap again")
        print("-" * 50)
        
        # Phase 1: Wait for first clap
        print("Phase 1: Waiting for first clap...")
        clap1_detected = False
        start_time = time.time()
        
        while not clap1_detected and (time.time() - start_time) < 10:  # 10 second timeout
            audio = self.record_audio_window()
            energy = self.calculate_energy(audio)
            print(".3f")
            
            if energy > self.clap_threshold:
                print("👏 CLAP DETECTED!")
                clap1_detected = True
                
                # Process through cochlear bridge
                try:
                    # Save audio to temp file for processing
                    import tempfile
                    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                        write(temp_file.name, self.sample_rate, (audio * 32767).astype(np.int16))
                        temp_path = temp_file.name
                    
                    cochlear_data = self.cochlear_bridge.get_cochlear_signals(audio_path=temp_path)
                    print(f"Cochlear signals: {len(cochlear_data.get('cochlear_signals', {}).get('energy_profile', []))} bands")
                    
                    # Project into HLSF
                    nodes = self.hlsf_engine.project_cochlear_signals(cochlear_data)
                    print(f"Created {len(nodes)} HLSF nodes")
                    print(f"Field density: {len(self.hlsf_engine.field_map)}")
                    
                    # Check for salience activation
                    total_load = sum(node.cognitive_load for node in self.hlsf_engine.field_map.values())
                    print(".2f")
                    
                    if total_load > 1.0:
                        print("✅ Pre-cognitive salience ACTIVATED")
                    else:
                        print("⚠️  Low salience response")
                        
                except Exception as e:
                    print(f"❌ Error processing clap: {e}")
                    return False
        
        if not clap1_detected:
            print("❌ Timeout: No clap detected in 10 seconds")
            return False
            
        # Phase 2: Wait for silence (decay)
        print("\nPhase 2: Waiting for silence and field decay...")
        silence_detected = False
        decay_start = time.time()
        
        while not silence_detected and (time.time() - decay_start) < 5:  # 5 second silence window
            audio = self.record_audio_window()
            energy = self.calculate_energy(audio)
            print(".3f")
            
            if energy < self.silence_threshold:
                silence_detected = True
                print("🔇 SILENCE DETECTED")
                
                # Check field decay
                total_load = sum(node.cognitive_load for node in self.hlsf_engine.field_map.values())
                print(".2f")
                
                if total_load < 0.5:  # Should decay significantly
                    print("✅ Field decay working - salience reduced")
                else:
                    print("⚠️  Field not decaying properly")
        
        if not silence_detected:
            print("❌ No silence detected - field may be saturated")
            return False
            
        # Phase 3: Wait for second clap
        print("\nPhase 3: Waiting for second clap...")
        clap2_detected = False
        start_time = time.time()
        
        while not clap2_detected and (time.time() - start_time) < 10:
            audio = self.record_audio_window()
            energy = self.calculate_energy(audio)
            print(".3f")
            
            if energy > self.clap_threshold:
                print("👏 SECOND CLAP DETECTED!")
                clap2_detected = True
                
                # Process second clap
                try:
                    # Save audio to temp file for processing
                    import tempfile
                    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                        write(temp_file.name, self.sample_rate, (audio * 32767).astype(np.int16))
                        temp_path = temp_file.name
                    
                    cochlear_data = self.cochlear_bridge.get_cochlear_signals(audio_path=temp_path)
                    nodes = self.hlsf_engine.project_cochlear_signals(cochlear_data)
                    print(f"Second clap: {len(nodes)} new nodes")
                    
                    total_load = sum(node.cognitive_load for node in self.hlsf_engine.field_map.values())
                    print(".2f")
                    
                    if total_load > 1.0:
                        print("✅ Pre-cognitive salience REACTIVATED")
                        print("🎉 Test PASSED: clap / silence / clap sequence successful")
                        return True
                    else:
                        print("⚠️  Weak second response")
                        
                except Exception as e:
                    print(f"❌ Error processing second clap: {e}")
                    return False
        
        if not clap2_detected:
            print("❌ Timeout: No second clap detected")
            return False
            
        return False

def main():
    tester = AudioSalienceTester()
    success = tester.test_clap_silence_clap()
    
    if success:
        print("\n🎯 Real-time audio salience test: PASSED")
        print("Pre-cognitive sensory layer is working correctly")
    else:
        print("\n❌ Real-time audio salience test: FAILED")
        print("Check audio setup and field decay implementation")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())