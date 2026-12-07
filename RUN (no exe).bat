@echo off
title Phlox
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed. Get it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
  pause
  exit /b 1
)
python -c "import cv2, mss, PIL, comtypes, numpy" >nul 2>nul
if errorlevel 1 (
  echo Installing what it needs, one time only...
  python -m pip install -r requirements.txt
)
echo Starting Phlox... keep this window open, if Phlox crashes the error shows up here
python main.py
if errorlevel 1 (
  echo.
  echo Phlox stopped with an error - screenshot the text above and send it over.
  pause
)
