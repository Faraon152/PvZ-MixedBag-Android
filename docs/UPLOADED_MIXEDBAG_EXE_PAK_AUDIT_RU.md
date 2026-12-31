# Аудит файлов Mixed Bag 1.0.4 из пользовательского архива

Ветка: feature/m3.2-viewport. Исходные бинарные файлы в репозиторий не добавлялись; сохранены только технические результаты и контрольные суммы.

## 1. Проверенные входные файлы

RAR5 распакован через libarchive. Все четыре записи извлечены полностью, размеры совпали с каталогом архива.

| Файл | Размер, байт | SHA-256 |
|---|---:|---|
| PlantsVsZombies.exe (оригинал) | 5 296 312 | 868f8e2bab0d6a7ef8afc4c5960c608eccef82bd086bd6e0c0e2670199a5ca45 |
| PlantsVsZombies(1).exe (патченный) | 8 685 056 | 3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9 |
| main.pak (Mixed Bag) | 113 242 012 | 53b8f292ce68a41755f128146cee6a94baf7a64ed63dc8bcf7effa905bf7e806 |
| main(1).pak (из папки установленной игры) | 45 525 168 | 80cb6a6e390ca08c080aeff07fc5ab879efe58859ae5f95ab6a837684db3f06f |

Оригинальный Mixed Bag main.pak совпадает побайтно с PAK, который уже использовался в Android-проекте. Повторно импортировать его не нужно.

## 2. Сравнение двух PAK

Оба файла проходят проверку заголовка PopCap PAK, XOR 0xF7, каталога и суммарной длины payload.

| Метрика | Mixed Bag PAK | PAK из установленной игры |
|---|---:|---:|
| Записей всего | 3 438 | 3 203 |
| Compiled reanimations | 190 | 146 |
| Compiled particles | 124 | 107 |
| Compiled всего | 314 | 253 |
| Общих путей | 2 424 | 2 424 |

Сопоставление по нормализованному пути:
- только в Mixed Bag PAK: 1 014 записей;
- только в PAK установленной игры: 779 записей;
- общих записей: 2 424;
- общих записей с одинаковыми байтами: 2 050;
- общих записей, отличающихся по байтам: 374.

Среди 374 изменённых общих записей: 250 compiled-файлов, 96 PNG, 20 TXT, 6 JPG, 1 XML и 1 MO3. Побайтовое отличие не означает автоматически изменение игрового поведения.

### 2.1. Критически важное отличие

В PAK из установленной игры отсутствуют 44 compiled reanimation и 17 compiled particle definitions, которые присутствуют в полном Mixed Bag PAK. Среди отсутствующих анимаций:
- растения: Beet, BubbleShroom, BunnyChillyPepper, Buttercup, CandyPea, Chilly_Pepper, Fanilla, Mortarshroom, Popcorn, Snowshroom, Springbean, TomatoPult, VampShroom и другие;
- зомби: Zombie_baseball, Zombie_blackfootball, Zombie_ice, Zombie_scout, Zombie_scout_fire, Zombie_summer, Zombie_tombstone, Zombie_trucker, Zombie_trucker_barrel, Zombie_vimpire, Zombie_winter и другие.

По манифестам: Mixed Bag PAK содержит 938 типизированных объявлений ресурсов, PAK установленной игры — 879. 309 имён resource ID из Mixed Bag отсутствуют в манифесте установленного PAK; 250 имён ID присутствуют только в манифесте установленного PAK.

Следовательно, 45,5-МБ файл из установленной папки не является побайтной копией и не содержит полного набора ресурсов Mixed Bag 1.0.4. Его нельзя подменять им полный 113-МБ Mixed Bag PAK в Android-проекте. По имеющимся файлам нельзя однозначно определить, почему он находится в установленной папке и какой PAK реально загружался при запуске Windows-игры.

## 3. Проверка EXE

Оба файла являются PE32 x86 GUI executables.

Оригинальный EXE: 4 секции, PE timestamp 08.10.2008, размер образа 0x00204000.

Патченный EXE: 9 секций, PE timestamp 20.11.2026, размер образа 0x0092A000, компоновщик MSVC 14.44.

Патченный EXE содержит строки Mixed Bag, включая Quick Play, QuickPlayScreen, GadgetDefinition, PerkDefinition, Deck, gDeckDefs, gGadgetDefs, gPerkDefs, gModifierDefs, gZombieAllowedLevels, gZombieDefs, gPlantDefs и BRICKHEAD_ZOMBIE.

В строках путей к исходным translation units обнаружено 38 файлов проекта Mixed Bag. Среди них Board.cpp, Challenge.cpp, Plant.cpp, Projectile.cpp, SeedPacket.cpp, PlayerInfo.cpp, SaveGame.cpp, GameSelector.cpp, QuickPlayScreen.cpp и Zombie.cpp, а также Deck.cpp, GadgetDefinition.cpp и PerkDefinition.cpp.

Это подтверждает, что EXE содержит кодовую базу Mixed Bag и отдельные подсистемы, важные для переноса. Список translation units не доказывает, какие конкретно функции изменены. Для этого нужны символы PDB или дальнейшее сопоставление машинного кода.

## 4. Найденный PDB

В CodeView/RSDS debug directory патченного EXE записан путь:

C:\Users\logan\OneDrive\Desktop\Dev\Projects\PvZ Mixed Bag\Debug\LawnProject.pdb

Идентификатор PDB: GUID 8dec6f3a-3d7e-4026-92e4-0ee990e17e70; age 743.

Файл PDB не находился в присланном RAR. Нужен именно PDB с этим GUID и age; произвольный PDB из другой сборки не подойдёт. Если он существует, он даст имена функций, типы и привязки исходников и заметно ускорит точный перенос.

## 5. Вывод и следующий шаг

1. Полный Mixed Bag PAK уже есть в Android-проекте, и его SHA-256 совпадает с присланным оригиналом.
2. Пропатченный EXE подтверждает наличие логики Quick Play, Decks, Gadgets, Perks, Modifiers и новых идентификаторов растений/зомби, включая Brickhead.
3. PAK из установленной папки не содержит полный набор ресурсов Mixed Bag. Пока не установлено, что именно этот файл реально использовала Windows-игра.
4. Следующий самый ценный артефакт — LawnProject.pdb с указанными GUID и age. Если PDB недоступен, дальнейшая работа продолжается по статическому анализу EXE и сопоставлению с исходниками PvZ-Portable.

APK не собирался. Защищённая ветка checkpoint/m0-ac52cde1 не затрагивалась.