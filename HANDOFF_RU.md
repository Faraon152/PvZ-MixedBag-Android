# Передача проекта — PvZ Mixed Bag Android

Контрольная точка: 14.12.2026, финальный handoff текущего прототипа (Stage 3).

## Цель

Нативный Android-порт Plants vs. Zombies: Mixed Bag 1.0.4 для ARM64, без Wine и эмуляции Windows.

## Входные материалы пользователя

- `PlantsVsZombies-decompilation-master.zip` — справочная декомпиляция; её исходное дерево не собирать и не менять согласно её `AGENTS.md`.
- `mixed-bag-1.0.4.zip` — содержит `main.pak` и патчи OG/EA/GOTY.
- `windows_bin_x86_64.zip` — DeltaPatcher и changelog, это не игровой EXE.
- `PvZ_MixedBag_Android_Native_Starter.zip` — Android-каркас.
- Архив перевода Kabachok загружен, но пока не интегрирован.

## Текущая реализация

### Stage 1 — PAK reader

- Android NativeActivity + EGL/OpenGL ES 2.0 host.
- PAK reader с XOR `0xF7`, magic `0xBAC04AC0`, version 0.
- Seekable `AndroidPakFile`, host-тесты чтения, EOF, CRLF, ungetc, gets.
- Проверка PAK: 3438 записей; `resources.xml` 64154 байта.

### Stage 2 — PNG/OpenGL ES

- `AndroidPngImage` на NDK `AImageDecoder`.
- `GlesSpriteRenderer` на OpenGL ES 2.0.
- Текущий прототип загружает quickplay background и PvZ logo.
- Код написан, но APK не собран и на Android-устройстве не проверен.

### Stage 3 — ResourceManifest

- `AndroidResourceManifest` индексирует Image/Sound/Font из фактического `resources.xml`.
- Поддерживает `Resources`, `SetDefaults`, ID prefix, пути.
- Ресурсы Image загружаются по ID `IMAGE_QUICKPLAY_BACKGROUND` и `IMAGE_PVZ_LOGO`, путь извлекается из XML; расширения проверяются по наличию в PAK.
- Host-тесты подтвердили 741 Image, 176 Sound, 21 Font и два ID/пути.
- Кэш текстур добавлен в Android-код, но не проверен Android-сборкой/устройством.
- В `native-lib.cpp` логируется размер индекса ресурсов.

## Повторяемые тесты

```bash
bash tests/run_host_tests.sh /path/to/main.pak /path/to/resources.xml
```

Последняя фактическая проверка:

```text
AndroidPakFile stream test: PASS
PAK archive test: PASS (3438 entries; resources.xml and 2 PNG assets validated)
Resource manifest test: PASS (741 images, 176 sounds, 21 fonts)
```

Эти тесты выполняются на host-компьютере. Они не являются Android NDK-сборкой.

## Что НЕ готово

- APK не собран.
- Не проверены Android NDK/CMake/Gradle build и запуск на устройстве.
- Не реализован полноценный игровой цикл, меню, Board, Plant, Zombie, Projectile.
- Не реализован оригинальный SexyAppFramework.
- Нет полного XMLParser/ResourceManager, кеша текстур, шрифтов, звука, reanimation.
- Нет логики Mixed Bag из XDelta: патчи не применялись, нужный оригинальный EXE для соответствующего патча не предоставлен.
- Текущий рендерер показывает только две текстуры, не игровую сцену.

## Среда

Ожидаемая локальная сборка: Android SDK Platform 35, NDK 27.0.12077973, CMake 3.22.1, JDK 17, Gradle 8.7. В рабочем контейнере SDK/NDK/Gradle отсутствуют; Gradle Wrapper не включён.

## Следующие задачи

1. Получить/проверить реальную Android-сборку с SDK/NDK; исправить compile/link issues.
2. На телефоне проверить EGL, PNG decode, alpha, ориентацию текстур, lifecycle.
3. Довести и проверить texture cache на Android; добавить лимиты/учёт GPU-памяти.
4. Расширить XML parser / resource manager под остальные элементы/атрибуты реального формата.
5. Изучить reanim JSON/stream formats и сделать animation runtime.
6. Перенести необходимые части SexyAppFramework в отдельный Android слой.
7. Перенести игровой цикл и системы Lawn.
8. Разобраться с корректным применением подходящего XDelta к принадлежащему пользователю оригинальному EXE и восстановлением изменений Mixed Bag.
9. Интегрировать звук, сохранения, ввод, lifecycle, настройки и оптимизацию.
10. Собрать Release APK и провести тестирование на ARM64 устройстве.

## Вводная фраза для нового диалога

«Продолжаем PvZ Mixed Bag Android со Stage 3. Прочитай HANDOFF_RU.md и docs/ANDROID_RESOURCE_MANIFEST_RU.md. Продолжай с проверки Android-сборки, затем расширяй resource/texture manager. Не заявляй о собранном APK или проверке на телефоне без реального выполнения.»


## Финальная сводка

См. `FINAL_STATUS_RU.md`: там зафиксированы проверенные host-тесты, отсутствие Android APK/device validation и точные шаги первой сборки. Текущий проект — демонстрационный ресурсно-графический прототип, не полноценная игра.


## Обновление 14.12.2026 — подготовка к первой Android-сборке

- Повторно выполнены host-тесты на текущей рабочей копии с включённым настоящим `main.pak`: все 5 проверок прошли.
- Проверен SHA-256 рабочего `main.pak`: `53b8f292ce68a41755f128146cee6a94baf7a64ed63dc8bcf7effa905bf7e806`; оригиналы в `ORIGINALS/` сохранены.
- `targetSdk` обновлён до 35; `versionName` обновлён до `0.5-build-ready-prototype`.
- Добавлены `tools/check_android_build_env.sh`, `tools/build_debug_apk.sh` и подробная `BUILD_APK_RU.md`.
- В текущем контейнере обнаружены Java 21 и CMake, но нет Android SDK, NDK и Gradle; сетевой доступ к Gradle distribution недоступен. Поэтому NDK/Gradle compile и APK здесь не выполнены.
- Проект подготовлен для открытия в Android Studio и начала первой сборки после установки указанных SDK/NDK/CMake/Gradle компонентов. Это не означает, что APK уже собран или что игра полностью портирована.
