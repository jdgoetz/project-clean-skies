@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=.;cb2024;lead2024"
set "OPENBLAS_NUM_THREADS=1"
if not defined OMP_NUM_THREADS set "OMP_NUM_THREADS=3"
if not exist feature_tests\prepared_training.parquet goto incomplete
if not exist plume3d\train_features.parquet goto incomplete
if not exist plume_stretches\train.parquet goto incomplete
if not exist .feature-venv\Scripts\python.exe (
  py -3.12 -m venv .feature-venv
  if errorlevel 1 exit /b 1
)
set "PY=.feature-venv\Scripts\python.exe"
"%PY%" -m pip install --disable-pip-version-check -r feature_tests\local-requirements.txt
if errorlevel 1 exit /b 1
if /I "%~1"=="--refit" (
  for %%V in (balanced minimum duration both both_balanced at_ceiling upsampled both_upsampled) do (
    "%PY%" plume_stretches\fit.py %%V
    if errorlevel 1 exit /b 1
  )
)
"%PY%" plume_stretches\evaluate.py
exit /b %errorlevel%
:incomplete
echo Extract this update over the original Windows replay kit and its 3D plume add-on.
exit /b 1
