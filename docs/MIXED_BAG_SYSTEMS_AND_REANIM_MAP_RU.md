# Полная карта кастомных `.reanim` и таблиц систем Mixed Bag 1.0.4 (Этапы 5 и 6)

**Источник:** `PlantsVsZombies(1).exe` (SHA-256 `3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9`) + `engine/mixedbag/data/mixedbag_defs.json`.

## 1. Подтверждённые `.reanim` пути кастомных зомби (Этап 5)

| Reanim ID | Сущность | Файл `.reanim` в `PlantsVsZombies(1).exe` |
| --- | --- | --- |
| `150` | `BLACKFOOTBALL_ZOMBIE` (`31`) | `reanim\Zombie_blackfootball.reanim` |
| `151` | `ICEBLOCK_ZOMBIE` (`10`) | `reanim\Zombie_ice.reanim` |
| `170` | `SCOUT` (`42`) | `reanim\Zombie_scout.reanim` |
| `171` | `SCOUT` fire attach | `reanim\Zombie_scout_fire.reanim` |
| `174` | `BARREL_ROLLER_ZOMBIE` (`25`) | `reanim\Zombie_trucker.reanim` |
| `175` | `BARREL` (`41`) | `reanim\Zombie_trucker_barrel.reanim` |
| `176` | `VIMPIRE` (`9`) | `reanim\Zombie_vimpire.reanim` |

Дополнительно найдены кастомные `.reanim` для растений/эффектов: `reanim\Iceburg.reanim`, `reanim\VampShroom.reanim`, `reanim\Zombie_winter.reanim`, `reanim\icespikes.reanim` (всего в EXE **189** уникальных `.reanim`-строк).

## 2. `gModifierDefs[18]` (все 18 модификаторов, Этап 6)

| ID | Имя | `field_0x04` | `field_0x08` |
| --- | --- | --- | --- |
| `0` | `MODIFIER_PORTALS` | 2 | 4 |
| `1` | `MODIFIER_LITTLE_ZOMBIES` | 0 | 2 |
| `2` | `MODIFIER_CONVEYOR` | 3 | 3 |
| `3` | `MODIFIER_ADVENTURE_PLUS` | 2 | 3 |
| `4` | `MODIFIER_GRAVE_DANGER` | 4 | 5 |
| `5` | `MODIFIER_FOGGY` | 1 | 2 |
| `6` | `MODIFIER_AMBUSH` | 2 | 3 |
| `7` | `MODIFIER_RAINING_SEEDS` | 2 | 1 |
| `8` | `MODIFIER_CLOUDY_DAY` | 2 | 4 |
| `9` | `MODIFIER_INVISIGHOUL` | 2 | 4 |
| `10` | `MODIFIER_BLOOD_MOON` | 1 | 3 |
| `11` | `MODIFIER_HORDE` | 10 | 5 |
| `12` | `MODIFIER_QUICK` | 2 | 2 |
| `13` | `MODIFIER_SCARY_POTTER` | 2 | 3 |
| `14` | `MODIFIER_GIGA_ZOMBIES` | 12 | 7 |
| `15` | `MODIFIER_HEAL_MOON` | 1 | 3 |
| `16` | `MODIFIER_BOOGIE_MOON` | 1 | 3 |
| `17` | `MODIFIER_GIGA_MOON` | 1 | 3 |

## 3. `gDeckDefs[6]` (5 активных колод + sentinel `[5]`)

`0`: `DEFAULT_DECK` • `1`: `MUSHROOM_DECK` (`field_0x28=6`) • `2`: `STALLER_DECK` (`field_0x28=1`) • `3`: `ZOMBIE_DECK` (`field_0x28=4`) • `4`: `DEBUG_DECK` • `5`: sentinel (`None`).

## 4. `gGadgetDefs[9]` (8 активных гаджетов + sentinel `[8]`)

| ID | Имя | Цена (`mCost`) | `field_0x0c` | `field_0x10` |
| --- | --- | --- | --- | --- |
| `0` | `SHOVEL` | 0 | -7 | -3 |
| `1` | `BUTTER` | 500 | 5 | 10 |
| `2` | `LADDER` | 2000 | 20 | 4 |
| `3` | `GLOVE` | 1000 | -6 | -5 |
| `4` | `BOWLINGNUT` | 1500 | 9 | 8 |
| `5` | `SPRAY` | 1500 | 11 | 5 |
| `6` | `CHOCOLATE` | 2000 | 5 | 4 |
| `7` | `MALLET` | 3000 | 10 | 2 |

## 5. `gPerkDefs[15]` (14 активных перков + sentinel `[14]`)

`0`: `MORE_STARTING_SUN` • `1`: `RAKE` • `2`: `MOWERPAK` • `3`: `MORE_SEED_SLOTS` • `4`: `MORE_REWARDS` • `5`: `SMALL_NIGHT_SUNS` • `6`: `DOUBLE_SKY_SUN` • `7`: `SLOW_START` • `8`: `LONGER_EFFECT` • `9`: `TRIAL_SEED` • `10`: `STARTING_SEED` • `11`: `EXTRA_SPACE` • `12`: `HYPNO_ZOMBIES` • `13`: `SWEET_TOOTH` • `14`: sentinel (`None`).
