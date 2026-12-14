> Обновление 14.12.2026: последняя контрольная точка и требования первой сборки описаны в `HANDOFF_RU.md` и `BUILD_APK_RU.md`. Текущий контейнер не имеет Android SDK/NDK/Gradle; APK не собирался.\n\n# Финальный статус контрольной точки — PvZ Mixed Bag Android

Дата: 14.12.2026  
Версия исходного прототипа: Stage 3 / resource manifest + texture cache

## Результат

Подготовлен отдельный Android-проект на C++17 с NativeActivity, NDK, EGL и OpenGL ES 2.0. Реализована и проверена на компьютере базовая цепочка чтения реального архива Mixed Bag: PAK → `resources.xml` → индекс ресурсов. В Android-коде добавлена загрузка двух PNG-ресурсов по ID из манифеста и их отрисовка.

**Это финальная контрольная точка текущей сессии, но не финальная версия игры.** Полноценный нативный порт не завершён. Называть этот результат готовой PvZ или выдавать его за APK было бы неправильно.

## Что подтверждено тестами

Команда:

```bash
bash tests/run_host_tests.sh /mnt/data/main.pak /mnt/data/resources.xml
```

Результат фактического запуска:

```text
AndroidPakFile stream test: PASS
PAK archive test: PASS (3438 entries; resources.xml and 2 PNG assets validated)
Resource manifest test: PASS (741 images, 176 sounds, 21 fonts)
```

Проверенные данные исходного архива:
- `main.pak`: 113 242 012 байта.
- 3 438 записей PAK.
- `properties\\resources.xml`: 64 154 байта.
- В манифесте: 741 Image, 176 Sound, 21 Font.
- Ресурсные ID прототипа: `IMAGE_QUICKPLAY_BACKGROUND`, `IMAGE_PVZ_LOGO`.

## Что находится в проекте

- `app/src/main/cpp/AndroidPakArchive.*` — чтение каталога и данных PAK.
- `app/src/main/cpp/AndroidPakFile.*` — поток отдельного ресурса с seek/read.
- `app/src/main/cpp/AndroidResourceManifest.*` — индекс Image/Sound/Font по `resources.xml`.
- `app/src/main/cpp/AndroidPngImage.*` — декодирование изображения через NDK `AImageDecoder`.
- `app/src/main/cpp/AndroidTextureCache.*` — GL-кэш текстур; текущая реализация кэша пропускает только PNG.
- `app/src/main/cpp/GlesSpriteRenderer.*` — OpenGL ES 2.0 textured quad.
- `app/src/main/cpp/native-lib.cpp` — NativeActivity, EGL, ввод и демонстрационная сцена.
- `tests/` — host-side тесты.
- `docs/` — анализ PAK, манифеста и image pipeline.

## Что не удалось подтвердить в этой среде

В окружении не обнаружены Android SDK, Android NDK и Gradle. Поэтому:
- APK не собран;
- CMake/NDK сборка Android не проверена;
- запуск на ARM64-телефоне не проверен;
- работа GL-кэша на устройстве не подтверждена.

Host-тесты не проверяют Android-специфичные части `AImageDecoder`, EGL и OpenGL ES.

## Что нужно, чтобы получить APK

1. Установить Android Studio, SDK Platform 35, NDK 27.0.12077973, CMake 3.22.1 и JDK 17.
2. Положить собственный `main.pak` в `app/src/main/assets/main.pak`.
3. Открыть проект в Android Studio и выполнить Gradle Sync.
4. Собрать модуль `app`.
5. Если сборка завершится ошибкой, исправить сообщения CMake/NDK/Gradle и повторить сборку.
6. Установить APK на ARM64-устройство и проверить запуск, декодирование изображений, alpha, ориентацию текстур, сворачивание/возврат приложения.

## Что требуется для полноценной игры

Это отдельная большая работа, не сводящаяся к сборке текущего проекта:
- адаптация Win32 и `SexyAppFramework`;
- перенос игрового цикла и систем Lawn;
- полноценный ResourceManager, шрифты, все форматы изображений и reanimation;
- графические эффекты и точное соответствие оригинальному рендерингу;
- звук, музыка, ввод, сохранения;
- анализ и перенос изменений Mixed Bag из соответствующего XDelta-патча;
- длительное тестирование уровней на ARM64.

Исходная декомпиляция в рамках её `AGENTS.md` использовалась только для статического изучения и не собиралась/не изменялась.

## Передача в новый диалог

Начинать следует с этой папки и `FINAL_STATUS_RU.md`. Следующий практический шаг — открыть проект в Android Studio, добавить `main.pak`, выполнить Gradle Sync и получить первую реальную сборку. Не начинать заново анализ PAK и не считать host-тесты доказательством работоспособности APK.

## Дополнение после передачи проекта

В текущей рабочей копии усилены host-тесты манифеста: `SetDefaults`, префиксы ID, нормализация путей, неизвестные теги, обязательные атрибуты и дубликаты. Проверка PNG-расширения в texture cache теперь не зависит от регистра. Запуск без игровых данных подтвердил `AndroidPakFile stream test: PASS` и `Resource manifest unit tests: PASS`. Архив handoff не содержит `main.pak`/`resources.xml`, поэтому полный тест архива в этой сессии не повторялся. Android APK не собирался.


## Последнее обновление

Добавлена поддержка JPEG и GIF на уровне выбора формата и вызова системного NDK-декодера. GIF пока отображается одним первым кадром. Host-проверки PAK/XML/PNG/JPEG/GIF и ресурсного манифеста пройдены. Android APK всё ещё не собран и не проверен на телефоне.
