import React, { useState, useEffect, useRef } from 'react';
import './LivingOrb.css';

const MATH_SYMBOLS = [
  '∫', '∂', '∑', '∏', '√', '∞', 'π', 'φ', '∆', '∇',
  '∀', '∃', '∈', '∉', '∪', '∩', '⊂', '⊃', '≤', '≥',
  '≠', '≈', '≡', '±', '×', '÷', 'α', 'β', 'γ', 'δ',
  'ε', 'θ', 'λ', 'μ', 'σ', 'τ', 'ω', 'Ω', 'Ψ', 'Φ'
];

const EQUATIONS = [
  'E=mc²', 'a²+b²=c²', 'e^iπ+1=0', '∫f(x)dx', '∂²u/∂t²',
  '∑ₙ₌₁^∞', 'lim(x→∞)', 'f(x)=', 'P(A|B)', 'σ²=',
  'H|ψ⟩=E|ψ⟩', '∇·E=ρ/ε₀', 'F=ma', 'PV=nRT', 'iℏ∂ψ/∂t'
];

const LivingOrb = ({ state = 'idle' }) => {
  console.log('LivingOrb component mounted');
  const [cursorPos, setCursorPos] = useState({ x: window.innerWidth / 2, y: window.innerHeight / 2 });
  const [symbols, setSymbols] = useState([]);
  const [equations, setEquations] = useState([]);
  const [isClosing, setIsClosing] = useState(false);
  const symbolIdRef = useRef(0);
  const equationIdRef = useRef(0);

  // Mouse tracking
  useEffect(() => {
    console.log('Setting up mouse tracking');
    const handleMouseMove = (e) => {
      console.log('Mouse moved to:', e.screenX, e.screenY, 'client:', e.clientX, e.clientY);
      setCursorPos({ x: e.clientX, y: e.clientY });
    };

    window.addEventListener('mousemove', handleMouseMove);
    return () => window.removeEventListener('mousemove', handleMouseMove);
  }, []);

  // Handle ORB close with particle burst
  const handleClose = () => {
    setIsClosing(true);
    // After animation ends, actually close/hide orb
    setTimeout(() => {
      // Your close logic (hide window, minimize, etc.)
      if (window.electronAPI && window.electronAPI.minimizeWindow) {
        window.electronAPI.minimizeWindow();
      } else {
        // Fallback: hide the orb
        const orbElement = document.querySelector('.orb-wrapper');
        if (orbElement) {
          orbElement.style.display = 'none';
        }
      }
    }, 2500);
  };

  // Random math symbols appearing in center
  useEffect(() => {
    const spawnSymbol = () => {
      const id = symbolIdRef.current++;
      const symbol = MATH_SYMBOLS[Math.floor(Math.random() * MATH_SYMBOLS.length)];
      const x = 50 + (Math.random() - 0.5) * 30; // Center area
      const y = 50 + (Math.random() - 0.5) * 30;

      setSymbols(prev => [...prev, { id, symbol, x, y, opacity: 0 }]);

      // Fade in then out
      setTimeout(() => {
        setSymbols(prev => prev.map(s => s.id === id ? { ...s, opacity: 1 } : s));
      }, 50);

      setTimeout(() => {
        setSymbols(prev => prev.map(s => s.id === id ? { ...s, opacity: 0 } : s));
      }, 2000);

      setTimeout(() => {
        setSymbols(prev => prev.filter(s => s.id !== id));
      }, 2500);
    };

    // Spawn symbols randomly
    const interval = setInterval(() => {
      if (Math.random() > 0.6) spawnSymbol();
    }, 800);

    return () => clearInterval(interval);
  }, [state]);

  // Occasional full equations
  useEffect(() => {
    const spawnEquation = () => {
      const id = equationIdRef.current++;
      const equation = EQUATIONS[Math.floor(Math.random() * EQUATIONS.length)];

      setEquations(prev => [...prev, { id, equation, opacity: 0 }]);

      setTimeout(() => {
        setEquations(prev => prev.map(e => e.id === id ? { ...e, opacity: 1 } : e));
      }, 100);

      setTimeout(() => {
        setEquations(prev => prev.map(e => e.id === id ? { ...e, opacity: 0 } : e));
      }, 3500);

      setTimeout(() => {
        setEquations(prev => prev.filter(e => e.id !== id));
      }, 4000);
    };

    const interval = setInterval(() => {
      if (Math.random() > 0.85) spawnEquation();
    }, 3000);

    return () => clearInterval(interval);
  }, [state]);

  console.log('Rendering orb at position:', cursorPos);

  return (
    <div className={`orb-wrapper ${isClosing ? 'burst-mode' : ''}`}>
      {!isClosing && (
        <div
          className={`orb-container ${state}`}
          style={{
            left: cursorPos.x - 60,
            top: cursorPos.y - 60,
          }}
          onClick={() => {
            // Handle ORB click - you can add voice interaction here
            console.log('ORB clicked!');
            if (window.speechSynthesis) {
              const utterance = new SpeechSynthesisUtterance('How can I help you?');
              utterance.rate = 0.95;
              utterance.pitch = 1.05;
              window.speechSynthesis.speak(utterance);
            }
          }}
          onContextMenu={(e) => {
            e.preventDefault();
            // Right-click menu
            const menu = document.createElement('div');
            menu.style.cssText = `
              position: fixed;
              left: ${e.clientX}px;
              top: ${e.clientY}px;
              background: rgba(0,0,0,0.8);
              color: white;
              padding: 10px;
              border-radius: 5px;
              z-index: 10000;
              font-size: 12px;
            `;
            menu.innerHTML = `
              <div style="cursor: pointer; padding: 5px;" onclick="this.parentElement.remove(); window.speechSynthesis.speak('Voice recognition started')">Start Voice</div>
              <div style="cursor: pointer; padding: 5px;" onclick="this.parentElement.remove(); location.reload()">Restart</div>
              <div style="cursor: pointer; padding: 5px;" onclick="this.parentElement.remove(); window.close()">Quit</div>
            `;
            document.body.appendChild(menu);
            setTimeout(() => menu.remove(), 5000);
          }}
          title="Right-click for menu, click to speak"
        >
          {/* Layered nebula core */}
          <div className="orb-nebula-core"></div>
          <div className="orb-nebula-swirl"></div>

          {/* Outer orbital rings */}
          <div className="orb-outer-rings"></div>
          <div className="orb-orbital-ring-2"></div>

          {/* Particle field */}
          <div className="orb-particles"></div>

          {/* Math symbols layer - CENTER OF ORB */}
          <div className="orb-math-layer">
            {symbols.map(({ id, symbol, x, y, opacity }) => (
              <span
                key={id}
                className="math-symbol"
                style={{
                  left: `${x}%`,
                  top: `${y}%`,
                  opacity,
                  transform: `translate(-50%, -50%) scale(${0.8 + Math.random() * 0.4})`
                }}
              >
                {symbol}
              </span>
            ))}

            {equations.map(({ id, equation, opacity }) => (
              <span
                key={`eq-${id}`}
                className="math-equation"
                style={{ opacity }}
              >
                {equation}
              </span>
            ))}
          </div>

          {/* Glow overlay */}
          <div className="orb-glow-overlay"></div>

          {/* Close button */}
          <button
            className="orb-close-btn"
            onClick={(e) => {
              e.stopPropagation();
              handleClose();
            }}
            title="Close ORB"
          >
            ×
          </button>
        </div>
      )}

      {isClosing && (
        <div className="particle-burst">
          {Array.from({ length: 400 }).map((_, i) => (
            <div
              key={i}
              className="particle"
              style={{
                '--angle': `${Math.random() * 360}deg`,
                '--distance': `${80 + Math.random() * 220}px`,
                '--delay': `${Math.random() * 0.6}s`,
                '--hue': `${180 + Math.random() * 120}` // blue-purple range
              }}
            />
          ))}
        </div>
      )}
    </div>
  );
};

export default LivingOrb;
