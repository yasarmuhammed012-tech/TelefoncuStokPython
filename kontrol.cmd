@echo off
REM Python surumunu ve testleri kontrol eder; sonuc kontrol.log dosyasina yazilir.
chcp 65001 >nul
cd /d "%~dp0"
set PY=
where py >nul 2>nul && py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY python --version >nul 2>nul && set "PY=python"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set PY="%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
(
if not defined PY (echo PYTHON_YOK) else (
echo === Python ===
%PY% --version
%PY% -c "import tkinter, sqlite3; print('tkinter', tkinter.TkVersion, '- sqlite', sqlite3.sqlite_version)"
echo === Testler ===
%PY% -m unittest discover -s testler -t .
)
echo === BITTI ===
) > kontrol.log 2>&1
