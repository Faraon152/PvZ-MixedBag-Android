#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD="${TMPDIR:-/tmp}/pvz-native-host-tests"
PAK="${1:-}"
XML="${2:-}"
mkdir -p "$BUILD"
CXX="${CXX:-c++}"

python3 "$ROOT/tools/test_m3_2_viewport_math.py"
echo "M3.2 viewport/input math tests: PASS"

"$CXX" -std=c++17 -Wall -Wextra -Wpedantic -ffunction-sections -fdata-sections \
  -I"$ROOT/tests/fake_android" -I"$ROOT/app/src/main/cpp" \
  "$ROOT/tests/android_pak_file_test.cpp" "$ROOT/app/src/main/cpp/AndroidPakFile.cpp" \
  -Wl,--gc-sections -o "$BUILD/android_pak_file_test"
"$BUILD/android_pak_file_test"
echo "AndroidPakFile stream test: PASS"

"$CXX" -std=c++17 -Wall -Wextra -Wpedantic -I"$ROOT/app/src/main/cpp" \
  "$ROOT/tests/resource_manifest_unit_test.cpp" "$ROOT/app/src/main/cpp/AndroidResourceManifest.cpp" \
  -o "$BUILD/resource_manifest_unit_test"
"$BUILD/resource_manifest_unit_test"

if [[ -n "$PAK" ]]; then
  "$CXX" -std=c++17 -Wall -Wextra -Wpedantic \
    -I"$ROOT/tests/fake_android" -I"$ROOT/app/src/main/cpp" \
    "$ROOT/tests/pak_archive_host_test.cpp" "$ROOT/tests/fake_android_asset_manager.cpp" \
    "$ROOT/app/src/main/cpp/AndroidPakArchive.cpp" -o "$BUILD/pak_archive_host_test"
  "$BUILD/pak_archive_host_test" "$PAK"
  "$CXX" -std=c++17 -Wall -Wextra -Wpedantic \
    -I"$ROOT/tests/fake_android" -I"$ROOT/app/src/main/cpp" \
    "$ROOT/tests/resource_catalog_host_test.cpp" "$ROOT/tests/fake_android_asset_manager.cpp" \
    "$ROOT/app/src/main/cpp/AndroidPakArchive.cpp" \
    "$ROOT/app/src/main/cpp/AndroidResourceManifest.cpp" \
    "$ROOT/app/src/main/cpp/AndroidResourceCatalog.cpp" -o "$BUILD/resource_catalog_host_test"
  "$BUILD/resource_catalog_host_test" "$PAK"
else
  echo "PAK archive test skipped (pass path to main.pak as argument)"
fi

if [[ -n "$XML" ]]; then
  "$CXX" -std=c++17 -Wall -Wextra -Wpedantic -I"$ROOT/app/src/main/cpp" \
    "$ROOT/tests/resource_manifest_test.cpp" "$ROOT/app/src/main/cpp/AndroidResourceManifest.cpp" \
    -o "$BUILD/resource_manifest_test"
  "$BUILD/resource_manifest_test" "$XML"
else
  echo "Resource manifest test skipped (pass resources.xml as second argument)"
fi
