@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo  Instalando o Agente de Captura MLBB...
echo ============================================
python --version >nul 2>&1
if errorlevel 1 (
  echo.
  echo Python nao encontrado. Instale o Python de python.org
  echo marcando a opcao "Add python.exe to PATH" e rode este arquivo de novo.
  pause
  exit /b
)
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo Algo falhou na instalacao das dependencias.
  echo Tire um print desta janela e mande para a Clare.
  pause
  exit /b
)
if not exist config.json copy config.example.json config.json
echo.
echo Pronto! Agora instale tambem o Tesseract OCR se ainda nao instalou.
echo Para usar: abra o jogo/OBS e clique em 2-INICIAR-CAPTURA.bat
pause
