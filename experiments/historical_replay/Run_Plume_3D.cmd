@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=.;cb2024;lead2024"
set "OPENBLAS_NUM_THREADS=1"
if not defined OMP_NUM_THREADS set "OMP_NUM_THREADS=3"
if not exist feature_tests\prepared_training.parquet (
  echo Extract this add-on in the folder containing the earlier Clean Skies Windows kit.
  exit /b 1
)
if not exist .feature-venv\Scripts\python.exe (
  py -3.12 -m venv .feature-venv
  if errorlevel 1 exit /b 1
)
set "PY=.feature-venv\Scripts\python.exe"
"%PY%" -m pip install --disable-pip-version-check -r feature_tests\local-requirements.txt
if errorlevel 1 exit /b 1
if /I "%~1"=="--refit" (
  "%PY%" plume3d\fit.py
  if errorlevel 1 exit /b 1
)
"%PY%" plume3d\evaluate.py
exit /b %errorlevel%
