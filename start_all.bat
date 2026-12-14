@echo off
chcp 65001 >nul
title KHOI CHAY HE THONG AI NUTRITION ASSISTANT & MACROS CALCULATOR

echo =========================================================================
echo       KHOI CHAY HE THONG AI PERSONALIZED NUTRITION ASSISTANT
echo =========================================================================
echo.

set "MACROS_BACKEND=%~dp0..\Macros-Calculator-main\backend"
set "MACROS_FRONTEND=%~dp0..\Macros-Calculator-main\frontend"
set "AI_BACKEND=%~dp0backend"

:: Xac dinh Python cho Macros Calculator
set "PY_MACROS=python"
if exist "%MACROS_BACKEND%\venv\Scripts\python.exe" (
    set "PY_MACROS=venv\Scripts\python.exe"
) else if exist "%MACROS_BACKEND%\.venv\Scripts\python.exe" (
    set "PY_MACROS=.venv\Scripts\python.exe"
)

:: Xac dinh Python cho AI Nutrition Backend
set "PY_AI=python"
if exist "%AI_BACKEND%\venv\Scripts\python.exe" (
    set "PY_AI=venv\Scripts\python.exe"
) else if exist "%AI_BACKEND%\.venv\Scripts\python.exe" (
    set "PY_AI=.venv\Scripts\python.exe"
)

echo [1/3] Dang khoi chay Macros-Calculator Backend tai http://localhost:8001 ...
start "Macros Calculator Backend (Port 8001)" cmd /k "cd /d "%MACROS_BACKEND%" && %PY_MACROS% -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload"

timeout /t 2 >nul

echo [2/3] Dang khoi chay Macros-Calculator Frontend tai http://localhost:5173 ...
start "Macros Calculator Frontend (Port 5173)" cmd /k "cd /d "%MACROS_FRONTEND%" && npm run dev"

timeout /t 2 >nul

echo [3/3] Dang khoi chay AI Nutrition Assistant Backend tai http://localhost:8000 ...
start "AI Nutrition Backend (Port 8000)" cmd /k "cd /d "%AI_BACKEND%" && %PY_AI% -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

echo.
echo =========================================================================
echo  DA KHOI CHAY THANH CONG TOAN BO HE THONG!
echo  - Macros Calculator Frontend: http://localhost:5173
echo  - Macros Calculator Backend:  http://localhost:8001/docs
echo  - AI Nutrition Assistant:     http://localhost:8000/docs
echo  - Chrome Extension:           Cai dat tai chrome://extensions/ tu thu muc "AI-Nutrition-Assistant\extension"
echo =========================================================================
echo.
pause
