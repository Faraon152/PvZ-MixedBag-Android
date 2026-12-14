# PvZ Mixed Bag — нативный Android-проект

Это исходный проект для продолжения нативного ARM-порта Plants vs. Zombies: Mixed Bag 1.0.4. Он **не является готовой игрой и не содержит собранного APK**. Текущий результат — Android-прототип ресурсного и графического слоя: PAK → `resources.xml` → PNG → OpenGL ES 2.0.

## Статус сборки\n\nПроект подготовлен к первой сборке в Android Studio. Инструкция: `BUILD_APK_RU.md`; проверка инструментов: `bash tools/check_android_build_env.sh`. APK в этой среде не собирался, так как Android SDK/NDK/Gradle отсутствуют.\n\n## Что уже реализовано

- Android `NativeActivity`, EGL и OpenGL ES 2.0.
- Альбомная ориентация, обработка жизненного цикла окна и касаний.
- Чтение оригинального `main.pak`: XOR `0xF7`, проверка структуры, поиск ресурсов.
- Отдельный seekable-поток `AndroidPakFile`.
- Индексация `Image`, `Sound`, `Font` из настоящего `properties\\resources.xml`.
- Поиск изображения по ID из манифеста и загрузка PNG/JPEG/GIF (первый кадр GIF) через NDK `AImageDecoder`.
- Кэш GL-текстур и отрисовка двух настоящих ресурсов Mixed Bag: фона Quickplay и логотипа PvZ.
- Host-side тесты чтения PAK, потоковых операций и манифеста.

## Что увидишь при запуске

При корректно добавленном `main.pak` прототип должен открыть PAK, прочитать XML-манифест и попытаться отобразить фон и логотип. Это демонстрация технической цепочки загрузки ресурсов, а не меню и не игровой процесс. Android-сборка и запуск на реальном устройстве в этой среде не проверялись.

## Подготовка данных

В текущем комплекте `app/src/main/assets/main.pak` уже содержит `main.pak` из переданного Mixed Bag 1.0.4 (113 242 012 байт). SHA-256 файла: `53b8f292ce68a41755f128146cee6a94baf7a64ed63dc8bcf7effa905bf7e806`. Повторно копировать его не нужно. Не добавляй Windows EXE, DLL DirectX/BASS или Wine: этот проект их не запускает.

## Сборка в Android Studio

Требуется:
- Android Studio;
- Android SDK Platform 35;
- Android NDK 27.0.12077973;
- CMake 3.22.1;
- JDK 17.

1. Распакуй архив проекта.
2. Добавь `main.pak` по указанному выше пути.
3. Открой корневую папку проекта в Android Studio.
4. Дождись синхронизации Gradle и установки недостающих SDK-компонентов.
5. Выбери конфигурацию `app` и собери `Build > Make Project` или `Build > Build Bundle(s) / APK(s) > Build APK(s)`.
6. При успешной сборке APK обычно будет находиться в `app/build/outputs/apk/debug/app-debug.apk`.

Для ARM64 используется ABI `arm64-v8a`. Минимальная версия Android — API 30 из-за `AImageDecoder`.

## Проверка на компьютере без Android SDK

Из корня проекта:

```bash
bash tests/run_host_tests.sh /path/to/main.pak /path/to/resources.xml
```

Ожидаемые результаты:
- `AndroidPakFile stream test: PASS`
- `PAK archive test: PASS (3438 entries; resources.xml and 2 PNG assets validated)`
- `Resource manifest test: PASS (741 images, 176 sounds, 21 fonts)`

Это host-тесты отдельных компонентов, а не сборка APK.

## Чего пока нет

- Перенесённого игрового цикла, меню, поля, растений, зомби и логики уровней.
- Полного аналога `SexyAppFramework`, Win32-слоя и исходного `ResourceManager`.
- Проигрывания GIF-анимации (пока только первый кадр), шрифтов и reanimation.
- Android-аудио, музыки, сохранений и настроек.
- Применения Mixed Bag XDelta-патча к декомпилированному базовому исходному коду.
- Проверенного APK и тестирования на телефоне. В текущей среде нет Android SDK/NDK и Gradle.

Подробности и точный статус: `FINAL_STATUS_RU.md`, `PORT_STATUS_RU.md`, `HANDOFF_RU.md`.

## Этап 3 — AndroidResourceCatalog

The Android app now has a dedicated resource catalog layer. It loads the real
`properties\\resources.xml` from `main.pak`, owns the parsed manifest, and
resolves image IDs to concrete archive paths. `AndroidTextureCache` consumes
this catalog instead of duplicating manifest/path resolution. Host integration
tests exercise the catalog against the supplied Mixed Bag 1.0.4 PAK.

Run all available host checks (from the project root):

```bash
bash tests/run_host_tests.sh app/src/main/assets/main.pak /path/to/resources.xml
```

This still does not constitute an Android APK build or a playable game.
