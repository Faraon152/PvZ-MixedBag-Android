# Первая сборка APK

## Что именно получится

Текущая сборка — нативный Android-прототип. Он открывает настоящий `main.pak`, читает `properties\\resources.xml`, индексирует ресурсы и выводит фон Quickplay и логотип через OpenGL ES 2.0. Это **ещё не полноценная Plants vs. Zombies**: игровое поле, растения, зомби, волны, звук, reanimation и игровые меню не перенесены.

## Требования

- Android Studio (актуальная стабильная версия).
- JDK 17 (Android Studio может использовать встроенный JBR).
- Android SDK Platform 35.
- Android SDK Build-Tools (установить предлагаемую Android Studio версию).
- Android NDK `27.0.12077973`.
- CMake `3.22.1`.
- Gradle `8.7` (Android Gradle Plugin `8.6.1`).

## Сборка через Android Studio

1. Распаковать весь архив проекта в доступную для записи папку.
2. Открыть в Android Studio именно корневую папку `PvZ_MixedBag_Android_Native_Starter` (там, где `settings.gradle`).
3. Если Android Studio спросит Gradle JDK, выбрать встроенный JDK 17 либо установленный JDK 17.
4. В SDK Manager установить Android SDK Platform 35, NDK `27.0.12077973` и CMake `3.22.1`.
5. Для Gradle выбрать версию 8.7. Если wrapper отсутствует, выбрать локальный Gradle 8.7 или позволить Android Studio настроить Gradle distribution.
6. Дождаться Gradle Sync.
7. Выполнить **Build → Build Bundle(s) / APK(s) → Build APK(s)**.
8. Debug APK должен появиться здесь: `app/build/outputs/apk/debug/app-debug.apk`.

## Сборка из терминала

Из корня проекта:

```bash
bash tools/check_android_build_env.sh
bash tools/build_debug_apk.sh
```

Либо напрямую:

```bash
gradle :app:assembleDebug
```

## Установка на ARM64-телефон

```bash
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

Если приложение не стартует, получить журнал:

```bash
adb logcat -c
adb shell monkey -p org.example.pvz.nativeport 1
adb logcat -d -s pvz-native
```

## Проверки до Android-сборки

Host-side тесты (не заменяют NDK build):

```bash
TMPDIR=/tmp bash tests/run_host_tests.sh app/src/main/assets/main.pak /tmp/pvz_resources.xml
```

Ожидается:
- AndroidPakFile stream test: PASS
- Resource manifest unit tests: PASS
- PAK archive test: PASS (3438 entries)
- Resource catalog integration test: PASS
- Resource manifest test: PASS (741 images, 176 sounds, 21 fonts)

## Оригиналы

`ORIGINALS/` содержит исходный ZIP Mixed Bag и отдельный `main_original.pak`. Рабочий `app/src/main/assets/main.pak` сверяется по SHA-256 перед сборкой. Не редактировать файлы в `ORIGINALS/`.
