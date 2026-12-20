#!/usr/bin/env python3
"""Show Android system bars and add diagnostics around the title-screen transition."""
from pathlib import Path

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
old = """void TitleScreen::ButtonDepress(int theId)
{
    switch (theId)"""
new = """void TitleScreen::ButtonDepress(int theId)
{
    PvzpLogLn("Android input trace: TitleScreen::ButtonDepress id={}, loadingComplete={}", theId, mLoadingThreadComplete);
    switch (theId)"""
if s.count(old) != 1:
    raise SystemExit(f"TitleScreen button handler: expected 1 match, found {s.count(old)}")
title.write_text(s.replace(old, new, 1), encoding="utf-8")

lawn = Path("src/LawnApp.cpp")
s = lawn.read_text(encoding="utf-8")
old = """void LawnApp::LoadingCompleted()
{
    mWidgetManager->RemoveWidget(mTitleScreen.get());"""
new = """void LawnApp::LoadingCompleted()
{
    PvzpLogLn("Android input trace: LawnApp::LoadingCompleted entered");
    mWidgetManager->RemoveWidget(mTitleScreen.get());"""
if s.count(old) != 1:
    raise SystemExit(f"LoadingCompleted entry: expected 1 match, found {s.count(old)}")
s = s.replace(old, new, 1)
old = """    ShowGameSelector();
}

void LawnApp::URLOpenFailed"""
new = """    PvzpLogLn("Android input trace: title screen removed; creating GameSelector");
    ShowGameSelector();
    PvzpLogLn("Android input trace: GameSelector creation returned");
}

void LawnApp::URLOpenFailed"""
if s.count(old) != 1:
    raise SystemExit(f"LoadingCompleted exit: expected 1 match, found {s.count(old)}")
s = s.replace(old, new, 1)
lawn.write_text(s, encoding="utf-8")
print("Android system bars are visible; title-screen input and selector transition are logged.")
