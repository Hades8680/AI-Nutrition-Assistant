@echo off
chcp 65001 >nul
title KHOI CHAY HE THONG AI NUTRITION ASSISTANT & MACROS CALCULATOR

echo =========================================================================
echo       KHOI CHAY HE THONG AI PERSONALIZED NUTRITION ASSISTANT
echo =========================================================================
echo.
echo [1/2] Dang khoi chay Nen tang Macros-Calculator tai http://localhost:8001 ...
start "Macros Calculator Platform (Port 8001)" cmd /k "cd /d "%~dp0..\Macros-Calculator-main\backend" && python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload"

timeout /t 2 >nul

echo [2/2] Dang khoi chay AI Nutrition Assistant Backend tai http://localhost:8000 ...
start "AI Nutrition Assistant Backend (Port 8000)" cmd /k "cd /d "%~dp0backend" && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

echo.
echo =========================================================================
echo  DA KHOI CHAY THANH CONG!
echo  - Macros Calculator:     http://localhost:8001/docs
echo  - AI Nutrition Assistant: http://localhost:8000/docs
echo  - Chrome Extension:      Cai dat tai chrome://extensions/ tu thu muc "extension"
echo =========================================================================
echo.
pause
