# Подтверждённые данные из пропатченного EXE Mixed Bag 1.0.4

**Источник:** `PlantsVsZombies.exe` (`868f8e2b...ca45`) + `GOTY.xdelta` → `PlantsVsZombies(1).exe`  
**Размер пропатченного EXE:** `8 685 056` байт  
**SHA-256:** `3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9`  
**Машиночитаемый дамп:** `engine/mixedbag/data/mixedbag_defs.json`

---

## 1. Базовые адреса всех 6 таблиц определений

| Таблица | Base VA | Init VA (для BSS) | Записей | Stride | Состояние |
| --- | --- | --- | --- | --- | --- |
| `gPlantDefs` | `0x00BF0C70` | `.data` | `92` (`0x5C`) | `0x24` | Выгружено полностью |
| `gZombieDefs` | `0x00BED6F0` | `.data` | `44` (`0x2C`) | `0x24` | Выгружено полностью |
| `gModifierDefs` | `0x00C3C2F0` | `0x00426A90` | `18` (`0x12`) | `0x24` | Выгружено полностью |
| `gDeckDefs` | `0x00C7EB50` | `0x00429950` | `6` (`0..5`) | `0x30` | Выгружено полностью (5 активных + 1 sentinel) |
| `gGadgetDefs` | `0x00BF52D0` | `.data` | `9` (`0..8`) | `0x18` | Выгружено полностью (8 активных + 1 sentinel) |
| `gPerkDefs` | `0x00BF66F8` | `.data` | `15` (`0..0x0E`) | `0x1C` | Выгружено полностью (14 активных + 1 sentinel) |

Accessor-функции:
- `GetPlantDefinition`: `0x00482060`
- `GetZombieDefinition`: `0x0052CA30`
- `GetModifierDefinition`: `0x0048E830`
- `GetDeckDefinition`: `0x0073EC70`
- `GetGadgetDefinition`: `0x0073EDD0`
- `GetPerkDefinition`: `0x00839820`

---

## 2. Подтверждённая таблица брони и щитов из `Zombie::ZombieInitialize`

Смещения в структуре `Zombie`:
- `mHelmType`: `[this + 0xDC]`
- `mHelmHealth`: `[this + 0xE8]`
- `mShieldType`: `[this + 0xF0]`
- `mShieldHealth`: `[this + 0xF4]`

| Тип поля | Код | Трек / зомби | Здоровье (hex) | Здоровье (dec) | VA инструкции |
| --- | --- | --- | --- | --- | --- |
| `mHelmType` | `1` | `CONEHEAD_ZOMBIE` (`anim_cone`) | `0x172` | **370** | `0x00568C3F` |
| `mHelmType` | `2` | `BUCKETHEAD_ZOMBIE` (`anim_bucket`) | `0x44C` | **1100** | `0x00568C87` |
| `mHelmType` | `3` | `FOOTBALL_ZOMBIE` | `0x578` | **1400** | `0x00569165` |
| `mHelmType` | `4` | `DIGGER_ZOMBIE` | `0x64` | **100** | `0x005691BD` |
| `mHelmType` | `7` | `ZOMBIE_BOBSLED_TEAM` / sled/helm slot | `0x12C` | **300** | `0x00569DB1` |
| `mHelmType` | `8` | `WALLNUT_ZOMBIE` | `0x44C` | **1100** | `0x0056AA46` |
| `mHelmType` | `9` | `TALLNUT_ZOMBIE` | `0x898` | **2200** | `0x0056ABBA` |
| `mHelmType` | `10` (`0x0A`) | `BLACKFOOTBALL_ZOMBIE` (рядом с `anim_tackle`) | `0x4B0` | **1200** | `0x0056974A` |
| `mHelmType` | **`11` (`0x0B`)** | **`BRICKHEAD_ZOMBIE` (`anim_brick`)** | **`0x898`** | **2200** | `0x00568CCF` |
| `mHelmType` | **`12` (`0x0C`)** | **`ICEBLOCK_ZOMBIE` (`anim_ice`)** | **`0x44C`** | **1100** | `0x00568D07` |
| `mShieldType` | `1` | `SCREEN_DOOR_ZOMBIE` | `0x44C` | **1100** | `0x00568D93` |
| `mShieldType` | **`2`** | **`TRASHCAN_ZOMBIE`** | **`0x640`** | **1600** | `0x00568DC4` |
| `mShieldType` | `3` | `NEWSPAPER_ZOMBIE` | `0x96` | **150** | `0x0056A0AA` |
| `mShieldType` | `4` | `LADDER_ZOMBIE` | `0x1F4` | **500** | `0x00568EB2` |

### Критические исправления для текущего среза `Brickhead`
Текущий вертикальный срез использовал временные значения, которые **расходятся** с оригинальным Mixed Bag 1.0.4:
1. **`HELMTYPE_BRICK`**: в моде это **`11` (`0x0B`)**, а **не `10`** (индекс `10` занят шлемом `BLACKFOOTBALL_ZOMBIE` на `1200` HP).
2. **`HELM_HEALTH`**: в моде это **`2200` (`0x898`)**, а **не `400`** (ровно 2× от Buckethead `1100`).
3. **`gZombieDefs[4]` (`BRICKHEAD_ZOMBIE`)**: `mZombieValue = 7`, `mStartingLevel = 6`, `mFirstAllowedWave = 10`, **`mPickWeight = 1500`** (не `0`).

---

## 3. Подтверждённый список модификаторов, колод, гаджетов и перков

### `gModifierDefs` (18 слотов, `0..17`)
`MODIFIER_PORTALS`, `MODIFIER_LITTLE_ZOMBIES`, `MODIFIER_CONVEYOR`, `MODIFIER_ADVENTURE_PLUS`, `MODIFIER_GRAVE_DANGER`, `MODIFIER_FOGGY`, `MODIFIER_AMBUSH`, `MODIFIER_RAINING_SEEDS`, `MODIFIER_CLOUDY_DAY`, `MODIFIER_INVISIGHOUL`, `MODIFIER_BLOOD_MOON`, `MODIFIER_HORDE`, `MODIFIER_QUICK`, `MODIFIER_SCARY_POTTER`, `MODIFIER_GIGA_ZOMBIES`, `MODIFIER_HEAL_MOON`, `MODIFIER_BOOGIE_MOON`, `MODIFIER_GIGA_MOON`.

### `gDeckDefs` (5 активных + sentinel)
`DEFAULT_DECK`, `MUSHROOM_DECK`, `STALLER_DECK`, `ZOMBIE_DECK`, `DEBUG_DECK`.

### `gGadgetDefs` (8 активных + sentinel)
`SHOVEL` (0), `BUTTER` (500), `LADDER` (2000), `GLOVE` (1000), `BOWLINGNUT` (1500), `SPRAY` (1500), `CHOCOLATE` (2000), `MALLET` (3000).

### `gPerkDefs` (14 активных + sentinel)
`MORE_STARTING_SUN`, `RAKE`, `MOWERPAK`, `MORE_SEED_SLOTS`, `MORE_REWARDS`, `SMALL_NIGHT_SUNS`, `DOUBLE_SKY_SUN`, `SLOW_START`, `LONGER_EFFECT`, `TRIAL_SEED`, `STARTING_SEED`, `EXTRA_SPACE`, `HYPNO_ZOMBIES`, `SWEET_TOOTH`.

---

## 4. Следующие конкретные шаги
1. Обновить `Brickhead` patcher: `HELMTYPE_BRICK = 11`, `HELM_HEALTH = 2200`, `gZombieDefs[4]` с `mPickWeight = 1500` (и пересчитать пороги стадий повреждения от `2200`).
2. Заменить `tools/audit_mixedbag_pe_xrefs.py` / дополнить CI валидатором `engine/mixedbag/data/mixedbag_defs.json` (проверка уникальности индексов и наличия `mReanimationType` в `main.pak`).
3. Переходить к декомпиляции `Plant::Fire` / `Projectile::DoImpact` для новых растений из `gPlantDefs` и `HasModifier` для `gModifierDefs`.
