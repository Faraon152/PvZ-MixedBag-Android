# Карта проверок `mHelmType` (10 / 11 / 12) в Mixed Bag 1.0.4

**Источник:** `PlantsVsZombies(1).exe` (SHA-256 `3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9`), секция `.text`.
Сканирование всех инструкций `cmp dword ptr [reg+0xDC], imm8` для кастомных шлемов:
- `HELMTYPE_BLACKFOOTBALL = 10` (`0x0A`) — **10 точек**
- `HELMTYPE_BRICK = 11` (`0x0B`) — **5 точек**
- `HELMTYPE_ICEBLOCK = 12` (`0x0C`) — **10 точек**

## 1. Полный список VA-адресов

### `HELMTYPE_BLACKFOOTBALL` (`10`, `0x0A`) — 10 точек
`0x00494DA3`, `0x004B9628`, `0x004D1072`, `0x00528B8E`, `0x0053AB40`, `0x0053AC24`, `0x00545DE7`, `0x0060DFED`, `0x006B5AA9`, `0x006B5B1D`

### `HELMTYPE_BRICK` (`11`, `0x0B`) — 5 точек
`0x00494DBE`, `0x004B9643`, `0x005288D8`, `0x006B5702`, `0x006B572D`

### `HELMTYPE_ICEBLOCK` (`12`, `0x0C`) — 10 точек
`0x00494DD9`, `0x004B965E`, `0x00521896`, `0x00521C6B` (`edx`), `0x00521D51`, `0x00528926`, `0x0053508E`, `0x006B57B1`, `0x006B5845`, `0x00754FCE`

## 2. Подтверждённые обработчики

### `Zombie::DropHelm` (`0x005288D5..0x00528960`)
- **`HELMTYPE_BRICK` (`11`)** @ `0x005288D8`:
  - `GetTrackPosition("anim_brick")` (`0x0040B3BB`)
  - скрывает трек `"anim_brick"` (`RENDER_GROUP_HIDDEN = -1`)
  - показывает трек `"anim_hair"` (`RENDER_GROUP_NORMAL = 0`)
  - задаёт `aEffect = 11` (`0x0B`, `PARTICLE_ZOMBIE_BRICK`)
- **`HELMTYPE_ICEBLOCK` (`12`)** @ `0x00528926`:
  - `GetTrackPosition("anim_ice")` (`0x0040B3BB`)
  - скрывает трек `"anim_ice"` (`RENDER_GROUP_HIDDEN = -1`)
  - выставляет локальный флаг `[ebp-0x34] = 0`

### `Zombie::TakeHelmDamage` (`0x006B5700..0x006B5870`) — подмена спрайтов повреждений
- **`HELMTYPE_BRICK` (`11`)** @ `0x006B5702` / `0x006B572D`:
  - `aDamageIndex == 1` → `SetImageOverride("anim_brick", [0xC3D458])` (`IMAGE_REANIM_ZOMBIE_BRICK2`)
  - `aDamageIndex == 2` → подмена стадии 2 (`TOD_ASSERT(aBodyReanim)`)
- **`HELMTYPE_ICEBLOCK` (`12`)** @ `0x006B57B1` / `0x006B5845`:
  - `aDamageIndex == 1` → `SetImageOverride("anim_ice", ...)` (`TOD_ASSERT(aBodyReanim)`)
  - `aDamageIndex == 2` → обработка второй стадии повреждения @ `0x006B5845`

## 3. Практический вывод для `apply_m4_brickhead_patch.py` и M4.2 (`ICEBLOCK_ZOMBIE`)

1. В `third_party/PvZ-Portable` реализация `HELMTYPE_BRICK = 11` уже совпадает с оригиналом по `DropHelm` (`anim_brick` → `anim_hair`, `PARTICLE_ZOMBIE_BRICK`) и двум стадиям `SetImageOverride`.
2. Для **M4.2 (`ICEBLOCK_ZOMBIE`)** нужны те же 4 точки интеграции:
   - `ConstEnums.h`: `HELMTYPE_ICEBLOCK = 12`, `ZOMBIE_ICEBLOCK`
   - `Zombie.cpp`: определение из `MixedBagZombieSpecs.h` (`reanim 151`, `1100` HP, `anim_ice`, `+0xA0 = {10, 0, 50, 115}`, `ICEBLOCK_SPAWN_PHASE = 100`)
   - `Zombie::DropHelm`: скрытие `"anim_ice"` по `GetTrackPosition("anim_ice")`
   - `Zombie::TakeHelmDamage`: стадии повреждения `1` и `2` для `"anim_ice"`
