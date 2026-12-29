#!/usr/bin/env python3
"""Apply the first safe M3 engine fix to the pinned PvZ-Portable submodule."""
from pathlib import Path

path = Path("third_party/PvZ-Portable/src/Lawn/Zombie.cpp")
source = path.read_text(encoding="utf-8")
old = '\taReanim->AssignRenderGroupToPrefix("anim_bucket", RENDER_GROUP_HIDDEN);\n'
new = old + '\taReanim->AssignRenderGroupToPrefix("anim_brick", RENDER_GROUP_HIDDEN);\n'
if source.count(new) == 1:
    print("M3 anim_brick fix already present.")
elif source.count(old) == 1:
    source = source.replace(old, new, 1)
    path.write_text(source, encoding="utf-8")
    print("M3 anim_brick fix applied in Zombie::SetupReanimLayers.")
else:
    raise SystemExit("Expected unique anim_bucket hidden-prefix line; refusing unsafe patch")
