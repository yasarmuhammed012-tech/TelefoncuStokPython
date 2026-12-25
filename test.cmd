@echo off
REM Butun testleri calistirir; sonuc ekranda ve test.log dosyasinda.
chcp 65001 >nul
cd /d "%~dp0"
set PY=
where py >nul 2>nul && py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY python --version >nul 2>nul && set "PY=python"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set PY="%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not defined PY (
  echo Python kurulu degil.
  echo Microsoft Store'dan "Python 3.13" uygulamasini kurun ya da https://www.python.org/downloads/ adresinden indirip
  echo kurulumda "Add python.exe to PATH" kutusunu isaretleyin. Sonra bu dosyaya tekrar cift tiklayin.
  pause
  exit /b 1
)
(
echo === Python surumu ===
%PY% --version
echo === Testler ===
%PY% -m unittest discover -s testler -t . -v
echo === BITTI ===
) > test.log 2>&1
type test.log
pause
