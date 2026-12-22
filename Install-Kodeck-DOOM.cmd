@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3.13 -c "import sys" >nul 2>nul
if errorlevel 1 goto anypy
py -3.13 "%~dp0Install-Kodeck-DOOM.py" %*
goto done
:anypy
py -3 "%~dp0Install-Kodeck-DOOM.py" %*
goto done
:python
python "%~dp0Install-Kodeck-DOOM.py" %*
:done
set "rc=%errorlevel%"
echo.
pause
exit /b %rc%

