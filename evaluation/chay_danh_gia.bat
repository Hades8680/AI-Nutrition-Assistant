@echo off
rem Danh gia extension bang mot lenh.
rem Can Python da cai: pip install -r evaluation/requirements-eval.txt, roi: playwright install chromium
rem Tuy chon them: --skip-live  --skip-tests  --fetch  --strict
cd /d "%~dp0.."
if exist backend\.venv\Scripts\python.exe (
  set PY=backend\.venv\Scripts\python.exe
) else if exist .venv\Scripts\python.exe (
  set PY=.venv\Scripts\python.exe
) else (
  set PY=python
)
%PY% evaluation\run_all.py %*
pause
