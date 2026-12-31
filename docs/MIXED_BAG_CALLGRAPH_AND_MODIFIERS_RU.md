# Карта вызовов (ILT-thunks) и `gZombieAllowedLevels` Mixed Bag 1.0.4

**Источник:** `PlantsVsZombies(1).exe` (SHA-256 `3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9`)  
**Ключевое открытие:** прямые `call` на accessor-функции возвращали `0`, потому что сборка слинкована с MSVC **ILT jump-thunks** (`call thunk -> jmp target`). После разрешения thunk-переходов найдены **88 реальных точек вызова** всех 6 подсистем.

## 1. Все вызывающие функции (через ILT-thunks)

| Функция | Target VA | ILT Thunk VA | Кол-во вызовов | Адреса вызовов |
| --- | --- | --- | --- | --- |
| `GetPlantDefinition` | `0x00482060` | `0x004146d2` | **23** | `0x43be5c`, `0x45ab7d`, `0x4cfb36`, `0x4dbcb6`, `0x4dc109`, `0x4dfc47`, `0x4e871b`, `0x5161a8`, `0x5ebb6c`, `0x606a9d`, `0x60a25c`, `0x60a275`, `0x60a6bc`, `0x60a712`, `0x60b8f6`, `0x60ef15`, `0x610acd`, `0x61608c`, `0x64bee6`, `0x767ef6`, `0x8636b3`, `0x863b89`, `0x863bd1` |
| `GetZombieDefinition` | `0x0052ca30` | `0x00412bc0` | **33** | `0x4578d6`, `0x458ead`, `0x464bff`, `0x46991e`, `0x46e777`, `0x4766e8`, `0x476717`, `0x476754`, `0x4767c3`, `0x477865`, `0x47bb25`, `0x47bf96`, `0x490bc8`, `0x493b0f`, `0x4b1247`, `0x4b3fcd`, `0x4b4062`, `0x4d00e3`, `0x4dd3d0`, `0x4dd9e0`, `0x4dde45`, `0x4e2add`, `0x4e2bd0`, `0x4e2c8d`, `0x511238`, `0x528e90`, `0x52c211`, `0x52f75c`, `0x568b63`, `0x5e7d2e`, `0x5eda2c`, `0x5f3be0`, `0x620d8e` |
| `GetModifierDefinition` | `0x0048e830` | `0x0040fed9` | **9** | `0x48e95f`, `0x48ea59`, `0x49267c`, `0x49295c`, `0x492afa`, `0x495e2c`, `0x4d90c6`, `0x4d9b6f`, `0x4df012` |
| `GetDeckDefinition` | `0x0073ec70` | `0x0040b2df` | **4** | `0x475773`, `0x49f181`, `0x4e4da4`, `0x4e850b` |
| `GetGadgetDefinition` | `0x0073edd0` | `0x0040a7ae` | **10** | `0x46a9f6`, `0x4a7b8b`, `0x4d7eb0`, `0x4d84cd`, `0x5ed7f0`, `0x5fd200`, `0x60e970`, `0x60f04c`, `0x620fb6`, `0x73eefc` |
| `GetPerkDefinition` | `0x00839820` | `0x0040b217` | **9** | `0x46e030`, `0x48f19a`, `0x4a7b4b`, `0x4da73a`, `0x4daf46`, `0x4dafcf`, `0x60efb0`, `0x72e9a0`, `0x83975c` |

## 2. Как использовать эту карту в Ghidra / при переносе

1. **Modifiers (всего 9 точек вызова!):** достаточно открыть всего 9 адресов (`0x48e95f`, `0x48ea59`, `0x49267c`, `0x49295c`, `0x492afa`, `0x495e2c`, `0x4d90c6`, `0x4d9b6f`, `0x4df012`), чтобы получить полную логику выбора, отображения и применения всех 18 модификаторов.
2. **Decks (всего 4 точки вызова!):** `0x475773`, `0x49f181`, `0x4e4da4`, `0x4e850b` — это вся обвязка 5 колод (`DEFAULT`, `MUSHROOM`, `STALLER`, `ZOMBIE`, `DEBUG`).
3. **Gadgets (10 точек вызова) и Perks (9 точек вызова):** компактно покрывают всю экономику и эффекты Quick Play.
4. **Plants (23) и Zombies (33):** готовый чеклист для переноса в `engine/mixedbag/` поверх `PvZ-Portable`.

## 3. Найденный адрес `gZombieAllowedLevels`

- **Base VA:** `0x00BE8640` (raw `0x7E7040` в `.data`)
- **Stride:** `0xCC` (204 байта = `int32 mZombieType` + 50 флагов уровней `1..50`)
- **Проверка строки в EXE:** `0x00458F21` → строка `gZombieAllowedLevels` (`0x00B46E08`)
- **Важная особенность:** массив хранит 36 заполненных записей с явным полем `mZombieType` в начале каждой строки (не всегда совпадает с индексом строки), а слоты `[36..43]` — нулевые. Для Quick Play `BRICKHEAD_ZOMBIE` (`mZombieType = 4`) берёт ограничения напрямую из `gZombieDefs[4]` (`mStartingLevel = 6`, `mFirstAllowedWave = 10`, `mPickWeight = 1500`).
