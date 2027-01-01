# Разбор вызовов `GetGadgetDefinition` и `GetPerkDefinition` (Этап 6)

**Источник:** `PlantsVsZombies(1).exe` (SHA-256 `3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9`).

## 1. Общий паттерн локализации (`0x00B47C7C` = `"[%s]"`)
Все три подсистемы используют единый шаблон для ключей локализации/тултипов:
- **`GetDeckDefinition` @ `0x00475773`**: читает `mDeckType` из `[obj + 0x3B0]` → форматирует `"[%s]"`.
- **`GetGadgetDefinition` @ `0x0073EEFC`**: читает `mGadgetName` из `[def + 0x14]` → форматирует `"[%s]"` (`call 0x410BC7`).
- **`GetPerkDefinition` @ `0x0083975C`**: читает `mPerkName` из `[def + 0x18]` → форматирует `"[%s]"` (`call 0x410BC7`).

## 2. Игровые вызовы
- **`GetGadgetDefinition` @ `0x0060E970`**: читает текущий `mGadgetType` из **`[obj + 0x394]`** и копирует полную 24-байтную (`0x18`) структуру `GadgetDefinition` по значению (`+0x00..+0x14`).
- **`GetPerkDefinition` @ `0x0060EFB0`**: читает `mPerkType` из **`[obj + 0xD0]`**, запрашивает определение (`0x40B217`) и вызывает вспомогательную функцию перка `0x004083AA`.
- **`GetModifierDefinition` @ `0x004D90C6`**: извлекает ID из глобального контейнера **`0x00C3C9B8`** (`call 0x40D53F`) и обращается к полю/списку **`[modifierDef + 0x14]`** (`call 0x4021AD`).
