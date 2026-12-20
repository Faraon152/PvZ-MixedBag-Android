#!/usr/bin/env python3
"""Show Android system bars and add diagnostics around the title-screen transition."""
from pathlib import Path
import re

manifest = Path("android/app/src/main/AndroidManifest.xml")
s = manifest.read_text(encoding="utf-8")
old = 'android:theme="@android:style/Theme.NoTitleBar.Fullscreen"'
new = 'android:theme="@android:style/Theme.Material.NoActionBar"'
if s.count(old) != 1:
    raise SystemExit(f"Fullscreen manifest theme: expected 1 match, found {s.count(old)}")
manifest.write_text(s.replace(old, new, 1), encoding="utf-8")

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
        // Keep Android status and navigation bars visible. The game remains
        // landscape, but no longer occupies the display in immersive mode.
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
if s.count(old_method) != 1:
    raise SystemExit(f"Activity system UI method: expected 1 match, found {s.count(old_method)}")
activity.write_text(s.replace(old_method, new_method, 1), encoding="utf-8")

title = Path("src/Lawn/Widget/TitleScreen.cpp")
s = title.read_text(encoding="utf-8")
pattern = r"(void\s+TitleScreen::ButtonDepress\s*\(\s*int\s+theId\s*\)\s*\{\s*)"
s, count = re.subn(
    pattern,
    r'\1\tPvzpLogLn("Android input trace: TitleScreen::ButtonDepress id={}, loadingComplete={}", theId, mLoadingThreadComplete);\n',
    s,
    count=1,
)
if count != 1:
    raise SystemExit(f"TitleScreen button handler: expected 1 match, found {count}")
title_mouse = title.read_text(encoding="utf-8")
mouse_pattern = r"void\\s+TitleScreen::MouseDown\\s*\\([^)]*\\)\\s*\\{.*?\\n\\}"
mouse_replacement = """void TitleScreen::MouseDown([[maybe_unused]] int x, [[maybe_unused]] int y, [[maybe_unused]] int theClickCount)
{
    // The framework's atomic completion flag is authoritative. Refresh the
    // title-screen mirror on touch so a delayed Update() cannot leave Start disabled.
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
}
"""
title, count = re.subn(mouse_pattern, lambda _: mouse_replacement, title_mouse, count=1, flags=re.S)
if count != 1:
    raise SystemExit(f"TitleScreen MouseDown handler: expected 1 match, found {count}")
title.write_text(title, encoding="utf-8")

title = title.read_text(encoding="utf-8")
pattern = r"(void\\s+TitleScreen::ButtonDepress\\s*\\(\\s*int\\s+theId\\s*\\)\\s*\\{\\s*)"
title, count = re.subn(
    pattern,
    r'\\1\\tPvzpLogLn("Android input trace: ButtonDepress id={}, localComplete={}, threadComplete={}", theId, mLoadingThreadComplete, mApp->mLoadingThreadCompleted.load());\\n',
    title,
    count=1,
)
if count != 1:
    raise SystemExit(f"TitleScreen button handler: expected 1 match, found {count}")
title.write_text(title, encoding="utf-8")

title.write_text(s, encoding="utf-8")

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
print("Android system bars are visible; title-screen input and selector transition are logged.")
