import React from 'react';
import './CenterAnimation.css';

const CenterAnimation = ({
  state = 'idle',
  customImage = null,
  size = 60,
  variant = 1
}) => {
  const coreStyle = {
    width: `${size}px`,
    height: `${size}px`,
    borderRadius: '50%',
    position: 'relative',
    overflow: 'hidden',
    background: 'radial-gradient(circle, rgba(100, 200, 255, 0.8), rgba(50, 100, 200, 0.4))', // Default blue glow
  };

  const imageStyle = customImage ? {
    backgroundImage: `url(${customImage})`,
    backgroundSize: 'cover',
    backgroundPosition: 'center',
    opacity: 0.7,
    animation: 'subtleFloat 3s ease-in-out infinite' // Gentle bob
  } : {};

  return (
    <div
      className={`center-core ${state} variant-${variant}`}
      style={{ ...coreStyle, ...imageStyle }}
    >
      {/* Optional inner glyph or icon */}
      <div className="inner-glow"></div>
    </div>
  );
};

export default CenterAnimation;