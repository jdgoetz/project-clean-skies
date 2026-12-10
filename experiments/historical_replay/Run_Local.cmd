@echo off
setlocal
where py.exe >nul 2>nul
if errorlevel 1 goto fallback
py -3.12 "%~dp0feature_tests\run_local.py" %*
exit /b %errorlevel%
:fallback
python "%~dp0feature_tests\run_local.py" %*
exit /b %errorlevel%
