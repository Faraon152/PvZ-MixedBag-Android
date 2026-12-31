# Журнал проекта: перенос Plants vs. Zombies Mixed Bag 1.0.4 на Android

**Дата среза:** 31.12.2026  
**Репозиторий:** `Faraon152/PvZ-MixedBag-Android`  
**Рабочая ветка:** `feature/m3.2-viewport`  
**Последний известный commit на момент подготовки журнала:** `4678aadce7fc5a292abf6f4582af1d752d24e75b`  
**Защищённая контрольная ветка:** `checkpoint/m0-ac52cde1` — не изменялась.  
**APK:** не собирался. Android C++ engine validation выполняется без упаковки APK.

> Важно: этот документ разделяет подтверждённые результаты, частично перенесённые механики и незавершённые задачи. Успешная компиляция не означает, что механика проверена на реальном устройстве.

---

## 1. Цель проекта

Цель — не просто запустить классическую Plants vs. Zombies с ресурсами Mixed Bag, а перенести на Android содержимое и игровую логику **Mixed Bag 1.0.4**:

- новые растения, зомби и их характеристики;
- атаки, снаряды, эффекты, взаимодействия и особые состояния;
- броню, повреждения, снятие частей и переходы анимаций;
- правила появления, веса выбора и состав волн;
- Quick Play и связанные режимы;
- колоды, гаджеты, перки и модификаторы;
- игровые экраны, сохранения и доступность контента;
- корректное игровое поле и отображение на широком экране, в том числе 16:9.

Главный критерий готовности — работающие игровые механики и содержимое мода, а не только логотип, меню или заменённые текстуры.

## 2. Архитектура Android-порта

В качестве основы выбран закреплённый upstream **PvZ-Portable**:

- репозиторий upstream: `wszqkzqk/PvZ-Portable`;
- закреплённая версия: `4b5f29c9e6b5897b53736c257638ba674776ff44`;
- это полноценная C++-реализация классического GOTY с Android-путём сборки;
- это не готовая реализация Mixed Bag: игровые изменения мода необходимо переносить отдельно.

Ранее существовавшая NativeActivity/OpenGL demo-оболочка не являлась полноценным игровым движком и не запускала основной игровой цикл LawnApp/Board/Plant/Zombie. Поэтому дальнейшая работа сосредоточена на настоящем PvZ-Portable engine, а не на отдельной демонстрационной оболочке.

Ветка `feature/m3.2-viewport` используется для работы. Защищённая ветка `checkpoint/m0-ac52cde1` должна оставаться нетронутой. APK до отдельного разрешения пользователя не собирать.

## 3. Проверка исходных файлов Mixed Bag

Пользовательский RAR был распакован полностью. Проверены оригинальный EXE, пропатченный EXE и два PAK-файла.

### 3.1. Контрольные суммы

| Файл | Размер | SHA-256 |
|---|---:|---|
| Оригинальный PlantsVsZombies.exe | 5 296 312 байт | `868f8e2bab0d6a7ef8afc4c5960c608eccef82bd086bd6e0c0e2670199a5ca45` |
| Пропатченный PlantsVsZombies(1).exe | 8 685 056 байт | `3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9` |
| Полный Mixed Bag main.pak | 113 242 012 байт | `53b8f292ce68a41755f128146cee6a94baf7a64ed63dc8bcf7effa905bf7e806` |
| main(1).pak из установленной папки | 45 525 168 байт | `80cb6a6e390ca08c080aeff07fc5ab879efe58859ae5f95ab6a837684db3f06f` |

### 3.2. Сравнение PAK

Полный Mixed Bag PAK из архива **побайтно совпадает** с PAK, который уже использовался Android-проектом. Повторный импорт не нужен.

| Метрика | Полный Mixed Bag PAK | PAK из установленной игры |
|---|---:|---:|
| Записей | 3 438 | 3 203 |
| Compiled reanimations | 190 | 146 |
| Compiled particles | 124 | 107 |
| Compiled всего | 314 | 253 |

Дополнительные результаты сравнения:

- общих путей: 2 424;
- одинаковых общих записей: 2 050;
- отличающихся общих записей: 374;
- только в полном Mixed Bag PAK: 1 014 записей;
- только в PAK установленной игры: 779 записей;
- в меньшем PAK отсутствуют 44 compiled reanimations и 17 compiled particle definitions, присутствующие в полном Mixed Bag PAK.

Вывод: 45,5-МБ PAK нельзя подменять им полный 113-МБ PAK в Android-проекте. По имеющимся данным нельзя уверенно определить, почему PAK из установленной папки отличается и какой именно файл использовался Windows-игрой.

## 4. Анализ пропатченного Windows EXE

Оба EXE — PE32 x86 GUI executable. Пропатченный файл имеет 9 секций вместо 4 у оригинального файла.

В пропатченном EXE найдены строки и идентификаторы Mixed Bag, в том числе:

- `Quick Play`, `QuickPlayScreen`;
- `GadgetDefinition`, `PerkDefinition`, `Deck`;
- `gDeckDefs`, `gGadgetDefs`, `gPerkDefs`, `gModifierDefs`;
- `gZombieAllowedLevels`, `gZombieDefs`, `gPlantDefs`;
- `BRICKHEAD_ZOMBIE`.

Найдены 38 строк с путями к исходным C++ translation units. Среди важных файлов: `Board.cpp`, `Challenge.cpp`, `Plant.cpp`, `Projectile.cpp`, `SeedPacket.cpp`, `PlayerInfo.cpp`, `SaveGame.cpp`, `GameSelector.cpp`, `QuickPlayScreen.cpp`, `Zombie.cpp`, `Deck.cpp`, `GadgetDefinition.cpp`, `PerkDefinition.cpp`.

Это доказывает присутствие в EXE соответствующих Mixed Bag-идентификаторов и кодовых подсистем. Но одни строки не раскрывают поведение функций и не доказывают, что эти механики уже перенесены в Android.

### 4.1. PDB, который может ускорить восстановление логики

В debug directory пропатченного EXE найден CodeView/RSDS путь к:

`LawnProject.pdb`

Требуемый GUID: `8dec6f3a-3d7e-4026-92e4-0ee990e17e70`  
Age: `743`

Сам PDB в присланном RAR отсутствовал. Нужен именно файл с совпадающими GUID и age. Если он недоступен, анализ продолжается по дизассемблированию и сопоставлению с исходниками PvZ-Portable; работа не должна останавливаться в ожидании PDB.

## 5. Восстановление таблиц определений Mixed Bag

Выполнен статический анализ прямых ссылок на строки таблиц в пропатченном EXE. Найдены candidate accessor routines, проверки индексов и шаги записей:

| Таблица | Адрес ссылки | Начало candidate routine | Проверка индекса | Размер записи |
|---|---:|---:|---:|---:|
| gPlantDefs | 0x48209D | 0x482060 | 0 <= index < 0x5C | 0x24 |
| gZombieDefs | 0x52CABC | 0x52CA30 | 0 <= index < 0x2C | 0x24 |
| gModifierDefs | 0x48E8BC | 0x48E830 | 0 <= index < 0x12 | 0x24 |
| gDeckDefs | 0x73ECFC | 0x73EC70 | рядом: 0 <= index <= 5 | 0x30 |
| gGadgetDefs | 0x73EE5C | 0x73EDD0 | рядом: 0 <= index <= 8 | 0x18 |
| gPerkDefs | 0x8398AC | 0x839820 | рядом: 0 <= index <= 0x0E | 0x1C |

Из этого следуют кандидатные размеры таблиц: 92 слота растений, 44 слота зомби, 18 модификаторов, 6 колод, 9 гаджетов и 15 перков.

**Ограничение:** это результаты статического анализа границ и шага записей, а не доказательство количества доступных в игре объектов. В таблицах могут быть зарезервированные, скрытые или неиспользуемые слоты. Нельзя создавать enum, характеристики или поведение на основе догадок.

Отдельно найдены ссылки на Quick Play и `MODIFIER_PORTALS`. Найденная функция вокруг адреса 0x426A90 похожа на инициализацию/регистрацию данных модификатора, но не раскрывает runtime-алгоритм порталов.

## 6. Добавленные инструменты анализа EXE

В репозиторий добавлены:

- `tools/audit_mixedbag_pe_xrefs.py` — небольшой анализатор PE32/i386 без внешних Python-зависимостей; ищет прямые абсолютные ссылки на выбранные строки в .rdata;
- `tools/test_mixedbag_pe_xrefs.py` — unit-тесты анализатора на синтетическом PE32: нахождение ссылки, отсутствие строки, отказ на неподходящем PE;
- workflow M3.2 дополнен запуском тестов и проверкой синтаксиса анализатора;
- `docs/MIXED_BAG_EXE_DEFINITION_TABLE_ANALYSIS_RU.md` — документ с найденными таблицами и ограничениями метода.

Инструмент не разрешает косвенные ссылки, хешированные имена и все варианты table-driven lookup. Адрес ссылки на строку не обязательно является началом функции.

## 7. Аудит анимаций Mixed Bag

Проведено сравнение декодированных Mixed Bag reanimation с vanilla XML из `source-fallback.zip`. Важная коррекция: прежний `ORIGINALS/main_original.pak` оказался дубликатом Mixed Bag PAK, а не ванильной базой. Для актуального сравнения используется vanilla source-fallback.

По подробному отчёту CI #34:

- Mixed Bag reanimations: 190;
- vanilla reanimations: 146;
- совпадающих имён: 144;
- отличающихся наборов среди совпадающих: 144 из 144;
- только в Mixed Bag: 46;
- только в vanilla: 2;
- добавлено tracks: 62;
- удалено tracks: 5;
- изменено tracks: 2 411;
- изменено keyframes: 386 689.

46 новых наборов анимаций включают растения/эффекты: Beet, BubbleShroom, BunnyChillyPepper, Buttercup, CandyPea, Chilly_Pepper, Explode-O-Nut, Fanilla, Fireworks, Iceburg, Lemonaid, MistShroom, Mortarshroom, Popcorn, Snowshroom, Springbean, StoolShroom, SweetPea, TomatoPult, VampShroom; зомби: Baseball, Black Football, Ice, Scout, Scout Fire, Summer, Tombstone, Trucker, Trucker Barrel, Vimpire, Winter; также окружение и служебные наборы.

Важные новые tracks:

- обычный zombie: `anim_bash`, `anim_brick`, `anim_screendoor_whitewater`;
- balloon: `anim_swim`, `anim_waterdeath`, `anim_waterpop`, ducky-tube и whitewater tracks;
- imp: `anim_dance`, `anim_eat_water`, `anim_idle`, `anim_land_water`, `anim_swim`, `anim_waterdeath` и водные attachment tracks;
- jack-in-the-box: `anim_swim`, `anim_waterdeath` и водные tracks;
- digger: `Zombie_digger_rise2` ... `Zombie_digger_rise6`;
- seashroom: aquarium-состояния;
- tanglekelp: наземные grab/idle tracks;
- sunflower/twinsunflower: дополнительные face, sleep, yawn и mouth/head tracks.

Анимационные различия доказывают наличие новых визуальных состояний, но сами по себе не доказывают новые атаки, урон, cooldown, spawn weights, коллизии или правила волн.

## 8. Что уже интегрировано в Android engine

### 8.1. Ресурсы и запуск

- Android-проект использует настоящий PvZ-Portable engine, а не только демонстрационную NativeActivity оболочку.
- Подключён полный Mixed Bag main.pak.
- Для части имён, которые ожидает базовый движок, добавлены resource alias mappings.
- Отдельные неподдерживаемые Zombatar-ресурсы не должны ошибочно трактоваться как доказательство отсутствия всех ресурсов мода.
- Ранее исправлялись конкретные проблемы загрузки ресурсов/первого запуска, в том числе source fallback для отсутствующего compiled LoadBar и alias для achievements portraits/icons.
- Историческая контрольная точка M0: build `ac52cde1`, с SHA-256 APK `9ea1e345258037ed78793d04c296dd1e518aa0114e75db3049b316776ace7b01`. Это историческая контрольная точка запуска, а не текущий Mixed Bag gameplay build.

### 8.2. M3.2 — wide viewport / Board

В ветке `feature/m3.2-viewport` имеется патч широкого viewport и Board. Workflow применяет этот патч и проверяет контракт движка. CI подтверждает применение патча и native C++ compilation.

Это **не равно** подтверждению правильного 16:9 отображения на реальном телефоне. Для этого необходима проверка на устройстве или достоверный визуальный тест. Также нельзя считать, что все проблемы геометрии игрового поля уже устранены только потому, что C++ компилируется.

### 8.3. Brickhead — вертикальный срез

В patcher добавлен вертикальный срез Brickhead:

- тип брони `HELMTYPE_BRICK = 10`;
- тип зомби `ZOMBIE_BRICKHEAD`;
- базовая инициализация;
- стадии повреждения брони;
- переключение изображений стадий;
- снятие брони;
- объявления/загрузка Brick images;
- hit Foley/sound;
- ZombieBrick particle и impact sound;
- тестовый spawn выключен.

Числа `HELM_HEALTH = 400`, `BODY_HEALTH = 270`, пороги стадий, стартовый уровень и связанные параметры остаются **временными/неподтверждёнными**. Spawn выключен, pick weight = 0. Поэтому нельзя говорить, что Brickhead полностью сбалансирован или естественно появляется в волнах.

### 8.4. Водные состояния Imp и Balloon Zombie

- Для Imp подключены `anim_eat_water` и `anim_land_water` с проверкой TrackExists и vanilla fallback.
- Для Balloon Zombie подключён визуальный `anim_waterpop` при потере шара на pool row, если track существует; иначе используется vanilla `anim_pop`.
- Эти интеграции опираются на найденные tracks и текущую структуру состояний движка. Точные условия исходного Mixed Bag EXE пока не восстановлены, поэтому эти изменения нельзя объявлять полным переносом оригинальной логики.

## 9. CI и проверка сборки

Последняя подтверждённая проверка на момент этого журнала:

- GitHub Actions run **#51**;
- run ID: `52870561552`;
- workflow: `M3.2 engine patch validation`;
- commit: `4678aadce7fc5a292abf6f4582af1d752d24e75b`;
- результат: **completed / success**;
- job `validate`: success.

В успешном run выполнены, среди прочего:

1. checkout integration repository и закреплённого engine;
2. установка Python;
3. применение prerequisite Android source patches;
4. применение M3.2 wide viewport и Board patch;
5. проверка синтаксиса patcher и идемпотентности;
6. применение Brickhead vertical-slice patch;
7. проверка идемпотентности Mixed Bag patch;
8. regression tests viewport, host и reanimation audit;
9. генерация reanimation delta report;
10. установка Android native compilation toolchain, SDK/NDK и Ninja;
11. настройка vcpkg dependencies;
12. **компиляция patched Android C++ engine без упаковки APK**;
13. проверка engine contract.

Ссылка на run: https://github.com/Faraon152/PvZ-MixedBag-Android/actions/runs/52870561552

Это подтверждает, что патчи применяются, тесты указанного набора проходят и C++ engine компилируется в CI. Это не подтверждает полное поведение Mixed Bag на устройстве.

## 10. Что НЕ готово

На дату журнала нельзя объявлять готовыми:

- полный набор новых растений и их атаки;
- полный набор новых зомби и их state machines;
- точные характеристики, урон, cooldown и взаимодействия;
- все новые снаряды и правила попаданий;
- Brickhead с подтверждёнными характеристиками и естественным появлением;
- правила волн, веса появления и ограничения уровней;
- Quick Play и его игровой цикл;
- колоды, гаджеты, перки и модификаторы;
- полную логику порталов;
- все экраны/сохранения/прогрессию Mixed Bag;
- подтверждённую на устройстве корректную геометрию 16:9;
- полное соответствие Android-порта Windows Mixed Bag 1.0.4.

Нынешний результат — работающая техническая база и отдельные вертикальные срезы/визуальные интеграции, но не полноценный порт игрового поведения Mixed Bag.

## 11. Следующие технические задачи

Приоритетный порядок:

1. **Разобрать таблицы определений EXE:** найти фактические адреса баз, понять, как инициализируются записи, извлечь enum order, поля и строки имён. Не подставлять догадки.
2. **Разобрать функции accessor и их callers:** проследить, как определения используются в выборе растений, spawn зомби, уровнях, волнах и Quick Play.
3. **Сопоставить изменения EXE с C++ классами:** Plant, Zombie, Projectile, Board, Challenge, SeedPacket, GameSelector, QuickPlayScreen, Deck, GadgetDefinition, PerkDefinition и SaveGame.
4. **Перенести механику блоками:** новые растения/снаряды, зомби/state machines, броня, модификаторы, волны, режимы, колоды/гаджеты/перки.
5. **Для каждой механики добавить тест:** host/unit tests, проверка compile contract, затем device gameplay test. Не считать анимацию доказательством атаки.
6. **Довести 16:9:** проверить Board coordinates, clipping, UI scale и non-fullscreen/window behavior на целевых разрешениях.
7. Только после завершения реализации и отдельного разрешения пользователя переходить к сборке APK.

### Полезные следующие направления статического анализа

- восстановить реальные таблицы по адресам/глобальным указателям и xrefs;
- исследовать RTTI/type descriptors и vtables;
- исследовать конструкторы/инициализаторы определений;
- искать строки идентификаторов и связи с таблицами;
- сопоставлять функции по машинному коду, а не только по строкам;
- при наличии точного PDB с GUID/age выше — использовать его для символов и типов.

## 12. Основные документы проекта

- `docs/UPLOADED_MIXEDBAG_EXE_PAK_AUDIT_RU.md` — аудит пользовательского архива, PAK и EXE.
- `docs/MIXED_BAG_EXE_DEFINITION_TABLE_ANALYSIS_RU.md` — адреса accessor-кандидатов, границы и stride таблиц.
- `docs/MIXED_BAG_REANIM_DELTA_FINDINGS_RU.md` — подробные отличия анимаций.
- `docs/MIXED_BAG_REANIMATION_INTEGRATION_MAP_RU.md` — карта интеграции анимаций.
- `docs/BALLOON_ZOMBIE_WATER_BEHAVIOR_AUDIT_RU.md` — аудит Balloon Zombie и водных состояний.
- `docs/MIXED_BAG_PORT_GAP_AUDIT_RU.md` — общая архитектура, аудит ресурсов и разрыв между ресурсами и логикой.
- `tools/audit_mixedbag_pe_xrefs.py` — инструмент PE xref analysis.
- `tools/test_mixedbag_pe_xrefs.py` — тесты инструмента.

---

## 13. Краткое резюме для независимого ревью

Проект уже прошёл этап выбора Android-движка, проверки полного Mixed Bag PAK, подтверждения Mixed Bag-кода в пропатченном GOTY EXE, аудита анимаций и первичного статического анализа таблиц определений. Добавлены инструменты анализа EXE и тесты. В Android engine есть M3.2 wide viewport/Board patch, Brickhead vertical slice с отключённым тестовым spawn, а также ограниченные визуальные интеграции водных анимаций Imp и Balloon Zombie. Последний CI #51 прошёл полностью, включая native C++ compilation без APK packaging.

Но полноценная логика Mixed Bag ещё не перенесена. В частности, новые атаки, все характеристики, поведение остальных зомби, волны, Quick Play, decks/gadgets/perks/modifiers требуют восстановления из EXE и реализации. Необходимо продолжать анализ и перенос по подтверждённым данным. Не объявлять работу законченной по факту наличия ресурсов, анимаций или успешной компиляции. APK не собирать до отдельного разрешения пользователя.
