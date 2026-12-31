# Анализ точек вызова `GetModifierDefinition` и `GetDeckDefinition`

**Источник:** `PlantsVsZombies(1).exe` (`3f0f6f3d...9267d9`)

## 1. Все 9 вызовов `GetModifierDefinition` (thunk `0x40FED9` → `0x48E830`)

| Call VA | Смещения полей (эвристика) | Строковые маркеры рядом |
| --- | --- | --- |
| `0x48e95f` | +0x10 | str="[%s]" |
| `0x48ea59` | +0x10 | str="[%s_TOOLTIP]" |
| `0x49267c` | +0x0 | — |
| `0x49295c` | +0x0, +0x39c, +0x4 | — |
| `0x492afa` | +0x0, +0x4 | — |
| `0x495e2c` | — | — |
| `0x4d90c6` | +0x0 | — |
| `0x4d9b6f` | +0x10, +0x1d4, +0x5008458b | str="[%s]", str="???" |
| `0x4df012` | +0x0 | — |

### Практический вывод по структуре `ModifierDefinition` (stride `0x24`)
- `+0x00`: `mModifierType` (`0..17`)
- `+0x04`: `mMinLevel` / вес или уровень появления (из `gModifierDefs`: у `HORDE`=10, `GIGA_ZOMBIES`=12, `GRAVE_DANGER`=4, `CONVEYOR`=3, `LITTLE_ZOMBIES`=0, лунные модификаторы=1)
- `+0x08`: `mDifficulty` / очки сложности (`1..7`, у `GIGA_ZOMBIES`=7, `GRAVE_DANGER`/`HORDE`=5, `PORTALS`/`CLOUDY_DAY`/`INVISIGHOUL`=4)
- `+0x10`: `mModifierName` (указатель на строку `MODIFIER_*`)

## 2. Все 4 вызова `GetDeckDefinition` (thunk `0x40B2DF` → `0x73EC70`)

| Call VA | Смещения полей (эвристика) | Строковые маркеры рядом |
| --- | --- | --- |
| `0x475773` | +0x3b0 | str="{ROUNDS}", str="[%s]" |
| `0x49f181` | +0x0, +0x3b0, +0x4, +0x62b0 | — |
| `0x4e4da4` | +0x0 | str="[%s]" |
| `0x4e850b` | +0x194 | str="[CHOOSE_DECK]" |

### Практический вывод по 5 активным колодам `gDeckDefs` (stride `0x30`)
| Индекс | Имя | `f1` | `f10` (`0x28`) |
| --- | --- | --- | --- |
| 0 | `DEFAULT_DECK` | 0 | 0 |
| 1 | `MUSHROOM_DECK` | 1 | 6 |
| 2 | `STALLER_DECK` | 2 | 1 |
| 3 | `ZOMBIE_DECK` | 3 | 4 |
| 4 | `DEBUG_DECK` | 4 | 0 |

Все 4 точки вызова (`0x475773`, `0x49f181`, `0x4e4da4`, `0x4e850b`) — это полный объём обвязки выбора и отображения колод в UI.
