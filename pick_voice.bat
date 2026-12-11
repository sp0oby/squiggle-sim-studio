@echo off
REM Pick the narrator voice from brand\voice\tests (0 = keep Michaels sound with the new, smoother phrasing).
cd /d "%~dp0"
set /p N=Which voice number? (0 = Michael, 1-8 = the new voices): 
.venv\Scripts\python.exe tools\voice_test.py --pick %N%
if errorlevel 1 (echo. & echo Something went wrong. Copy the text above and send it to Claude. & pause & exit /b 1)
start "" "%~dp0brand\voice\tests\PREVIEW_picked_voice_like_a_real_episode.wav"
echo.
echo The preview is playing. If you do not like it, run this again with another number,
echo or run:  .venv\Scripts\python.exe tools\voice_test.py --kokoro   to go back to the old voice.
pause
