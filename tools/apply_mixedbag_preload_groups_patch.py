#!/usr/bin/env python3
"""Allow Mixed Bag preload-only groups through PvZ-Portable's extraction hook."""
from pathlib import Path

target = Path("third_party/PvZ-Portable/src/PvzpLib/PvzpCommon.cpp")
source = target.read_text(encoding="utf-8")

old = """\tif (HadError())
\t{
\t\tgSexyAppBase->ShowResourceError(true);
\t\treturn false;
\t}

\tif (gExtractResourcesByName && !gExtractResourcesByName(this, theGroup.c_str()))
\t{
\t\tgSexyAppBase->ShowResourceError(true);
\t\treturn false;
\t}
"""
new = """\tif (HadError())
\t{
\t\tconst std::string aDiag = std::string("RESOURCE_FAIL stage=PvzpResourceManager::LoadResources group=") +
\t\t\ttheGroup + " hadError=1 error=" + GetErrorText();
\t\tPvzAndroidStartupFileLog(aDiag.c_str());
\t\tgSexyAppBase->ShowResourceError(true);
\t\treturn false;
\t}

\tif (gExtractResourcesByName && !gExtractResourcesByName(this, theGroup.c_str()))
\t{
\t\t// Mixed Bag stores these two groups as runtime-alias preload assets.
\t\t// They have no generated C++ IMAGE_* globals for ExtractResourcesByName
\t\t// to populate, but their resources have already been loaded above.
\t\tif (theGroup == "DelayLoad_Achievements" || theGroup == "DelayLoad_QuickPlay")
\t\t{
\t\t\tconst std::string aDiag = "Extract skipped (Mixed Bag preload-only group): " + theGroup;
\t\t\tPvzAndroidStartupFileLog(aDiag.c_str());
\t\t}
\t\telse
\t\t{
\t\t\tconst std::string aDiag = std::string("RESOURCE_FAIL stage=ExtractResourcesByName group=") +
\t\t\t\ttheGroup + " hadError=0 error=" + GetErrorText();
\t\t\tPvzAndroidStartupFileLog(aDiag.c_str());
\t\t\tgSexyAppBase->ShowResourceError(true);
\t\t\treturn false;
\t\t}
\t}
"""
if source.count(old) == 1:
    source = source.replace(old, new, 1)
elif new not in source:
    raise SystemExit("Could not locate unique PvzpResourceManager::LoadResources extraction block")

header = Path("third_party/PvZ-Portable/src/LawnApp.h").read_text(encoding="utf-8")
if "PvzAndroidStartupFileLog" not in header:
    raise SystemExit("PvzAndroidStartupFileLog declaration is missing; apply Android import/M0 patches first")

target.write_text(source, encoding="utf-8")
print("Patched preload-only Mixed Bag groups and extraction-stage diagnostics.")
