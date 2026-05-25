@echo off
setlocal
cd /d "%~dp0"

if not exist ".\.venv\Scripts\python.exe" (
    echo Ambiente virtual nao encontrado em .\.venv\Scripts\python.exe
    echo Execute a instalacao do aplicativo antes de abrir por este atalho.
    pause
    exit /b 1
)

".\.venv\Scripts\python.exe" ".\main.py"
exit /b %ERRORLEVEL%
