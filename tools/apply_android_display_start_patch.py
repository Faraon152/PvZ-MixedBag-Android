#!/usr/bin/env python3
"""Keep Android system bars visible and make title-screen loading/input robust."""
from pathlib import Path
import re

manifest = Path("android/app/src/main/AndroidManifest.xml")
s = manifest.read_text(encoding="utf-8")
old = 'android:theme="@android:style/Theme.NoTitleBar.Fullscreen"'
new = 'android:theme="@android:style/Theme.Material.NoActionBar"'
if old in s:
    if s.count(old) != 1:
        raise SystemExit(f"Fullscreen manifest theme: expected 1 match, found {s.count(old)}")
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("Android manifest theme is neither the expected fullscreen nor patched theme")
manifest.write_text(s, encoding="utf-8")

activity = Path("android/app/src/main/java/io/github/wszqkzqk/pvzportable/PvZPortableActivity.java")
s = activity.read_text(encoding="utf-8")
old_method = """    private void hideSystemUI() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            Window window = getWindow();
            window.setDecorFitsSystemWindows(false);
            WindowInsetsController controller = window.getInsetsController();
            if (controller != null) {
                controller.hide(WindowInsets.Type.statusBars() | WindowInsets.Type.navigationBars());
                controller.setSystemBarsBehavior(
                    WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
            }
        } else {
            getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        }
    }"""
new_method = """    private void hideSystemUI() {
        // Keep Android status and navigation bars visible; retain landscape mode.
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            Window window = getWindow();
            window.setDecorFitsSystemWindows(true);
            WindowInsetsController controller = window.getInsetsController();
            if (controller != null) {
                controller.show(WindowInsets.Type.statusBars() | WindowInsets.Type.navigationBars());
            }
        } else {
            getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_VISIBLE);
        }
    }"""
if old_method in s:
    s = s.replace(old_method, new_method, 1)
elif new_method not in s:
    raise SystemExit("Android system UI method is neither original nor patched")
activity.write_text(s, encoding="utf-8")

title = Path("src/Lawn/Widget/TitleScreen.cpp")
s = title.read_text(encoding="utf-8")
mouse_pattern = r"void\s+TitleScreen::MouseDown\s*\([^)]*\)\s*\{.*?\n\}"
mouse_replacement = """void TitleScreen::MouseDown([[maybe_unused]] int x, [[maybe_unused]] int y, [[maybe_unused]] int theClickCount)
{
    // The framework's atomic flag is authoritative. Synchronize the title
    // screen's local flag on touch in case its Update() missed the transition.
    const bool loadingCompleted = mApp->mLoadingThreadCompleted.load();
    if (!mLoadingThreadComplete && loadingCompleted)
    {
        mLoadingThreadComplete = true;
        mStartButton->SetDisabled(false);
        PvzpLogLn("Android input trace: loading completion synchronized on touch");
    }

    PvzpLogLn("Android input trace: MouseDown x={}, y={}, localComplete={}, threadComplete={}, buttonDisabled={}",
        x, y, mLoadingThreadComplete, loadingCompleted, mStartButton->mDisabled);

    if (mLoadingThreadComplete)
    {
        mApp->PlaySample(Sexy::SOUND_BUTTONCLICK);
        mApp->LoadingCompleted();
    }
}"""
s, count = re.subn(mouse_pattern, lambda _: mouse_replacement, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit(f"TitleScreen MouseDown handler: expected 1 match, found {count}")

button_pattern = r"(void\s+TitleScreen::ButtonDepress\s*\(\s*int\s+theId\s*\)\s*\{\s*)"
s, count = re.subn(
    button_pattern,
    r'\1\tPvzpLogLn("Android input trace: ButtonDepress id={}, localComplete={}, threadComplete={}", theId, mLoadingThreadComplete, mApp->mLoadingThreadCompleted.load());\n',
    s,
    count=1,
)
if count != 1:
    raise SystemExit(f"TitleScreen ButtonDepress handler: expected 1 match, found {count}")

title.write_text(s, encoding="utf-8")

# Android may deliver a valid touch sequence while the native window focus
# flag is transiently false (system bars / activity insets). The button's
# visual pressed state already confirms the pointer is over it; do not discard
# the release solely because WidgetManager::mHasFocus is false on Android.
button = Path("src/SexyAppFramework/widget/ButtonWidget.cpp")
s = button.read_text(encoding="utf-8")
old = """\tif (mIsOver && mWidgetManager->mHasFocus)
\t\tmButtonListener->ButtonDepress(mId);"""
new = """#if defined(__ANDROID__) && !defined(__TERMUX__)
\t// Android touch input is authoritative here. Window focus can briefly be
\t// false while system bars/insets are being handled, even though the button
\t// received the down event and is still under the pointer on release.
\tif (mIsOver)
\t\tmButtonListener->ButtonDepress(mId);
#else
\tif (mIsOver && mWidgetManager->mHasFocus)
\t\tmButtonListener->ButtonDepress(mId);
#endif"""
if old in s:
    if s.count(old) != 1:
        raise SystemExit(f"ButtonWidget MouseUp condition: expected 1 match, found {s.count(old)}")
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("ButtonWidget MouseUp condition is neither original nor patched")
button.write_text(s, encoding="utf-8")

lawn = Path("src/LawnApp.cpp")
s = lawn.read_text(encoding="utf-8")
pattern = r"(void\s+LawnApp::LoadingCompleted\s*\(\s*\)\s*\{)"
s, count = re.subn(
    pattern,
    r'\1\n\tPvzpLogLn("Android input trace: LawnApp::LoadingCompleted entered");',
    s,
    count=1,
)
if count != 1:
    raise SystemExit(f"LoadingCompleted entry: expected 1 match, found {count}")
pattern = r"(void\s+LawnApp::LoadingCompleted\s*\(\s*\)\s*\{.*?\n\tShowGameSelector\(\);)"
s, count = re.subn(
    pattern,
    r'\1\n\tPvzpLogLn("Android input trace: GameSelector creation returned");',
    s,
    count=1,
    flags=re.S,
)
if count != 1:
    raise SystemExit(f"LoadingCompleted ShowGameSelector: expected 1 match, found {count}")
lawn.write_text(s, encoding="utf-8")
print("Android system bars are visible; title loading state is synchronized and input is traced.")


# Persistent Start-transition checkpoints. The logger is exported by the
# preceding apply_pak_import_patch.py step and writes to pvz-startup.log.
def replace_once(source, old, new, label):
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit(f"{label}: expected one source match, found {count}")
    return source.replace(old, new, 1)

lawn = Path("src/LawnApp.cpp")
s = lawn.read_text(encoding="utf-8")
s = replace_once(
    s,
    "void LawnApp::LoadingCompleted()\\n{",
    "void LawnApp::LoadingCompleted()\\n{\\n\\tPvzAndroidStartupFileLog(\\"LoadingCompleted entered\\");",
    "LoadingCompleted entry",
)
s = replace_once(
    s,
    '\\tmResourceManager->DeleteImage("IMAGE_TITLESCREEN");',
    '\\tmResourceManager->DeleteImage("IMAGE_TITLESCREEN");\\n\\tPvzAndroidStartupFileLog("LoadingCompleted: IMAGE_TITLESCREEN deleted");',
    "title image deletion",
)
s = replace_once(
    s,
    "void LawnApp::ShowGameSelector()\\n{",
    "void LawnApp::ShowGameSelector()\\n{\\n\\tPvzAndroidStartupFileLog(\\"ShowGameSelector entered\\");",
    "ShowGameSelector entry",
)
s = replace_once(
    s,
    "\\tmWidgetManager->SetFocus(mGameSelector.get());",
    "\\tmWidgetManager->SetFocus(mGameSelector.get());\\n\\tPvzAndroidStartupFileLog(\\"ShowGameSelector exit: selector focused\\");",
    "ShowGameSelector exit",
)
lawn.write_text(s, encoding="utf-8")

selector = Path("src/Lawn/Widget/GameSelector.cpp")
s = selector.read_text(encoding="utf-8")
s = replace_once(
    s,
    '\\tfor (std::string& resource : mLoadedResourceNames)\\n\\t\\tPvzpLoadResources(resource.c_str());',
    '\\tfor (std::string& resource : mLoadedResourceNames)\\n\\t{\\n\\t\\tPvzAndroidStartupFileLog((std::string("GameSelector: before PvzpLoadResources: ") + resource).c_str());\\n\\t\\tPvzpLoadResources(resource.c_str());\\n\\t\\tPvzAndroidStartupFileLog((std::string("GameSelector: after PvzpLoadResources: ") + resource).c_str());\\n\\t}',
    "GameSelector delayed resource load",
)
s = replace_once(
    s,
    '\\tReanimation* aSelectorReanim = mApp->AddReanimation(0.5f, 0.5f, 0, ReanimationType::REANIM_SELECTOR_SCREEN);',
    '\\tReanimation* aSelectorReanim = mApp->AddReanimation(0.5f, 0.5f, 0, ReanimationType::REANIM_SELECTOR_SCREEN);\\n\\tPvzAndroidStartupFileLog("GameSelector: selector AddReanimation returned");',
    "selector AddReanimation",
)
s = replace_once(
    s,
    '\\tSyncProfile(false);',
    '\\tSyncProfile(false);\\n\\tPvzAndroidStartupFileLog("GameSelector: SyncProfile(false) returned");',
    "SyncProfile",
)
s = replace_once(
    s,
    '\\tmAchievementsWidget = std::make_unique<AchievementsWidget>(this->mApp);',
    '\\tmAchievementsWidget = std::make_unique<AchievementsWidget>(this->mApp);\\n\\tPvzAndroidStartupFileLog("GameSelector: AchievementsWidget constructed");',
    "AchievementsWidget",
)
s = replace_once(
    s,
    "void GameSelector::Draw(Graphics* g)\\n{",
    "void GameSelector::Draw(Graphics* g)\\n{\\n\\tstatic bool aLoggedFirstFrame = false;\\n\\tif (!aLoggedFirstFrame)\\n\\t{\\n\\t\\tPvzAndroidStartupFileLog(\\"GameSelector::Draw first frame\\");\\n\\t\\taLoggedFirstFrame = true;\\n\\t}",
    "GameSelector first draw",
)
selector.write_text(s, encoding="utf-8")

# Capture the actual fatal/resource error before SDL displays a modal dialog.
base = Path("src/SexyAppFramework/SexyAppBase.cpp")
s = base.read_text(encoding="utf-8")
old_popup = '\\t\\tif (std::this_thread::get_id() == mPrimaryThreadId)\\n\\t\\t\\tSDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, "FATAL ERROR", theString.c_str(), nullptr);'
new_popup = '\\t\\tif (std::this_thread::get_id() == mPrimaryThreadId)\\n\\t\\t{\\n\\t\\t\\tconst char* aLogPath = SDL_GetAndroidExternalStoragePath();\\n\\t\\t\\tif (aLogPath != nullptr) std::ofstream(std::string(aLogPath) + "/pvz-startup.log", std::ios::app) << "Popup: " << theString << std::endl;\\n\\t\\t\\tSDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, "FATAL ERROR", theString.c_str(), nullptr);\\n\\t\\t}'
s = replace_once(s, old_popup, new_popup, "Popup error text")
old_resource = '\\tPopup(aMessage);'
new_resource = '\\tif (const char* aLogPath = SDL_GetAndroidExternalStoragePath(); aLogPath != nullptr)\\n\\t\\tstd::ofstream(std::string(aLogPath) + "/pvz-startup.log", std::ios::app) << "ShowResourceError: " << aError << std::endl;\\n\\tPopup(aMessage);'
s = replace_once(s, old_resource, new_resource, "ShowResourceError text")
base.write_text(s, encoding="utf-8")
print("Added persistent Start transition, selector construction, first-frame, and resource error checkpoints.")
