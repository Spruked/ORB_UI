import React from 'react';
import ReactDOM from 'react-dom/client';
import LivingOrb from './components/LivingOrb';
import './components/LivingOrb.css';

const root = ReactDOM.createRoot(document.getElementById('root'));

root.render(
  <React.StrictMode>
    <LivingOrb state="idle" />
  </React.StrictMode>
);