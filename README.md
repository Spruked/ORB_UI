# ORB-UI: Living Intelligence Desktop Companion

A sophisticated desktop AI companion featuring an interactive living ORB with advanced visual effects, mouse tracking, and integrated cognitive processing components.

## 🌟 Features

### Living ORB Interface
- **Interactive ORB**: Mouse-tracking companion that follows cursor movement
- **Math Symbol Animation**: Floating mathematical symbols (∫, ∂, ∑, ∞, π, E=mc²) appear randomly
- **Particle Effects**: Nebula core with orbital rings and orbiting particles
- **State-Based Animation**: Different visual states (idle, thinking, alert)
- **Particle Burst Farewell**: Satisfying explosion animation when closing

### Integrated Components
- **Adaptive Cochlear Processor 1.0**: Advanced audio processing capabilities
- **Epistemic Gravity Field**: Cognitive processing and knowledge representation
- **ORB Swarm Extension**: Multi-agent coordination system
- **SF-ORB Core**: Semantic field operations and reasoning
- **Visidata Integration**: Data visualization and analysis tools

### Technical Stack
- **Frontend**: React + Electron for cross-platform desktop app
- **Backend**: Python with FastAPI for cognitive processing
- **Audio**: Real-time audio processing and analysis
- **Visualization**: Advanced particle systems and mathematical visualizations

## 🚀 Quick Start

### Prerequisites
- Node.js 16+
- Python 3.8+
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone <your-new-repo-url>
   cd ORB-UI
   ```

2. **Setup Python environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   pip install -r requirements.txt
   ```

3. **Setup Electron app**
   ```bash
   cd electron
   npm install
   npm start
   ```

## 🏗️ Architecture

```
ORB-UI/
├── electron/              # Desktop application
│   ├── src/              # React frontend
│   ├── main/             # Electron main process
│   └── components/       # ORB interface components
├── Adaptive_Cochlear_Processor_1.0/  # Audio processing
├── Epistemic_Gravity_Field/          # Knowledge representation
├── ORB-Swarm_Extention/              # Multi-agent system
├── SF-ORB/                          # Core reasoning engine
└── visidata/                        # Data visualization
```

## 🎯 Usage

1. **Launch the ORB**: Run `npm start` in the electron directory
2. **Interact**: Move your mouse - the ORB will follow smoothly
3. **Click**: Left-click for voice interaction
4. **Right-click**: Context menu for additional options
5. **Close**: Click the × button for a particle burst farewell

## 🔧 Development

### Adding New Components
1. Place component code in appropriate subdirectory
2. Update main README with component description
3. Ensure proper integration with the ORB interface

### Building for Production
```bash
cd electron
npm run build
npm run dist
```

## 📚 Components Overview

### Adaptive Cochlear Processor 1.0
Advanced audio processing with real-time frequency analysis and adaptive filtering.

### Epistemic Gravity Field
Knowledge representation system using gravitational metaphors for information clustering.

### ORB Swarm Extension
Multi-agent coordination framework for distributed intelligence processing.

### SF-ORB Core
Semantic field operations for advanced reasoning and pattern recognition.

### Visidata Integration
Powerful data visualization and analysis tools integrated into the ORB ecosystem.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

This project combines multiple components. Please refer to individual component directories for specific licensing information.

## 🙏 Acknowledgments

Built upon the foundation of several advanced AI and visualization projects, integrated into a cohesive living intelligence interface.