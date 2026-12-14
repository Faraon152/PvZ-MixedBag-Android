> Обновление 14.12.2026: последняя контрольная точка и требования первой сборки описаны в `HANDOFF_RU.md` и `BUILD_APK_RU.md`. Текущий контейнер не имеет Android SDK/NDK/Gradle; APK не собирался.\n\n# Технический статус нативного порта PvZ Mixed Bag

## Что проверено на переданных файлах

### Декомпиляция

- README репозитория указывает Plants vs. Zombies **1.0.0.1051**.
- В архиве найдено **675** файлов `.c/.cpp/.h/.hpp`.
- `main.cpp` использует `WinMain`, `HINSTANCE` и запускает `LawnApp`.
- `SexyAppFramework/Common.h` напрямую включает `windows.h`, `shellapi.h`, `mmsystem.h`.
- `PakLib/PakInterface.cpp` использует Win32 memory mapping и файловые API.
- В коде встречаются Win32 таймеры, потоки/события и оконные API, а также DirectDraw, Direct3D 8, DirectSound и COM.
- В `LawnApp::Init()` загружаются `properties\\resources.xml`, ресурсы, профиль, музыка и звуковая система.
- В `SexyAppBase.cpp` найден вызов `gPakInterface->AddPakFile("main.pak")`.

### Архив Mixed Bag 1.0.4

- `main.pak`: **113 242 012 байт**.
- После XOR-декодирования каждого байта ключом `0xF7` заголовок имеет magic `0xBAC04AC0`, version `0`.
- Таблица содержит **3 438** записей.
- Конец таблицы: смещение **154 995**.
- Сумма размеров ресурсов: **113 087 017 байт**.
- Смещение конца таблицы плюс сумма ресурсов точно равно длине файла. Это подтверждает корректность разбора таблицы и раскладки данных.
- Распределение по первому каталогу: `reanim` 2 310; `images` 431; `compiled` 314; `sounds` 187; `particles` 145; `data` 44; `properties` 7.
- Найден `properties\\resources.xml` размером 64 154 байта; после декодирования файл начинается с корректного XML `<?xml version="1.0"?>`.
- Сравнение `resources.xml` декомпиляции и Mixed Bag: 650 уникальных ID в базовом манифесте, 970 в манифесте Mixed Bag; 322 ID присутствуют только в Mixed Bag, 2 базовых ID отсутствуют в Mixed Bag. Полный список находится в `docs/resource_manifest_diff.json`.

### Патчи

Инструкция Mixed Bag указывает `GOTY.xdelta` для Steam, `EA.xdelta` для EA и `OG.xdelta` для оригинальной версии. В окружении не найден исполняемый xdelta-инструмент, поэтому патч не применялся. Размер EXE сам по себе не доказывает соответствие патчу.

## Что реализовано в этом рабочем проекте

- Android NativeActivity и EGL/OpenGL ES 2.0 host.
- Обработка жизненного цикла окна и фокуса.
- Масштабирование касаний в логическое поле 800×600.
- Новый отдельный Android PAK reader, который не зависит от Win32 `PakInterface`.
- Добавлен `AndroidPakFile`: seekable-поток отдельного PAK-ресурса с `read/readItems/seek/tell/getc/eof`; каждый поток владеет своим буфером, поэтому чтения разных игровых подсистем не конкурируют за общий курсор `AAsset`.
- Добавлены host-side unit tests для чтения, перемещения позиции, границ файла и EOF; тесты пройдены.
- Проверка magic/version, ограничений размеров, конечного маркера, переполнений, дубликатов путей и совпадения суммарного размера данных.
- Чтение отдельного ресурса с XOR `0xF7`.
- При старте приложения выполняется smoke-read `properties\\resources.xml`, если `main.pak` добавлен в APK assets.
- `AndroidPakArchive.cpp` отдельно проверен на синтаксис C++17 с временными заглушками Android Asset API. Это не заменяет сборку Android NDK и запуск на устройстве.

## Что ещё не сделано

- Не перенесены `LawnApp`, `SexyAppBase` и игровой цикл.
- Нет рендеринга спрайтов, текстур, шрифтов и reanimation.
- `AndroidPakFile` пока не подключён к старому `p_fopen`/`PakInterface`: тот API жёстко завязан на Win32-типы и должен быть заменён отдельным Android-совместимым интерфейсом на следующем этапе.
- Нет аудиобэкенда Android.
- Не перенесены профили, сохранения и системные настройки.
- Не перенесена логика Mixed Bag из бинарного XDelta-патча.
- Не собран и не проверен APK на устройстве.

## Ограничение исходного репозитория

В исходном `AGENTS.md` указано, что референсный репозиторий разрешено только статически изучать; его сборка, компиляция и линковка запрещены. Поэтому исходное дерево не модифицируется и не собирается. Android-порт развивается в отдельной папке.

## Следующий технический этап

Подключить Android-ресурсный поток к адаптированному файловому API игры, затем изучать и переносить `SexyAppBase`/`Graphics`/`MemoryImage`/`WidgetManager`. Самый большой риск - не PAK: это перенос DirectDraw/Direct3D рендеринга, оконного цикла и зависимых от Win32 классов.
- В Gradle добавлено `noCompress += ['pak']`, чтобы Android AssetManager мог эффективно выполнять произвольный seek внутри большого PAK.

## Обновление 14.12.2026 — первый этап файлового API

- `AndroidPakFile` дополнен `ungetc()` и `gets()` для XML-парсера и других текстовых потоков.
- Текстовый `getc()/gets()` пропускает `CR` (`\\r`), как оригинальный `PakInterface::FGetC/FGetS`; бинарные `read()/readItems()` не меняют байты.
- Добавлен host-only тестовый стенд с заглушкой Android `AAssetManager`. Он позволяет проверять настоящий `AndroidPakArchive.cpp` на компьютере без NDK, не затрагивая запрещённую к сборке референсную декомпиляцию.
- Проверка реального `main.pak` прошла: 3 438 записей; `properties\\resources.xml` прочитан C++-парсером, размер 64 154 байта, XML начинается с `<?xml`.
- Тесты потоковых операций прошли: чтение, seek, EOF, CRLF, `ungetc`, `gets`.

Команда для повторения host-side проверок (путь к `main.pak` передаётся аргументом):

```bash
tests/run_host_tests.sh /path/to/main.pak
```

Это не Android NDK-сборка и не APK. В текущей среде Android SDK/NDK не обнаружены. Следующая задача — определить Android-совместимый файловый API для `LawnApp`/`XMLParser`/`ResourceManager`, включая перечисление ресурсов и доступ к файлам сохранений; после этого можно начинать графический backend.

### Подготовка графического этапа

- В `main.pak` найдено 741 объявление `Image`, 176 `Sound` и 21 `Font` в `properties\\resources.xml`.
- По текущему JSON-индексу PAK насчитывается 2 852 файла `.png`, 49 `.jpg` и 8 `.gif` во всём архиве; это количество файлов по расширению, а не число объявлений `Image` в XML.
- Прослежена цепочка загрузки: `ResourceManager::DoLoadImage()` → `SexyAppBase::GetSharedImage()` → `SexyAppBase::GetImage()` → `ImageLib::GetImage()` → `p_fopen`.
- `ImageLib::GetImage()` при отсутствии расширения ищет TGA/JPG/PNG/GIF/JPEG2000. Для первого Android image decoder рационально начать с PNG, но сохранить alpha-композицию и атрибуты изображения из XML.
- Подробности: `docs/ANDROID_IMAGE_PIPELINE_RU.md`.

## Обновление 14.12.2026 — этап 2: PNG + OpenGL ES sprite pipeline (код добавлен, Android-сборка не проверена)

- Добавлен `AndroidPngImage` на базе NDK `AImageDecoder`: PNG bytes -> RGBA_8888, с учётом row stride.
- Добавлен `GlesSpriteRenderer`: ES 2.0 shaders, upload RGBA texture, draw textured quad, логическое поле 800×600 с сохранением пропорций.
- В `native-lib.cpp` добавлена загрузка и показ настоящих ресурсов Mixed Bag: `images\\quickplay\\quickplay_main_bg.png` и `images\\PvZ_Logo_.png`.
- Добавлено освобождение GL ресурсов при `APP_CMD_TERM_WINDOW` и повторное создание при восстановлении окна.
- `minSdk` поднят до 30, так как NDK AImageDecoder доступен с API 30; добавлена линковка `jnigraphics`.
- Host-side тесты повторно прошли: AndroidPakFile PASS; PAK archive PASS (3438 entries), включая PNG signature и размеры quickplay background 1923×925 и PvZ logo 700×281.
- Android SDK/NDK/Gradle в текущей среде отсутствуют. Android сборка, APK и физическое устройство НЕ проверены. См. `HANDOFF_RU.md` и `docs/ANDROID_IMAGE_PIPELINE_RU.md`.

## Продолжение 14.12.2026 — усиление host-проверок

- Добавлен отдельный `resource_manifest_unit_test`: проверка `SetDefaults` (путь и ID-префикс), нормализации разделителей, поиска по типу/ID, игнорирования неизвестных тегов, а также отказа на отсутствующих атрибутах и дублирующихся ID.
- `tests/run_host_tests.sh` теперь запускает эти unit-тесты автоматически, даже если исходный `main.pak` не передан.
- В `AndroidTextureCache` проверка расширения PNG сделана нечувствительной к регистру (`.png`/`.PNG`), чтобы регистр имени файла в PAK не приводил к ложному отказу декодера.
- Повторный запуск `bash tests/run_host_tests.sh` в текущей рабочей копии: `AndroidPakFile stream test: PASS`, `Resource manifest unit tests: PASS`.
- В переданном handoff ZIP нет `main.pak` и отдельного `resources.xml`, поэтому повторная проверка полного архива и фактического Mixed Bag manifest в этой сессии пропущена. Ранее записанные результаты 3438/741/176/21 остаются историческими результатами предыдущего запуска, а не новым тестом в этой сессии.
- Android SDK/NDK/Gradle по-прежнему не доступны в среде; APK не собирался.


## Продолжение 14.12.2026 — расширение декодера изображений

- Пайплайн переведён с PNG-only вызова на общий `decodeAndroidImageRgba` через NDK `AImageDecoder`.
- `AndroidTextureCache` разрешает `.png`, `.jpg`, `.jpeg`, `.gif` (регистр расширения не важен). Для GIF пока используется только первый кадр; полноценного проигрывателя анимации нет.
- Добавлены защитные лимиты до выделения памяти: 64 МиБ на закодированный файл, 16 384 px на сторону и 64 Мп на декодированное изображение.
- Host-тест `pak_archive_host_test` расширен: проверяет настоящие JPEG и GIF байты наряду с XML и двумя PNG.
- Повторный запуск `bash tests/run_host_tests.sh app/src/main/assets/main.pak /tmp/pvz_resources.xml`: AndroidPakFile PASS; Resource Manifest unit tests PASS; PAK archive PASS (XML/PNG/JPEG/GIF); Resource Manifest PASS (741 images, 176 sounds, 21 fonts).
- Ограничение: это подтверждает корректное чтение сжатых данных из PAK и расширение Android-кода, но не доказывает, что `AImageDecoder`/OpenGL успешно работают на конкретном устройстве. Android SDK/NDK/Gradle в рабочей среде не обнаружены; APK по-прежнему не собран.

## Продолжение 14.12.2026 — этап 3: единый каталог ресурсов

- Добавлен `AndroidResourceCatalog`: отдельный слой между PAK-архивом, `resources.xml` и потребителями ресурсов.
- Каталог сам загружает `properties\\resources.xml`, строит манифест и предоставляет поиск ресурсов и разрешение логического image ID в реальный путь PAK.
- `AndroidTextureCache` теперь получает каталог, а не самостоятельно дублирует логику поиска пути/расширения.
- `native-lib.cpp` переведён на новый каталог; количество Image/Sound/Font берётся из него.
- Добавлен интеграционный host-тест каталога на настоящем `main.pak`: проверены 741 Image, 176 Sound, 21 Font, разрешение фона QuickPlay и логотипа, а также корректная ошибка для неизвестного ID.
- Во время интеграции обнаружено, что ID из XML имеют префикс `IMAGE_` из `SetDefaults`; оставлены именно реальные ID `IMAGE_QUICKPLAY_BACKGROUND` и `IMAGE_PVZ_LOGO`.
- Повторная команда `bash tests/run_host_tests.sh app/src/main/assets/main.pak /tmp/pvz_resources.xml`: AndroidPakFile PASS; Resource Manifest unit tests PASS; PAK archive PASS (3438); Resource catalog integration PASS; Resource Manifest PASS (741/176/21).
- Это host-проверка C++ слоя каталога и настоящего PAK. Android NDK/Gradle-сборка и запуск на устройстве не выполнялись; полноценный игровой движок, reanimation и игровые сцены не реализованы.
