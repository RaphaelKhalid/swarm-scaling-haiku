@echo off
rem Starts the runner in the background and opens its page.
rem Nothing is sent to the API until the Start button on the page is pressed.
cd /d "%~dp0"
start "" pythonw browse.py
timeout /t 4 /nobreak >nul
start "" http://127.0.0.1:8767/
