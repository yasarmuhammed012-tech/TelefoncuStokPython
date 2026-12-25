@echo off
REM Python 3.13'u python.org'un resmi kurulum dosyasiyla, yalnizca bu kullaniciya kurar (winget).
chcp 65001 >nul
cd /d "%~dp0"
echo Python 3.13 indiriliyor ve kuruluyor, lutfen bekleyin...
(
echo === winget ===
winget --version
winget install --exact --id Python.Python.3.13 --source winget --scope user --silent --disable-interactivity

echo === kurulan ===
dir /b "%LOCALAPPDATA%\Programs\Python"
"%LOCALAPPDATA%\Programs\Python\Python313\python.exe" --version
echo === BITTI ===
) > python-kur.log 2>&1
