# Мастер-индекс порта PvZ: Mixed Bag 1.0.4 (Android)

**Рабочая ветка:** `feature/m3.2-viewport` (`main` и `checkpoint/m0-ac52cde1` не изменяются, сборка APK — только на Этапе 7 после явного разрешения пользователя).
**Исходный патченный EXE:** `PlantsVsZombies(1).exe` (`8,685,056` B, SHA-256 `3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9`).

## 1. Документация и проверенные карты (`docs/`)

| Файл | Содержание |
| --- | --- |
| `MIXED_BAG_VERIFIED_EXE_DATA_RU.md` | SHA-256, секции PE32, 6 таблиц определений и `gZombieAllowedLevels` |
| `MIXED_BAG_CALLGRAPH_AND_MODIFIERS_RU.md` | Общий граф вызовов 6 таблиц и разбор модификаторов |
| `MIXED_BAG_MODIFIERS_AND_DECKS_ANALYSIS_RU.md` | Анализ 9 вызовов `GetModifierDefinition` и 4 вызовов `GetDeckDefinition` |
| `MIXED_BAG_ZOMBIE_STATS_MATRIX_RU.md` | Полная таблица `gZombieDefs[44]` и `Zombie::ZombieInitialize` (`0x0056B6F0`, 44/44) |
| `MIXED_BAG_HELM_MECHANICS_RU.md` | 25 VA-проверок `mHelmType` (`10`/`11`/`12`) и `DropHelm`/`TakeHelmDamage` |
| `MIXED_BAG_M4_ROADMAP_AND_SHIELD_MAP_RU.md` | 15 VA-проверок `SHIELDTYPE_TRASHCAN = 2`, стадии повреждений, план M4.2–M4.6 |
| `MIXED_BAG_M4_5_AND_M4_6_CALLSITES_RU.md` | 95 VA-проверок `VIMPIRE`, `SCOUT`, `BARREL_ROLLER`, `BARREL` |
| `MIXED_BAG_BARREL_MECHANICS_RU.md` | Дизассемблирование `0x0086D0C0`, `0x00611380` (`BARREL`), `0x00520330` |
| `MIXED_BAG_SYSTEMS_AND_REANIM_MAP_RU.md` | 7 кастомных `.reanim` путей зомби, 18 модиф., 5+1 колод, 8+1 гаджетов, 14+1 перков |
| `MIXED_BAG_STAGE6_CALLGRAPH_RU.md` | Полный список всех 88 ILT-вызовов (`9+4+10+9+23+33`) |
| `MIXED_BAG_CUSTOM_PLANTS_CATALOG_RU.md` | 19 кастомных растений, 20 зомби-семян (`ZOMBIE_DECK`), отличия баланса |
| `MIXED_BAG_GADGETS_AND_PERKS_RE_RU.md` | Шаблон локализации `"[%s]"` и игровые вызовы `GetGadgetDefinition`/`GetPerkDefinition` |

## 2. Данные и C++17 заголовки (`engine/mixedbag/`)

- `engine/mixedbag/data/mixedbag_defs.json` — все 6 таблиц из `PlantsVsZombies(1).exe`.
- `engine/mixedbag/mixedbag_tables.h` — `inline constexpr` таблицы для C++17.
- `engine/mixedbag/MixedBagConstants.h` — константы M4.1 `Brickhead` (`HELM_TYPE=11`, `HELM_HEALTH=2200`, `ENABLE_PHONE_TEST_SPAWN=false`).
- `engine/mixedbag/MixedBagZombieSpecs.h` — константы M4.2–M4.6 (`ICEBLOCK`, `TRASHCAN`, `BLACKFOOTBALL`, `VIMPIRE`, `SCOUT`, `BARREL_ROLLER`, `BARREL`).
- `engine/mixedbag/MixedBagSystemsSpecs.h` — *(подготовлен локально, ждёт загрузки)* enum и спецификации Этапа 6 (`g++ -std=c++17 -Wall -Wextra -Werror OK`).

## 3. Скрипты, валидаторы и CI (`tools/` и `.github/workflows/`)

- **Уже в CI (`m3-2-engine-validation.yml`)**:
  - `tools/apply_m4_brickhead_patch.py` (`HELMTYPE_BRICK = 11`)
  - `tools/test_m4_brickhead_guardrails.py`
  - `tools/validate_mixedbag_defs.py`
  - `tools/test_m4_zombie_specs_guardrails.py`
- **Подготовлены и проверены локально (ждут загрузки в `tools/`)**:
  1. `apply_m4_iceblock_patch.py`
  2. `apply_m4_trashcan_patch.py`
  3. `apply_m4_blackfootball_patch.py`
  4. `apply_m4_5_6_patch.py`
  5. `test_m4_patchers_idempotence.py` (цепочка `M4.2 → M4.3 → M4.4 → M4.5/M4.6`, по 2 прогона каждый — `8/8 OK`)
  6. `validate_mixedbag_all_tables.py` (проверка всех 6 таблиц)

## 4. Первичный скан `cmp [reg+0x24], seedType` для 19 кастомных растений

*(Примечание: смещение `+0x24` совпадает у `Plant::mSeedType` и `Zombie::mZombieType`, поэтому это верхняя оценка кандидатов для фильтрации по контексту функций на Этапе 6.)*

| ID | Растение | Кандидатов | Примеры VA |
| --- | --- | --- | --- |
| `7` | `SWEETPEA` | 20 | `0x0044042F`, `0x0046A8AD`, `0x0047D8B3` |
| `10` | `BUBBLESHROOM` | 19 | `0x00473107`, `0x004DA637`, `0x00547206` |
| `12` | `TOMATO_PULT` | 8 | `0x004730FE`, `0x00526030`, `0x005296C1` |
| `16` | `MORTARSHROOM` | 15 | `0x0047D348`, `0x0051E833`, `0x005228A9` |
| `21` | `BEET` | 26 | `0x0046FF43`, `0x004730DA`, `0x004DA5E7` |
| `25` | `MIST_SHROOM` | 15 | `0x0052371A`, `0x0052553B`, `0x0052564F` |
| `27` | `FANILLA` | 36 | `0x00457C88`, `0x00461A53`, `0x0046CF4F` |
| `30` | `SNOWSHROOM` | 10 | `0x0051FDF9`, `0x00525C85`, `0x005897E9` |
| `35` | `SPRINGBEAN` | 18 | `0x00465142`, `0x004DA2F1`, `0x004DA60F` |
| `37` | `BUTTERCUP` | 31 | `0x0047A946`, `0x0047D780`, `0x0048CE93` |
| `38` | `EXPLODE_O_NUT` | 33 | `0x00474C12`, `0x0047D789`, `0x0048CE8A` |
| `40` | `VAMPORCINI` | 36 | `0x00442F5F`, `0x004493A2`, `0x00457AE4` |
| `46` | `LEMONAID` | 1 | `0x00869CFA` |
| `49` | `POPCORN` | 6 | `0x004DA5D3`, `0x00521F3B`, `0x00602F51` |
| `50` | `ICEBERG_LETTUCE` | 8 | `0x004493B1`, `0x004567D9`, `0x004DA5BF` |
| `59` | `CHILLY_PEPPER` | 4 | `0x00602F12`, `0x0060BFE9`, `0x00638BD3` |
| `63` | `STOOL_SHROOM` | 38 | `0x004584D4`, `0x0045E37C`, `0x0045E409` |
| `65` | `SUN_GRAVE` | 5 | `0x00491499`, `0x005D34F9`, `0x0060DA0A` |
| `85` | `FIREWORKS` | 2 | `0x00638BDC`, `0x00869D03` |
