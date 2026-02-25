@echo off
echo Starting NexusWork v5 (Virtual Env)...
cd /d "C:\work\app\NexusWork"
call .venv\Scripts\activate.bat
python ui_main.py
if %errorlevel% neq 0 (
    echo Error occurred. Please check logs.
    pause
)
