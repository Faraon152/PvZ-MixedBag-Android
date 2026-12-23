#!/usr/bin/env python3
"""Disable Zombatar construction and manager registration on Android."""
from pathlib import Path
import re

path = Path("third_party/PvZ-Portable/src/Lawn/Widget/GameSelector.cpp")
source = path.read_text(encoding="utf-8")

def replace_pattern(pattern: str, replacement: str, label: str, expected: int = 1) -> None:
    global source
    source, count = re.subn(pattern, replacement, source, flags=re.MULTILINE)
    if count != expected:
        raise SystemExit(f"{label}: expected {expected} match(es), found {count}")

# The pinned upstream file uses tabs and may be checked out with different
# newline conventions, so match complete source lines rather than byte strings.
replace_pattern(
    r'^[ \t]*mLoadedResourceNames\.push_back\("DelayLoad_Zombatar"\);[ \t]*\n',
    '#if !defined(__ANDROID__)\n\tmLoadedResourceNames.push_back("DelayLoad_Zombatar");\n#endif\n',
    "Zombatar resource preload",
)
replace_pattern(
    r'^[ \t]*mZombatarWidget = std::make_unique<ZombatarWidget>\(this\);[ \t]*\n',
    '#if !defined(__ANDROID__)\n\tmZombatarWidget = std::make_unique<ZombatarWidget>(this);\n#endif\n',
    "Zombatar widget construction",
)

# Guard every direct use of the optional widget. The button itself remains
# allocated, but is hidden and disabled on Android.
for label, pattern in [
    ("Zombatar slide update", r'^[ \t]*mZombatarWidget->Move\([^\n]*\);[ \t]*\n'),
    ("Zombatar manager add", r'^[ \t]*theWidgetManager->AddWidget\(mZombatarWidget\.get\(\)\);[ \t]*\n'),
    ("Zombatar manager remove", r'^[ \t]*theWidgetManager->RemoveWidget\(mZombatarWidget\.get\(\)\);[ \t]*\n'),
    ("Zombatar z-order", r'^[ \t]*mWidgetManager->BringToFront\(mZombatarWidget\.get\(\)\);[ \t]*\n'),
]:
    replace_pattern(pattern, lambda m: '#if !defined(__ANDROID__)\n' + m.group(0) + '#endif\n', label)

replace_pattern(
    r'^[ \t]*mZombatarButton->mDisabled = false;[ \t]*\n[ \t]*mZombatarButton->mVisible = true;[ \t]*\n',
    '#if defined(__ANDROID__)\n\tmZombatarButton->mDisabled = true;\n\tmZombatarButton->mVisible = false;\n#else\n\tmZombatarButton->mDisabled = false;\n\tmZombatarButton->mVisible = true;\n#endif\n',
    "Zombatar button visibility",
)

path.write_text(source, encoding="utf-8")
print("Android Zombatar preload, construction, and widget-manager calls are disabled; desktop behavior is unchanged.")
