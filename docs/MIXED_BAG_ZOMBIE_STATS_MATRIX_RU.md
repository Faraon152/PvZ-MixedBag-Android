# Полная матрица зомби Mixed Bag 1.0.4 (приоритет переноса после `Brickhead`)

**Источник:** `engine/mixedbag/data/mixedbag_defs.json` (`gZombieDefs[44]`) + `Zombie::ZombieInitialize` (`PlantsVsZombies(1).exe`, SHA-256 `3f0f6f3d...9267d9`).

## 1. Приоритетные новые/изменённые зомби с подтверждённой бронёй и спавном

| # | Имя (`mZombieName`) | Reanim ID | Value | StartLvl | FirstWave | PickWeight | Броня / щит | Health | VA |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `4` | `BRICKHEAD_ZOMBIE` | `22` | 7 | 6 | 10 | 1500 | mHelmType = 11 | 2200 (`0x898`) | `0x00568CCF` |
| `10` | `ICEBLOCK_ZOMBIE` | `151` | 4 | 3 | 1 | 2500 | mHelmType = 12 | 1100 (`0x44C`) | `0x00568D07` |
| `12` | `TRASHCAN_ZOMBIE` | `22` | 6 | 3 | 5 | 1500 | mShieldType = 2 | 1600 (`0x640`) | `0x00568DC4` |
| `31` | `BLACKFOOTBALL_ZOMBIE` | `150` | 10 | 6 | 15 | 3000 | mHelmType = 10 | 1200 (`0x4B0`) | `0x0056974A` |
| `9` | `VIMPIRE` | `176` | 4 | 6 | 7 | 4000 | — | — | — |
| `25` | `BARREL_ROLLER_ZOMBIE` | `174` | 6 | 12 | 10 | 1500 | — | — | — |
| `41` | `BARREL` | `175` | 7 | 0 | 10 | 1500 | — | — | — |
| `42` | `SCOUT` | `170` | 3 | 0 | 8 | 2000 | — | — | — |
| `5` | `WALLNUT_ZOMBIE` | `22` | 4 | 12 | 1 | 3000 | mHelmType = 8 | 1100 (`0x44C`) | `0x0056AA46` |
| `6` | `TALLNUT_ZOMBIE` | `22` | 4 | 18 | 10 | 2000 | mHelmType = 9 | 2200 (`0x898`) | `0x0056ABBA` |
| `43` | `REDEYED_GARGANTUAR` | `57` | 99 | 99 | 99 | 1500 | — | — | — |

## 2. Готовый порядок следующих вертикальных срезов (M4.2+)

1. **`ICEBLOCK_ZOMBIE` (`index=10`, reanim `151`)** — самый простой после `Brickhead`: шлем `mHelmType = 12`, `1100` HP, трек `anim_ice`, `StartLvl = 3`, `PickWeight = 2500`.
2. **`TRASHCAN_ZOMBIE` (`index=12`, reanim `22`)** — аналог `ScreenDoor` со щитом `mShieldType = 2`, `1600` HP, `StartLvl = 3`, `PickWeight = 1500`.
3. **`BLACKFOOTBALL_ZOMBIE` (`index=31`, reanim `150`)** — шлем `mHelmType = 10`, `1200` HP, `StartLvl = 6`, `FirstWave = 15`, `PickWeight = 3000`.
4. **`SCOUT` (`index=42`, reanim `170`)** и **`VIMPIRE` (`index=9`, reanim `176`)** — требуют отдельной декомпиляции `Zombie::Update` (собственные state machines и анимации).
5. **`BARREL_ROLLER_ZOMBIE` (`index=25`, reanim `174`)** + **`BARREL` (`index=41`, reanim `175`)** — связанная пара: толкатель и катящаяся бочка.
