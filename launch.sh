#!/bin/bash
# launch.sh - Integrated SF-ORB Launch Sequence
set -e

echo "🔥 SF-ORB Launch Sequence Starting..."

# 1. Check Python Dependencies
echo "📦 Verifying Python dependencies..."
if [ -f "SF-ORB/requirements.txt" ]; then
    pip install -q -r SF-ORB/requirements.txt
elif [ -f "electron/requirements.txt" ]; then
    pip install -q -r electron/requirements.txt
fi

# 2. Check Node Dependencies
echo "📦 Verifying Electron dependencies..."
cd electron
if [ ! -d "node_modules" ]; then
    npm install
fi

# 3. Fire it up
echo "🚀 Launching SF-ORB UI..."
npm start
