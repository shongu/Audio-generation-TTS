@echo off
echo Installing audio enhancement dependencies...
echo.

echo Installing librosa...
pip install librosa

echo.
echo Installing soundfile...
pip install soundfile

echo.
echo Installing scipy...
pip install scipy

echo.
echo Installing numpy...
pip install numpy

echo.
echo Audio enhancement dependencies installed!
echo You can now use the audio quality improvement features in the TTS GUI.
echo.
pause
