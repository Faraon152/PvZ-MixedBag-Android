#!/usr/bin/env python3
"""Log the original ResourceManager error before it is hidden by the generic dialog."""
from pathlib import Path

resource = Path("third_party/PvZ-Portable/src/SexyAppFramework/misc/ResourceManager.cpp")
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
print("Installed ResourceManager error logging; existing LoadGroup logger records group and error text.")
