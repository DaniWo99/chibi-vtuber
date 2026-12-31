@echo off
title Chibi VTuber Studio - Servidor WiFi
echo Iniciando Chibi VTuber Studio en tu red WiFi...
python "%~dp0iniciar_servidor_wifi.py"
if errorlevel 1 (
    py -3 "%~dp0iniciar_servidor_wifi.py"
)
pause
