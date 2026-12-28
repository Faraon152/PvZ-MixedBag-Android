#!/usr/bin/env python3
"""Install reproducible Android build identity and persistent resource diagnostics."""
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

logger = root / "src/PvzStartupFileLog.h"
logger.write_text("""#pragma once
#include <fstream>
#include <string>
#include <SDL3/SDL.h>

inline void PvzAndroidStartupFileLog(const std::string& message, bool reset = false)
{
#if defined(__ANDROID__) && !defined(__TERMUX__)
    const char* path = SDL_GetAndroidExternalStoragePath();
    if (path == nullptr) return;
    static bool initialized = false;
    const bool truncate = reset || !initialized;
    std::ofstream out(std::string(path) + "/pvz-startup.log",
        std::ios::out | (truncate ? std::ios::trunc : std::ios::app));
    if (out)
    {
        out << message << '\\n';
        out.flush();
        initialized = true;
    }
#else
    (void)message;
    (void)reset;
#endif
}
""", encoding="utf-8")

s = lawn.read_text(encoding="utf-8")
if '#include "PvzBuildInfo.h"' not in s:
    anchor = '#include "LawnApp.h"'
    if s.count(anchor) != 1:
        raise SystemExit("LawnApp.h include anchor is not unique")
    s = s.replace(anchor, anchor + '\n#include "PvzBuildInfo.h"\n#include "PvzStartupFileLog.h"', 1)

# Start a fresh log for every process and bind it to the exact CI artifact.
init_anchor = '\tSexyApp::Init();'
if s.count(init_anchor) != 1:
    raise SystemExit("SexyApp::Init anchor is not unique")
s = s.replace(init_anchor,
    '\tPvzAndroidStartupFileLog(std::string("BUILD_SHA=") + PVZ_BUILD_SHA + " RUN_NUMBER=" + PVZ_BUILD_RUN_NUMBER, true);\n'
    '\tPvzAndroidStartupFileLog("LawnApp::Init: entering SexyApp::Init");\n'
    + init_anchor
    + '\n\tPvzAndroidStartupFileLog(std::string("LawnApp::Init: SexyApp::Init returned; shutdown=") + (mShutdown ? "1" : "0"));',
    1)

# Preserve the actual parser failure instead of only displaying the generic dialog.
parse_anchor = '\tif (!mResourceManager->ParseResourcesFile("properties/resources.xml"))\n\t{'
if s.count(parse_anchor) != 1:
    raise SystemExit("resources.xml failure anchor is not unique")
s = s.replace(parse_anchor,
    parse_anchor + '\n\t\tPvzAndroidStartupFileLog("RESOURCE_FAIL stage=ParseResourcesFile error=" + mResourceManager->GetErrorText());',
    1)

# The three compatibility preloads must use the engine's group acquisition API.
for group in ("DelayLoad_Achievements", "DelayLoad_AwardScreen", "DelayLoad_QuickPlay"):
    old = f'if (!mResourceManager->LoadResources("{group}"))'
    new = f'if (!mResourceManager->AcquireGroup("{group}"))'
    if s.count(old) != 1:
        raise SystemExit(f"Expected exactly one raw preload for {group}")
    s = s.replace(old, new, 1)
    show = '\t\tShowResourceError();'
    # Add a group-specific file diagnostic immediately before its generic error UI.
    start = s.index(new)
    pos = s.index(show, start)
    s = s[:pos] + f'\t\tPvzAndroidStartupFileLog("RESOURCE_FAIL group={group} error=" + mResourceManager->GetErrorText());\n' + s[pos:]

lawn.write_text(s, encoding="utf-8")

# ResourceManager::Fail is the common error funnel for parse and resource-load failures.
r = resource.read_text(encoding="utf-8")
if '#include "PvzStartupFileLog.h"' not in r:
    anchor = '#include "ResourceManager.h"'
    if r.count(anchor) != 1:
        raise SystemExit("ResourceManager include anchor is not unique")
    r = r.replace(anchor, anchor + '\n#include "PvzStartupFileLog.h"', 1)
old = """bool ResourceManager::Fail(const std::string& theErrorText)
{
	if (!mHasFailed)
	{
		mHasFailed = true;
		if (mXMLParser==nullptr)
		{
			mError = theErrorText;
			return false;
		}

		int aLineNum = mXMLParser->GetCurrentLineNum();

		mError = theErrorText;

		if (aLineNum > 0)
			mError += std::format(" on Line {}", aLineNum);

		if (mXMLParser->GetFileName().length() > 0)
			mError += " in File '" + mXMLParser->GetFileName() + "'";
	}

	return false;
}"""
new = """bool ResourceManager::Fail(const std::string& theErrorText)
{
	if (!mHasFailed)
	{
		mHasFailed = true;
		mError = theErrorText;
		if (mXMLParser != nullptr)
		{
			int aLineNum = mXMLParser->GetCurrentLineNum();
			if (aLineNum > 0)
				mError += std::format(" on Line {}", aLineNum);
			if (mXMLParser->GetFileName().length() > 0)
				mError += " in File '" + mXMLParser->GetFileName() + "'";
		}
		PvzAndroidStartupFileLog("RESOURCE_FAIL " + mError);
	}

	return false;
}"""
if old in r:
    r = r.replace(old, new, 1)
elif 'LogErrorLn("Android resource diagnostic: {}", mError);' in r:
    r = r.replace(
        'LogErrorLn("Android resource diagnostic: {}", mError);',
        'LogErrorLn("Android resource diagnostic: {}", mError);\\n\\t\\tPvzAndroidStartupFileLog("RESOURCE_FAIL " + mError);',
        1,
    )
elif 'PvzAndroidStartupFileLog("RESOURCE_FAIL " + mError);' not in r:
    raise SystemExit("ResourceManager::Fail body did not match expected upstream/diagnostics revision")
resource.write_text(r, encoding="utf-8")
print(f"M0 diagnostics installed for BUILD_SHA={sha}, RUN_NUMBER={run}; preload groups use AcquireGroup().")
