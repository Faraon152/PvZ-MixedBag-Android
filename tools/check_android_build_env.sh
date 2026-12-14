#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
fail=0
ok() { printf '[OK] %s\n' "$1"; }
warn() { printf '[MISSING] %s\n' "$1"; fail=1; }

if command -v java >/dev/null 2>&1; then
  java_version="$(java -version 2>&1 | head -n 1)"
  ok "Java found: $java_version"
else
  warn "Java 17+ (JDK 17 recommended by this project)"
fi

SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
if [[ -n "$SDK" && -d "$SDK" ]]; then
  ok "Android SDK: $SDK"
else
  warn "Android SDK: set ANDROID_SDK_ROOT (or ANDROID_HOME)"
fi

NDK="${ANDROID_NDK_HOME:-}"
if [[ -z "$NDK" && -n "$SDK" ]]; then
  NDK="$SDK/ndk/27.0.12077973"
fi
if [[ -n "$NDK" && -d "$NDK" ]]; then
  ok "Android NDK: $NDK"
else
  warn "Android NDK 27.0.12077973"
fi

if command -v cmake >/dev/null 2>&1; then
  cmake_version="$(cmake --version | head -n 1)"
  ok "$cmake_version"
else
  warn "CMake 3.22.1"
fi

if command -v gradle >/dev/null 2>&1; then
  ok "Gradle found: $(gradle --version | grep '^Gradle ' | head -n 1)"
else
  warn "Gradle 8.7 (or use Android Studio's configured Gradle distribution)"
fi

if [[ -f "$ROOT/app/src/main/assets/main.pak" ]]; then
  actual="$(sha256sum "$ROOT/app/src/main/assets/main.pak" | awk '{print $1}')"
  expected="53b8f292ce68a41755f128146cee6a94baf7a64ed63dc8bcf7effa905bf7e806"
  if [[ "$actual" == "$expected" ]]; then
    ok "main.pak SHA-256 matches the preserved Mixed Bag 1.0.4 source"
  else
    printf '[ERROR] main.pak checksum mismatch: %s\n' "$actual"
    exit 2
  fi
else
  warn "app/src/main/assets/main.pak missing"
fi

if [[ "$fail" -ne 0 ]]; then
  echo
  echo "Install the missing Android build tools, then run this check again."
  exit 1
fi
echo
echo "Environment check passed. From the project root run:"
echo "  gradle :app:assembleDebug"
echo "or open this folder in Android Studio and choose Build > Build APK(s)."
