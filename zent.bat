@echo off
title ZentEditor Launcher
cd /d "%~dp0"

:: Проверка прав Администратора
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [!] Requesting Administrator privileges...
    powershell -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

:: Проверка наличия Python
where python >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] Python 3 not found in PATH! Install Python 3 and retry.
    pause
    exit /b 1
)

python "%~dp0zent_editor.py" %*
pause
