@echo off
REM One-time install of the OmniVoice narrator (about 3 GB), then makes test voices to listen to.
cd /d "%~dp0"
where nvidia-smi >nul 2>&1
if %errorlevel%==0 (
  echo NVIDIA GPU found: installing the GPU version of PyTorch.
  .venv\Scripts\python.exe -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
) else (
  echo No NVIDIA GPU found: installing the CPU version of PyTorch. Voices will take a few minutes per video.
  .venv\Scripts\python.exe -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cpu
)
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install omnivoice
if errorlevel 1 goto fail
REM "kernels" speed-ups need Triton, which does not exist on Windows; without the package nothing tries to load them
.venv\Scripts\python.exe -m pip uninstall -y kernels >nul 2>&1
echo.
echo Making test voices (the first run downloads the voice model, a few minutes)...
.venv\Scripts\python.exe tools\voice_test.py
if errorlevel 1 goto fail
start "" "%~dp0brand\voice\tests"
echo.
echo Done. Listen to the files in brand\voice\tests and tell Claude which number you like.
pause
exit /b 0
:fail
echo.
echo Something went wrong. Copy the red text above and send it to Claude.
pause
exit /b 1
