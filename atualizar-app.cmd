@echo off
rem Atualiza o Project Board (backup, testes, build e .exe). Registro em atualizacao.log
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0atualizar-app.ps1" %*
echo.
pause
