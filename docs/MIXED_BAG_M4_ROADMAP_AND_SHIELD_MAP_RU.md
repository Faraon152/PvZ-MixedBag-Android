# Карта `mShieldType = 2` (`TRASHCAN`), стадии брони и дорожная карта M4.2–M4.6

**Источник:** `PlantsVsZombies(1).exe` (SHA-256 `3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9`), секция `.text`.

## 1. Все 15 проверок `SHIELDTYPE_TRASHCAN` (`cmp [reg+0xF0], 0x02`)

`0x005111AB` (`edx`), `0x0051E9EA`, `0x0052348C`, `0x0052778B`, `0x005293CC`, `0x00529759`, `0x005337A6`, `0x00545F0C`, `0x00568182`, `0x005E9D59`, `0x0060D6C6`, `0x0060E011`, `0x00610D7D`, `0x006110EE`, `0x0061115F`

### Инициализация `TRASHCAN_ZOMBIE` (`12`, `0x00568DB4..0x00568DF8`)
- `mShieldType` (`+0xF0`) = `2`
- `mShieldHealth` (`+0xF4`) = `1600` (`0x640`)
- Вызовы `0x411329` и `0x406EFB` (аналогично `SCREEN_DOOR_ZOMBIE`)
- При обычном спавне (`call 0x40AEF7` == true): `mZombiePhase` (`+0x28`) = `102` (`0x66`)

## 2. Подтверждённые подмены спрайтов повреждений (`Zombie::TakeHelmDamage`)

| Тип шлема (`mHelmType`) | Трек | Стадия 1 (обычный / `+0x188 != 0`) | Стадия 2 (обычный / `+0x188 != 0`) | VA |
| --- | --- | --- | --- | --- |
| `HELMTYPE_BRICK` (`11`) | `anim_brick` | `0xC3D458` | вторая ветка `0x6B572D` | `0x006B5702..0x006B576F` |
| `HELMTYPE_ICEBLOCK` (`12`) | `anim_ice` | `0xC3D5C4` / `0xC3D558` | `0xC3D5C8` / `0xC3D55C` | `0x006B57B1..0x006B58D1` |
| `HELMTYPE_BLACKFOOTBALL` (`10`) | `zombie_football_helmet` | `0xC3D404` | `0xC3D408` | `0x006B5AA9..0x006B5B89` |

## 3. Дорожная карта вертикальных срезов после M4.1 (`Brickhead`)

1. **M4.2 — `ICEBLOCK_ZOMBIE` (`10`, `reanim 151`)**
   - База: `engine/mixedbag/MixedBagZombieSpecs.h` (`HELMTYPE_ICEBLOCK = 12`, `1100` HP, `ICEBLOCK_ATTACK_RECT = {10, 0, 50, 115}`, `ICEBLOCK_SPAWN_PHASE = 100`).
   - Обязательные точки в `third_party/PvZ-Portable`: `ConstEnums.h`, `Zombie.cpp` (`ZombieInitialize`, `DropHelm`, `TakeHelmDamage` стадии 1/2 с учётом `+0x188`).
   - Обязательный флаг: `ENABLE_PHONE_TEST_SPAWN = false` до отдельного подтверждения.
2. **M4.3 — `TRASHCAN_ZOMBIE` (`12`, `reanim 22`)**
   - База: `SHIELDTYPE_TRASHCAN = 2`, `1600` HP, `TRASHCAN_SPAWN_PHASE = 102`.
   - Поведение: аналог `SCREEN_DOOR_ZOMBIE`, плюс 15 точек проверки `mShieldType == 2`.
3. **M4.4 — `BLACKFOOTBALL_ZOMBIE` (`31`, `reanim 150`)**
   - База: `HELMTYPE_BLACKFOOTBALL = 10`, `1200` HP, `BLACKFOOTBALL_BODY_RECT = {50, 0, 57, 115}`, `BLACKFOOTBALL_SPAWN_PHASE = 96`, `BLACKFOOTBALL_FIELD_0X44 = 6`, `anim_tackle`, скрытие `anim_hair`.
4. **M4.5 — `VIMPIRE` (`9`, `reanim 176`) и `SCOUT` (`42`, `reanim 170` + `FIRE_ATTACH` `171`)**
   - База: `VIMPIRE` `620` HP; `SCOUT` `230` HP (`70` при флаге `0x40D521`), привязка `reanim 171` (`anim_idle`, `15.0 fps`, offset `(5.0, 65.0)`).
   - Требуется дополнительный разбор `Zombie::Update`.
5. **M4.6 — `BARREL_ROLLER_ZOMBIE` (`25`, `reanim 174`) + `BARREL` (`41`, `reanim 175`)**
   - Связанная пара: спавн `BARREL` (`1300` HP, `anim_roll` `10.0 fps`) на той же линии `+0x70`, связь через `0x4043D1`, скрытие `warning`, `front`, `side`, `barrelshadow`.

## 4. Зафиксированные ограничения

- Работа только в ветке `feature/m3.2-viewport`.
- Ветки `main` и `checkpoint/m0-ac52cde1` не изменяются.
- Сборка APK не выполняется до завершения механик и явного разрешения пользователя.
