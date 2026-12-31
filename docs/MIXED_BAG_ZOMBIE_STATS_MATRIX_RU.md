# Полная матрица зомби Mixed Bag 1.0.4 (приоритет переноса после `Brickhead`)

**Источник:** `engine/mixedbag/data/mixedbag_defs.json` (`gZombieDefs[44]`) + `Zombie::ZombieInitialize` (switch-таблица `0x0056B6F0`, 44/44 записей, `PlantsVsZombies(1).exe`, SHA-256 `3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9`).

## 1. Приоритетные новые/изменённые зомби с подтверждённой инициализацией

| # | Имя (`mZombieName`) | Reanim ID | Value | StartLvl | FirstWave | PickWeight | Броня / щит / тело | Health | VA (case) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `4` | `BRICKHEAD_ZOMBIE` | `22` | 7 | 6 | 10 | 1500 | `mHelmType = 11` | 2200 (`0x898`) | `0x00568C96` |
| `10` | `ICEBLOCK_ZOMBIE` | `151` | 4 | 3 | 1 | 2500 | `mHelmType = 12` | 1100 (`0x44C`) | `0x00568CDE` |
| `12` | `TRASHCAN_ZOMBIE` | `22` | 6 | 3 | 5 | 1500 | `mShieldType = 2` | 1600 (`0x640`) | `0x00568DB4` |
| `31` | `BLACKFOOTBALL_ZOMBIE` | `150` | 10 | 6 | 15 | 3000 | `mHelmType = 10` | 1200 (`0x4B0`) | `0x005696F8` |
| `9` | `VIMPIRE` | `176` | 4 | 6 | 7 | 4000 | `mBodyHealth` (`+0xE0`) | 620 (`0x26C`) | `0x0056A63F` |
| `42` | `SCOUT` | `170` | 3 | 0 | 8 | 2000 | `mBodyHealth` (`+0xE0`) | 230 (`0xE6`) / 70 (`0x46`*) | `0x0056A558` |
| `25` | `BARREL_ROLLER_ZOMBIE` | `174` | 6 | 12 | 10 | 1500 | спавнит `BARREL` (`41`) | базовое тело | `0x0056B143` |
| `41` | `BARREL` | `175` | 7 | 0 | 10 | 1500 | `mBodyHealth` (`+0xE0`) | 1300 (`0x514`) | `0x0056B1F4` |
| `5` | `WALLNUT_ZOMBIE` | `22` | 4 | 12 | 1 | 3000 | `mHelmType = 8` | 1100 (`0x44C`) | `0x0056AA46` |
| `6` | `TALLNUT_ZOMBIE` | `22` | 4 | 18 | 10 | 2000 | `mHelmType = 9` | 2200 (`0x898`) | `0x0056ABBA` |
| `43` | `REDEYED_GARGANTUAR` | `57` | 99 | 99 | 99 | 1500 | — | — | — |

\* `SCOUT`: при истинном `call 0x40d521` ставится `70` (`0x46`) вместо `230` (`0xE6`).

## 2. Подтверждённые детали `Zombie::ZombieInitialize` по каждому кейсу

- **`ICEBLOCK_ZOMBIE` (`10`, `0x00568CDE..0x00568D60`)**: трек `anim_ice` (`0xB48248`), `mHelmType = 12`, `mHelmHealth = 1100`, прямоугольник `+0xA0 = {10, 0, 50, 115}`, при истинном `call 0x40AEF7` (обычный спавн) задаёт `+0x28 = 100` (`0x64`).
- **`TRASHCAN_ZOMBIE` (`12`, `0x00568DA0..0x00568DF8`)**: `mShieldType = 2`, `mShieldHealth = 1600`, вызывает `0x411329` и `0x406EFB`, при истинном `call 0x40AEF7` задаёт `+0x28 = 102` (`0x66`).
- **`BLACKFOOTBALL_ZOMBIE` (`31`, `0x005696F8..0x005697C1`)**: прямоугольник `+0x90 = {50, 0, 57, 115}`, скрывает трек `anim_hair`, `mHelmType = 10`, `mHelmHealth = 1200`, ставит `+0x44 = 6`, `BYTE [+0x54] = 0`; при обычном спавне задаёт `+0x28 = 96` (`0x60`) и запускает анимацию `anim_tackle`.
- **`VIMPIRE` (`9`, `0x0056A63F..0x0056A66E`)**: `mBodyHealth = 620` (`0x26C`), при установленном флаге `+0x188` переопределяет `anim_head1`.
- **`SCOUT` (`42`, `0x0056A558..0x0056A63A`)**: `mBodyHealth = 230` (`0xE6`) или `70` (`0x46` при истинном `0x40D521`), привязывает дочерний `reanim 171` (`0xAB`, `anim_idle`, `fps = 15.0`) к треку `FIRE_ATTACH` со смещением `(5.0, 65.0)`.
- **`BARREL_ROLLER_ZOMBIE` (`25`, `0x0056B143..0x0056B1EF`)**: при обычном спавне создаёт `BARREL` (`0x29 = 41`) на той же линии (`+0x70`), копирует `+0x1C`, связывает через `0x4043D1` и отключает треки `warning`, `front`, `side`, `barrelshadow`.
- **`BARREL` (`41`, `0x0056B1F4..0x0056B2D8`)**: `mBodyHealth = 1300` (`0x514`), прямоугольники `+0x90 = {-20, 60, 50, 50}`, `+0xA0 = {-20, 60, 50, 50}`, `+0xB0 = {50, 50, 10, 60}`, запускает `anim_roll` (`fps = 10.0`), вне обычного спавна вызывает `0x403319(0.0f)`.

## 3. Готовый порядок следующих вертикальных срезов (M4.2+)

1. **`ICEBLOCK_ZOMBIE` (`index=10`, reanim `151`)** — самый простой после `Brickhead`: шлем `mHelmType = 12`, `1100` HP, трек `anim_ice`, `StartLvl = 3`, `PickWeight = 2500`.
2. **`TRASHCAN_ZOMBIE` (`index=12`, reanim `22`)** — аналог `ScreenDoor` со щитом `mShieldType = 2`, `1600` HP, `StartLvl = 3`, `PickWeight = 1500`.
3. **`BLACKFOOTBALL_ZOMBIE` (`index=31`, reanim `150`)** — шлем `mHelmType = 10`, `1200` HP, `anim_tackle`, `StartLvl = 6`, `FirstWave = 15`, `PickWeight = 3000`.
4. **`SCOUT` (`index=42`, reanim `170`)** и **`VIMPIRE` (`index=9`, reanim `176`)** — требуют отдельной декомпиляции `Zombie::Update` (собственные state machines и анимации).
5. **`BARREL_ROLLER_ZOMBIE` (`index=25`, reanim `174`)** + **`BARREL` (`index=41`, reanim `175`)** — связанная пара: толкатель и катящаяся бочка.
