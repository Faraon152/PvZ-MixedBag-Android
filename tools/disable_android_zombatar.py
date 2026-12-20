#!/usr/bin/env python3
"""Disable the unsupported Zombatar widget on Android without changing other platforms."""
from pathlib import Path

path = Path("third_party/PvZ-Portable/src/Lawn/Widget/GameSelector.cpp")
source = path.read_text(encoding="utf-8")

def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one match, found {count}")
    source = source.replace(old, new, 1)

replace_once(
    '\tmLoadedResourceNames.push_back("DelayLoad_Zombatar");\n',
    '#if !defined(__ANDROID__)\n\tmLoadedResourceNames.push_back("DelayLoad_Zombatar");\n#endif\n',
    "Zombatar resource preload",
)
replace_once(
    '\tmZombatarWidget = std::make_unique<ZombatarWidget>(this);\n',
    '#if !defined(__ANDROID__)\n\tmZombatarWidget = std::make_unique<ZombatarWidget>(this);\n#endif\n',
    "Zombatar widget construction",
)
replace_once(
    '\t\tmZombatarWidget->Move(aNewX + BOARD_WIDTH, aNewY);\n',
    '#if !defined(__ANDROID__)\n\t\tmZombatarWidget->Move(aNewX + BOARD_WIDTH, aNewY);\n#endif\n',
    "Zombatar slide update",
)
replace_once(
    '\ttheWidgetManager->AddWidget(mZombatarWidget.get());\n',
    '#if !defined(__ANDROID__)\n\ttheWidgetManager->AddWidget(mZombatarWidget.get());\n#endif\n',
    "Zombatar manager add",
)
replace_once(
    '\ttheWidgetManager->RemoveWidget(mZombatarWidget.get());\n',
    '#if !defined(__ANDROID__)\n\ttheWidgetManager->RemoveWidget(mZombatarWidget.get());\n#endif\n',
    "Zombatar manager remove",
)
replace_once(
    '\tmWidgetManager->BringToFront(mZombatarWidget.get());\n',
    '#if !defined(__ANDROID__)\n\tmWidgetManager->BringToFront(mZombatarWidget.get());\n#endif\n',
    "Zombatar z-order",
)
replace_once(
    '\tmZombatarButton->mDisabled = false;\n\tmZombatarButton->mVisible = true;\n',
    '#if defined(__ANDROID__)\n\tmZombatarButton->mDisabled = true;\n\tmZombatarButton->mVisible = false;\n#else\n\tmZombatarButton->mDisabled = false;\n\tmZombatarButton->mVisible = true;\n#endif\n',
    "Zombatar button visibility",
)
path.write_text(source, encoding="utf-8")
print("Android GameSelector no longer loads or constructs ZombatarWidget; desktop behavior is unchanged.")
