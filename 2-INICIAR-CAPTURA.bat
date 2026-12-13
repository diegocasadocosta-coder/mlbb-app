@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist config.json (
  echo Rode primeiro o 1-INSTALAR.bat
  pause
  exit /b
)
echo ============================================
echo  Agente de Captura MLBB rodando.
echo  Jogue o treino normalmente.
echo  Ao terminar, aperte Ctrl+C nesta janela.
echo  O arquivo events.json fica na pasta captures.
echo ============================================
python agent.py --config config.json
echo.
echo Captura encerrada. Importe captures\events.json no painel.
pause
