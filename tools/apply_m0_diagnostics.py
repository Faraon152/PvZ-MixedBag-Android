#!/usr/bin/env python3
"""Install reproducible M0 build identity and resource diagnostics."""
from pathlib import Path
import os

root = Path("third_party/PvZ-Portable")
lawn = root / "src/LawnApp.cpp"
resource = root / "src/SexyAppFramework/misc/ResourceManager.cpp"
if not lawn.is_file() or not resource.is_file():
    raise SystemExit("Pinned PvZ-Portable sources were not checked out")

sha = os.environ.get("GITHUB_SHA", "unknown")
run = os.environ.get("GITHUB_RUN_NUMBER", "0")
(root / "src/PvzBuildInfo.h").write_text(
    "#pragma once\n"
    f'#define PVZ_BUILD_SHA "{sha}"\n'
    f'#define PVZ_BUILD_RUN_NUMBER "{run}"\n',
    encoding="utf-8",
)

s = lawn.read_text(encoding="utf-8")
if '#include "PvzBuildInfo.h"' not in s:
    anchor = '#include "LawnApp.h"'
    if s.count(anchor) != 1:
        raise SystemExit("LawnApp.h include anchor is not unique")
    s = s.replace(anchor, anchor + '\n#include "PvzBuildInfo.h"', 1)

init_anchor = '\tSexyApp::Init();'
if s.count(init_anchor) != 1:
    raise SystemExit("SexyApp::Init anchor is not unique")
s = s.replace(
    init_anchor,
    '\tPvzAndroidStartupFileLog((std::string("BUILD_SHA=") + PVZ_BUILD_SHA + " RUN_NUMBER=" + PVZ_BUILD_RUN_NUMBER).c_str(), true);\n'
    '\tPvzAndroidStartupFileLog("LawnApp::Init: entering SexyApp::Init");\n'
    + init_anchor
    + '\n\tPvzAndroidStartupFileLog((std::string("LawnApp::Init: SexyApp::Init returned; shutdown=") + (mShutdown ? "1" : "0")).c_str());',
    1,
)

parse_anchor = '\tif (!mResourceManager->ParseResourcesFile("properties/resources.xml"))\n\t{'
if s.count(parse_anchor) != 1:
    raise SystemExit("resources.xml failure anchor is not unique")
s = s.replace(
    parse_anchor,
    parse_anchor + '\n\t\tPvzAndroidStartupFileLog((std::string("RESOURCE_FAIL stage=ParseResourcesFile error=") + mResourceManager->GetErrorText()).c_str());',
    1,
)

for group in ("DelayLoad_Achievements", "DelayLoad_AwardScreen", "DelayLoad_QuickPlay"):
    old = f'if (!mResourceManager->LoadResources("{group}"))'
    new = f'if (!mResourceManager->AcquireGroup("{group}"))'
    if s.count(old) != 1:
        raise SystemExit(f"Expected exactly one raw preload for {group}")
    s = s.replace(old, new, 1)
    start = s.index(new)
    show = '\t\tShowResourceError();'
    pos = s.index(show, start)
    log = f'\t\tPvzAndroidStartupFileLog((std::string("RESOURCE_FAIL group={group} error=") + mResourceManager->GetErrorText()).c_str());\n'
    s = s[:pos] + log + s[pos:]

lawn.write_text(s, encoding="utf-8")

r = resource.read_text(encoding="utf-8")
decl = "void PvzAndroidStartupFileLog(const char* message, bool reset = false);"
if decl not in r:
    anchor = '#include "ResourceManager.h"'
    if r.count(anchor) != 1:
        raise SystemExit("ResourceManager include anchor is not unique")
    r = r.replace(anchor, anchor + "\n" + decl, 1)

# The preceding diagnostics patch adds this LogErrorLn call. Insert a real
# newline and use the one existing const-char logger, avoiding overloads.
# Record the exact resource that makes a group load stop. A failed
# DoLoad* can return false without preserving a useful GetErrorText().
needle_load = 'return DoLoadImage(anImageRes);'
if s.count(needle_load) != 1:
    raise SystemExit("DoLoadImage return anchor is not unique")
s = s.replace(
    needle_load,
    'bool aLoaded = DoLoadImage(anImageRes);\n'
    '\t\t\t\tif (!aLoaded) { std::string aDiag = std::string("RESOURCE_FAIL group=") + mCurResGroup + " id=" + aRes->mId + " path=" + aRes->mPath + " error=" + GetErrorText(); PvzAndroidStartupFileLog(aDiag.c_str()); }\n'
    '\t\t\t\treturn aLoaded;',
    1,
)
for kind, var in [("Sound", "aSoundRes"), ("Font", "aFontRes")]:
    needle_load = f'return DoLoad{kind}({var});'
    if s.count(needle_load) != 1:
        raise SystemExit(f"DoLoad{kind} return anchor is not unique")
    s = s.replace(
        needle_load,
        f'bool aLoaded = DoLoad{kind}({var});\n'
        '\t\t\t\tif (!aLoaded) { std::string aDiag = std::string("RESOURCE_FAIL group=") + mCurResGroup + " id=" + aRes->mId + " path=" + aRes->mPath + " error=" + GetErrorText(); PvzAndroidStartupFileLog(aDiag.c_str()); }\n'
        '\t\t\t\treturn aLoaded;',
        1,
    )

needle = 'LogErrorLn("Android resource diagnostic: {}", mError);'
if needle in r and 'PvzAndroidStartupFileLog((std::string("RESOURCE_FAIL ") + mError).c_str());' not in r:
    r = r.replace(
        needle,
        needle + '\n\t\tPvzAndroidStartupFileLog((std::string("RESOURCE_FAIL ") + mError).c_str());',
        1,
    )
elif 'PvzAndroidStartupFileLog((std::string("RESOURCE_FAIL ") + mError).c_str());' not in r:
    raise SystemExit("Could not find ResourceManager::Fail diagnostic insertion point")
resource.write_text(r, encoding="utf-8")
print(f"M0 installed: BUILD_SHA={sha}, RUN_NUMBER={run}; AcquireGroup preloads and persistent failure logging enabled.")
