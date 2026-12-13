@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\MLBB Captura.lnk'); $s.TargetPath='%~dp0ABRIR-APP.bat'; $s.WorkingDirectory='%~dp0'; $s.IconLocation='%~dp0icone.ico'; $s.Save()"
echo Atalho "MLBB Captura" criado na area de trabalho, com o icone da Clare.
pause
