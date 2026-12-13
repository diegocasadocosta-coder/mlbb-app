@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Abrindo o aplicativo MLBB v21...
echo Nao feche esta janela enquanto estiver usando o aplicativo.
python servidor.py
if errorlevel 1 (
  echo.
  echo O aplicativo nao abriu. Tire um print desta janela e mande para a Clare.
  pause
)
