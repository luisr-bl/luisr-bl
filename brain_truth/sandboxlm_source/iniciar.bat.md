# Archivo: iniciar.bat

`bat
@echo off
title SandboxLM
cd /d "c:\Users\LUIS\.gemini\sandboxlm"

echo.
echo  ===============================================
echo   Iniciando SandboxLM...
echo  ===============================================
echo.

:: Activa entorno virtual
call .venv\Scripts\activate.bat

:: Verifica que Ollama esté corriendo
curl -s http://127.0.0.1:11434/api/tags >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo  [!] Ollama no esta corriendo. Iniciandolo...
    start "" ollama serve
    timeout /t 3 /nobreak >nul
)

:: Abre el navegador (espera 3 segundos a que el servidor este listo)
start "" cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:8080"

:: Inicia el servidor
python main.py

pause

`
