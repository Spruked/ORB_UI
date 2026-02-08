# launch.ps1 - Integrated SF-ORB Launch Sequence
Write-Host "🔥 SF-ORB Launch Sequence Starting..." -ForegroundColor Cyan

# 1. Check Python Dependencies
Write-Host "📦 Verifying Python dependencies..." -ForegroundColor Yellow
if (Test-Path "SF-ORB/requirements.txt") {
    pip install -q -r SF-ORB/requirements.txt
}

# 2. Check Node Dependencies
Write-Host "📦 Verifying Electron dependencies..." -ForegroundColor Yellow
Set-Location electron
if (!(Test-Path "node_modules")) {
    npm install
}

# 3. Fire it up
Write-Host "🚀 Launching SF-ORB UI..." -ForegroundColor Green
npm start
