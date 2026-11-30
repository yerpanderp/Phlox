@echo off
title Build Phlox
cd /d "%~dp0"
echo ================================================
echo   Phlox - build the .exe
echo   Made by: YerpandDerp and Wynox
echo ================================================
echo.
rem (only people changing the code need this - everyone else just downloads Phlox from GitHub Releases)
where python >nul 2>nul
if errorlevel 1 (
  echo Python isn't installed yet - it's needed to build Phlox.
  where winget >nul 2>nul
  if errorlevel 1 (
    echo Get it from https://www.python.org/downloads/  and tick "Add python.exe to PATH" in the installer.
    pause
    exit /b 1
  )
  choice /c YN /m "Install Python 3.12 now with Windows' own installer (winget)"
  if errorlevel 2 exit /b 1
  winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
  echo.
  echo Python is installed. Close this window and run BUILD EXE again ^(Windows needs a fresh window to find it^).
  pause
  exit /b 0
)
echo Installing what it needs (one time)...
python -m pip install --upgrade pip >nul
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 (
  echo Install failed - check your internet connection and try again.
  pause
  exit /b 1
)
echo.
echo Building...
python -m PyInstaller --noconfirm --clean --onedir --windowed ^
  --name "Phlox" ^
  --icon "assets\Phlox.ico" ^
  --add-data "assets;assets" ^
  --hidden-import comtypes.client ^
  main.py
if errorlevel 1 (
  echo Build failed.
  pause
  exit /b 1
)
rem one-folder build: starts in about a second (the old one-file exe unpacked ~75 MB to a temp folder
rem every time it opened). Phlox.exe needs the _internal folder next to it - keep them together.
if exist "_internal" rmdir /s /q "_internal"
xcopy /e /i /y /q "dist\Phlox" "." >nul
rem the zip to upload to GitHub Releases (what users download, and what in-app updates install)
for /f "tokens=3" %%v in ('findstr /b /c:"VERSION = " main.py') do set VER=%%~v
copy /y "README.txt" "dist\Phlox\README.txt" >nul
if not exist "release" mkdir "release"
if exist "release\Phlox-%VER%.zip" del "release\Phlox-%VER%.zip"
powershell -NoProfile -Command "Compress-Archive -Path 'dist\Phlox\*' -DestinationPath 'release\Phlox-%VER%.zip'"
echo.
echo Done!  "Phlox.exe" is in this folder (keep the "_internal" folder next to it).
echo For GitHub: upload  release\Phlox-%VER%.zip  to a new Release tagged  %VER%
pause
