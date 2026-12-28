#!/usr/bin/env python3
"""Add precise Android resource-loading diagnostics to the pinned PvZ-Portable source."""
from pathlib import Path

root = Path("third_party/PvZ-Portable")
resource = root / "src/SexyAppFramework/misc/ResourceManager.cpp"
s = resource.read_text(encoding="utf-8")
include = '#include "PerfTimer.h"'
include_new = include + '\n#include "Log.h"'
if include in s:
    if s.count(include) != 1:
        raise SystemExit("ResourceManager include anchor is not unique")
    s = s.replace(include, include_new, 1)
elif '#include "Log.h"' not in s:
    raise SystemExit("ResourceManager logging include anchor not found")

old_fail = """bool ResourceManager::Fail(const std::string& theErrorText)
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
new_fail = """bool ResourceManager::Fail(const std::string& theErrorText)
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
		LogErrorLn("Android resource diagnostic: {}", mError);
	}

	return false;
}"""
if old_fail in s:
    s = s.replace(old_fail, new_fail, 1)
elif new_fail not in s:
    raise SystemExit("ResourceManager::Fail body is neither original nor already instrumented")
resource.write_text(s, encoding="utf-8")

lawn = root / "src/LawnApp.cpp"
s = lawn.read_text(encoding="utf-8")
old_load = """	if (mResourceManager->HadError() || !ExtractResourcesByName(mResourceManager.get(), theGroupName))
	{
		ShowResourceError();
		mLoadingFailed = true;
	}"""
new_load = """	const bool hadResourceError = mResourceManager->HadError();
	const bool extractedGroup = hadResourceError ? false :
		ExtractResourcesByName(mResourceManager.get(), theGroupName);
	if (hadResourceError || !extractedGroup)
	{
		PvzpLogLn("Android resource diagnostic: group='{}', hadError={}, extracted={}, error='{}'",
			theGroupName, hadResourceError, extractedGroup, mResourceManager->GetErrorText());
		ShowResourceError();
		mLoadingFailed = true;
	}"""
if old_load in s:
    if s.count(old_load) != 1:
        raise SystemExit("LawnApp::LoadGroup failure block is not unique")
    s = s.replace(old_load, new_load, 1)
elif new_load not in s:
    raise SystemExit("LawnApp::LoadGroup failure block is neither original nor instrumented")
lawn.write_text(s, encoding="utf-8")
print("Installed exact resource error and failing resource-group diagnostics.")
