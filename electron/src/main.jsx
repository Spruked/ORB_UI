import React from 'react';
import ReactDOM from 'react-dom/client';
import './components/LivingOrb.css';

// Simple test component without JSX complexity
const TestOrb = () => {
  const [cursorPos, setCursorPos] = React.useState({ x: window.innerWidth / 2, y: window.innerHeight / 2 });

  React.useEffect(() => {
    console.log('TestOrb mounted');
    const handleMouseMove = (e) => {
      console.log('Mouse moved to:', e.clientX, e.clientY);
      setCursorPos({ x: e.clientX, y: e.clientY });
    };

    window.addEventListener('mousemove', handleMouseMove);
    return () => window.removeEventListener('mousemove', handleMouseMove);
  }, []);

  console.log('Rendering test orb at:', cursorPos);

  return React.createElement('div', {
    className: 'orb-wrapper',
    style: { position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh', pointerEvents: 'none' }
  }, React.createElement('div', {
    className: 'orb-container',
    style: {
      position: 'absolute',
      left: cursorPos.x - 60,
      top: cursorPos.y - 60,
      width: '120px',
      height: '120px',
      background: 'red',
      borderRadius: '50%',
      pointerEvents: 'auto',
      zIndex: 9999
    },
    onClick: () => console.log('Test orb clicked!')
  }));
};

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(React.createElement(React.StrictMode, null, React.createElement(TestOrb)));