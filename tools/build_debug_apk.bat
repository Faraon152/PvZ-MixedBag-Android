@echo off
setlocal
cd /d "%~dp0\.."
where gradle >nul 2>nul
if errorlevel 1 (
  echo Gradle 8.7 was not found.
  echo Open this folder in Android Studio, configure Gradle 8.7,
  echo install SDK 35, NDK 27.0.12077973 and CMake 3.22.1,
  echo then choose Build ^> Build APK(s).
  exit /b 2
)
call gradle --no-daemon :app:assembleDebug
if errorlevel 1 exit /b %errorlevel%
if exist "app\build\outputs\apk\debug\app-debug.apk" (
  echo APK ready: app\build\outputs\apk\debug\app-debug.apk
) else (
  echo Gradle finished, but APK output was not found.
  exit /b 3
)
