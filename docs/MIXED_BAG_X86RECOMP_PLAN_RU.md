# План ветки `feat/x86recomp-mixedbag` (статическая рекомпиляция x86→C)

**Цель:** перенести **PvZ: Mixed Bag 1.0.4** на Android **без ручного переписывания** `19` растений, `18` модификаторов, `5` колод, `8` гаджетов, `14` перков и `86` проверок снарядов — путём статической AOT-рекомпиляции `PlantsVsZombies_patched.exe` по схеме **`aks796/pvzdlc_nx`**.

## 1. Подтверждённый PE32-профиль `PlantsVsZombies_patched.exe`
- **Размер:** `8,685,056` байт
- **SHA-256:** `3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9`
- **ImageBase:** `0x00400000`, **Entry VA:** `0x00401389`, **SizeOfImage:** `0x92a000`
- **`.text`:** `0x00401000..0x00b4066b` (`7.25 MB`), ~`19,562` кандидатов прологов `55 8B EC`
- **`.reloc`:** присутствует (`0x22d2c` байт) — точная карта 32-битных абсолютных ссылок уже встроена в EXE
- **`.tls`:** присутствует (`0x309` байт)
- **Статические импорты:** **`9` DLL / `329` символов**
  - `KERNEL32.dll` (`183`), `USER32.dll` (`75`), `GDI32.dll` (`22`), `WS2_32.dll` (`14`), `ADVAPI32.dll` (`13`), `WINMM.dll` (`11`), `OLEAUT32.dll` (`8`), `ole32.dll` (`2`), `SHELL32.dll` (`1`)
- **Динамические DLL (`.rdata`):** `ddraw.dll`, `d3d8.dll`, `dsound.dll`, `bass.dll`

## 2. Дорожная карта (4 шага до рабочего Android APK)
1. **Каркас ветки `feat/x86recomp-mixedbag`:** создать ветку (не трогая `main`, `checkpoint/m0-ac52cde1` и `feature/m3.2-viewport`), добавить аудит PE32 и план.
2. **Лифтер x86→C (CI-раннер с `capstone` / `x86recomp`):** прогнать `PlantsVsZombies_patched.exe` (передаётся локально/в release asset без коммита копирайтных бинарников в публичный репо) через `x86recomp` для генерации `recomp/gen/*.c`.
3. **Android runtime shim (`SDL2` + `GLES2/3` + `libopenmpt`):** закрыть приоритетные Win32 API (`KERNEL32`, `USER32`, `WINMM`, `GDI32`, `ADVAPI32`→INI, `WS2_32` stubs) и 4 динамических DLL (`ddraw`/`d3d8`→GLES, `dsound`/`bass`→SDL2_audio + `libopenmpt`).
4. **Сборка и подпись финального релизного APK:** подключить NDK/CMake сборку `recomp/` + `release keystore` из GitHub Secrets + загрузку ассетов Mixed Bag 1.0.4 при первом запуске (как в `pvzdlc_nx`).
