#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if command -v gradle >/dev/null 2>&1; then
  gradle --no-daemon :app:assembleDebug
elif [[ -x ./gradlew ]]; then
  ./gradlew --no-daemon :app:assembleDebug
else
  echo "Gradle 8.7 was not found. Open this project in Android Studio, configure Gradle 8.7,"
  echo "install SDK 35 / NDK 27.0.12077973 / CMake 3.22.1, then run this script again."
  exit 2
fi
APK="$ROOT/app/build/outputs/apk/debug/app-debug.apk"
if [[ -f "$APK" ]]; then
  echo "APK ready: $APK"
  sha256sum "$APK"
else
  echo "Gradle finished, but expected APK was not found at: $APK"
  exit 3
fi
