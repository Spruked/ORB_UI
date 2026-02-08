class VoiceRecognition {
  constructor() {
    this.recognition = null;
    this.wakeWord = 'caleon';
    this.isListening = false;
    this.isWakeWordMode = true;
    this.synth = window.speechSynthesis;
    
    this.init();
  }
  
  init() {
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      this.recognition = new SpeechRecognition();
      this.recognition.continuous = true;
      this.recognition.interimResults = true;
      this.recognition.lang = 'en-US';
      
      this.recognition.onresult = (event) => this.handleResult(event);
      this.recognition.onerror = (event) => this.handleError(event);
      this.recognition.onend = () => {
        if (this.isWakeWordMode) this.start();
      };
      
      console.log('Voice recognition ready');
    }
  }
  
  setWakeWord(word) {
    this.wakeWord = word.toLowerCase();
  }
  
  start() {
    if (this.recognition && !this.isListening) {
      this.recognition.start();
      this.isListening = true;
      document.getElementById('orb').classList.add('listening');
    }
  }
  
  handleResult(event) {
    const results = event.results;
    const lastResult = results[results.length - 1];
    const transcript = lastResult[0].transcript.toLowerCase().trim();
    
    if (lastResult.isFinal) {
      console.log('Heard:', transcript);
      
      if (this.isWakeWordMode && transcript.includes(this.wakeWord)) {
        this.handleWakeWord();
      } else if (!this.isWakeWordMode) {
        this.handleCommand(transcript);
      }
    }
  }
  
  handleWakeWord() {
    console.log('Wake word detected!');
    this.isWakeWordMode = false;
    this.speak('Yes? I am listening.');
    
    setTimeout(() => {
      this.isWakeWordMode = true;
    }, 5000);
  }
  
  handleCommand(command) {
    if (window.orbAPI) {
      window.orbAPI.sendToPython('voice-command', { command });
    }
  }
  
  speak(text) {
    if (this.synth) {
      const utterance = new SpeechSynthesisUtterance(text);
      const voices = this.synth.getVoices();
      const prefs = JSON.parse(localStorage.getItem('orbUserPrefs') || '{}');
      
      if (prefs.orbGender === 'male') {
        const maleVoice = voices.find(v => v.name.includes('Male') || v.name.includes('David'));
        if (maleVoice) utterance.voice = maleVoice;
        utterance.pitch = 0.9;
      } else {
        const femaleVoice = voices.find(v => v.name.includes('Female') || v.name.includes('Zira'));
        if (femaleVoice) utterance.voice = femaleVoice;
        utterance.pitch = 1.1;
      }
      
      this.synth.speak(utterance);
    }
  }
  
  handleError(event) {
    console.error('Voice error:', event.error);
  }
}