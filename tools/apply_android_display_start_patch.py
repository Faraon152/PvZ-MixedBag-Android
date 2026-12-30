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
    PvzAndroidStartupFileLog("TitleScreen::MouseDown entered");
    // The framework's atomic flag is authoritative. Synchronize the title
    // screen's local flag on touch in case its Update() missed the transition.
    const bool loadingCompleted = mApp->mLoadingThreadCompleted.load();
    if (!mLoadingThreadComplete && loadingCompleted)
    {
        mLoadingThreadComplete = true;
        mStartButton->SetDisabled(false);
        PvzAndroidStartupFileLog("TitleScreen::MouseDown: loading completion synchronized on touch");
    }

    if (mLoadingThreadComplete)
    {
        PvzAndroidStartupFileLog("TitleScreen::MouseDown: calling LoadingCompleted");
        mApp->PlaySample(Sexy::SOUND_BUTTONCLICK);
        mApp->LoadingCompleted();
    }
    else
    {
        PvzAndroidStartupFileLog("TitleScreen::MouseDown: ignored while loading");
    }
}"""
s, count = re.subn(mouse_pattern, lambda _: mouse_replacement, s, count=1, flags=re.S)
if count != 1:
    raise SystemExit(f"TitleScreen MouseDown handler: expected 1 match, found {count}")

button_pattern = r"(void\s+TitleScreen::ButtonDepress\s*\(\s*int\s+theId\s*\)\s*\{\s*)"
s, count = re.subn(
    button_pattern,
    r'\1\tPvzAndroidStartupFileLog("TitleScreen::ButtonDepress entered");\n',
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
    """void LawnApp::LoadingCompleted()
{""",
    """void LawnApp::LoadingCompleted()
{
	PvzAndroidStartupFileLog("LoadingCompleted entered");""",
    "LoadingCompleted entry",
)
s = replace_once(
    s,
    """	mResourceManager->DeleteImage("IMAGE_TITLESCREEN");""",
    """	mResourceManager->DeleteImage("IMAGE_TITLESCREEN");
	PvzAndroidStartupFileLog("LoadingCompleted: IMAGE_TITLESCREEN deleted");""",
    "title image deletion",
)
s = replace_once(
    s,
    """void LawnApp::ShowGameSelector()
{""",
    """void LawnApp::ShowGameSelector()
{
	PvzAndroidStartupFileLog("ShowGameSelector entered");""",
    "ShowGameSelector entry",
)
s = replace_once(
    s,
    """	mWidgetManager->BringToBack(mGameSelector.get());
	mWidgetManager->SetFocus(mGameSelector.get());""",
    """	mWidgetManager->BringToBack(mGameSelector.get());
	mWidgetManager->SetFocus(mGameSelector.get());
	PvzAndroidStartupFileLog("ShowGameSelector exit: selector focused");""",
    "ShowGameSelector exit",
)
lawn.write_text(s, encoding="utf-8")

selector = Path("src/Lawn/Widget/GameSelector.cpp")
s = selector.read_text(encoding="utf-8")
# Newer upstream versions use ResourceManager::GroupHolder and no longer
# keep the legacy mLoadedResourceNames vector.
legacy_delayed_load = """\tfor (std::string& resource : mLoadedResourceNames)
\t\tPvzpLoadResources(resource.c_str());"""
if legacy_delayed_load in s:
    s = replace_once(
        s,
        legacy_delayed_load,
        """\tfor (std::string& resource : mLoadedResourceNames)
\t{
\t\tPvzAndroidStartupFileLog((std::string("GameSelector: before PvzpLoadResources: ") + resource).c_str());
\t\tPvzpLoadResources(resource.c_str());
\t\tPvzAndroidStartupFileLog((std::string("GameSelector: after PvzpLoadResources: ") + resource).c_str());
\t}""",
        "GameSelector delayed resource load",
    )
else:
    print("Skipped legacy GameSelector delayed-load trace; upstream uses ResourceGroups.")
s = replace_once(
    s,
    """	Reanimation* aSelectorReanim = mApp->AddReanimation(0.5f, 0.5f, 0, ReanimationType::REANIM_SELECTOR_SCREEN);""",
    """	Reanimation* aSelectorReanim = mApp->AddReanimation(0.5f, 0.5f, 0, ReanimationType::REANIM_SELECTOR_SCREEN);
	PvzAndroidStartupFileLog("GameSelector: selector AddReanimation returned");""",
    "selector AddReanimation",
)
s = replace_once(
    s,
    """	SyncProfile(false);""",
    """	SyncProfile(false);
	PvzAndroidStartupFileLog("GameSelector: SyncProfile(false) returned");""",
    "SyncProfile",
)
s = replace_once(
    s,
    """	mAchievementsWidget = std::make_unique<AchievementsWidget>(this->mApp);""",
    """	mAchievementsWidget = std::make_unique<AchievementsWidget>(this->mApp);
	PvzAndroidStartupFileLog("GameSelector: AchievementsWidget constructed");""",
    "AchievementsWidget",
)
s = replace_once(
    s,
    """void GameSelector::Draw(Graphics* g)
{""",
    """void GameSelector::Draw(Graphics* g)
{
	static bool aLoggedFirstFrame = false;
	if (!aLoggedFirstFrame)
	{
		PvzAndroidStartupFileLog("GameSelector::Draw first frame");
		aLoggedFirstFrame = true;
	}""",
    "GameSelector first draw",
)
selector.write_text(s, encoding="utf-8")

# Capture the actual fatal/resource error before SDL displays a modal dialog.
base = Path("src/SexyAppFramework/SexyAppBase.cpp")
s = base.read_text(encoding="utf-8")
s = replace_once(
    s,
    """		if (std::this_thread::get_id() == mPrimaryThreadId)
			SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, "FATAL ERROR", theString.c_str(), nullptr);""",
    """		if (std::this_thread::get_id() == mPrimaryThreadId)
		{
			const char* aLogPath = SDL_GetAndroidExternalStoragePath();
			if (aLogPath != nullptr) std::ofstream(std::string(aLogPath) + "/pvz-startup.log", std::ios::app) << "Popup: " << theString << std::endl;
			SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, "FATAL ERROR", theString.c_str(), nullptr);
		}""",
    "Popup error text",
)
s = replace_once(
    s,
    """	Popup(aMessage);""",
    """	if (const char* aLogPath = SDL_GetAndroidExternalStoragePath(); aLogPath != nullptr)
		std::ofstream(std::string(aLogPath) + "/pvz-startup.log", std::ios::app) << "ShowResourceError: " << aError << std::endl;
	Popup(aMessage);""",
    "ShowResourceError text",
)
base.write_text(s, encoding="utf-8")
print("Added persistent Start transition, selector construction, first-frame, and resource error checkpoints.")


# Fine-grained first-menu-frame diagnostics. Keep this patch idempotent because
# evaluation builds may re-run it against an already patched worktree.
def insert_once(source, old, new, label):
    if new in source:
        return source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one source match, found {count}")
    return source.replace(old, new, 1)

def add_before_function_close(source, signature, marker, addition, label):
    if marker in source:
        return source
    start = source.find(signature)
    if start < 0:
        raise SystemExit(f"{label}: function signature not found")
    brace = source.find("{", start)
    depth = 0
    in_string = False
    escaped = False
    in_char = False
    line_comment = False
    block_comment = False
    i = brace
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if line_comment:
            if ch == "\n": line_comment = False
        elif block_comment:
            if ch == "*" and nxt == "/":
                block_comment = False
                i += 1
        elif in_string:
            if escaped: escaped = False
            elif ch == "\\": escaped = True
            elif ch == '"': in_string = False
        elif in_char:
            if escaped: escaped = False
            elif ch == "\\": escaped = True
            elif ch == "'": in_char = False
        elif ch == "/" and nxt == "/":
            line_comment = True
            i += 1
        elif ch == "/" and nxt == "*":
            block_comment = True
            i += 1
        elif ch == '"': in_string = True
        elif ch == "'": in_char = True
        elif ch == "{": depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return source[:i] + addition + source[i:]
        i += 1
    raise SystemExit(f"{label}: closing brace not found")

selector = Path("src/Lawn/Widget/GameSelector.cpp")
s = selector.read_text(encoding="utf-8")

s = insert_once(
    s,
    """void GameSelector::Draw(Graphics* g)
{""",
    """void GameSelector::Draw(Graphics* g)
{
\tstatic bool aLoggedDetailedFrame = false;\n\tif (!aLoggedDetailedFrame)\n\t{\n\t\tPvzAndroidStartupFileLog("GameSelector::Draw detailed trace active");\n\t\taLoggedDetailedFrame = true;\n\t}\n\tstatic unsigned int aAndroidDrawFrame = 0;
\tconst bool aTraceAndroidDraw = aAndroidDrawFrame < 3;
\tif (aTraceAndroidDraw)
\t\tPvzAndroidStartupFileLog((std::string("GameSelector::Draw enter frame ") + std::to_string(aAndroidDrawFrame + 1)).c_str());
\t++aAndroidDrawFrame;""",
    "GameSelector Draw entry",
)
s = insert_once(
    s,
    """\taSelectorReanim->DrawRenderGroup(g, 1);  // "SelectorScreen_BG" """.rstrip(),
    """\taSelectorReanim->DrawRenderGroup(g, 1);  // "SelectorScreen_BG"
\tif (aTraceAndroidDraw) PvzAndroidStartupFileLog("GameSelector::Draw after DrawRenderGroup group 1");""",
    "GameSelector first render group",
)
s = insert_once(
    s,
    """\tfor (int i = 0; i < 6; i++)
\t\tmApp->ReanimationGet(mCloudReanimID[i])->Draw(g);
\taSelectorReanim->DrawRenderGroup(g, RENDER_GROUP_NORMAL);""",
    """\tfor (int i = 0; i < 6; i++)
\t\tmApp->ReanimationGet(mCloudReanimID[i])->Draw(g);
\tif (aTraceAndroidDraw) PvzAndroidStartupFileLog("GameSelector::Draw after cloud loop");
\taSelectorReanim->DrawRenderGroup(g, RENDER_GROUP_NORMAL);
\tif (aTraceAndroidDraw) PvzAndroidStartupFileLog("GameSelector::Draw after normal render group");""",
    "GameSelector cloud loop and normal group",
)
s = add_before_function_close(
    s, "void GameSelector::Draw(Graphics* g)", "GameSelector::Draw exit frame",
    '\n\tif (aTraceAndroidDraw) PvzAndroidStartupFileLog("GameSelector::Draw exit frame");\n',
    "GameSelector Draw exit",
)

# DrawOverlay can return early when there is no player profile, so log that
# branch explicitly as well as the normal function exit.
s = insert_once(
    s,
    """void GameSelector::DrawOverlay(Graphics* g)
{""",
    """void GameSelector::DrawOverlay(Graphics* g)
{
\tstatic unsigned int aAndroidOverlayFrame = 0;
\tconst bool aTraceAndroidOverlay = aAndroidOverlayFrame < 3;
\tif (aTraceAndroidOverlay) PvzAndroidStartupFileLog("GameSelector::DrawOverlay enter");
\t++aAndroidOverlayFrame;""",
    "DrawOverlay entry",
)
s = insert_once(
    s,
    """\tif (mApp->mPlayerInfo == nullptr)
\t\treturn;""",
    """\tif (mApp->mPlayerInfo == nullptr)
\t{
\t\tif (aTraceAndroidOverlay) PvzAndroidStartupFileLog("GameSelector::DrawOverlay exit: no player info");
\t\treturn;
\t}""",
    "DrawOverlay null-player exit",
)
s = add_before_function_close(
    s, "void GameSelector::DrawOverlay(Graphics* g)", "GameSelector::DrawOverlay exit",
    '\n\tif (aTraceAndroidOverlay) PvzAndroidStartupFileLog("GameSelector::DrawOverlay exit");\n',
    "DrawOverlay exit",
)

s = insert_once(
    s,
    """void GameSelector::Update()
{""",
    """void GameSelector::Update()
{
\tstatic unsigned int aAndroidUpdateFrame = 0;
\tconst bool aTraceAndroidUpdate = aAndroidUpdateFrame < 3 || (aAndroidUpdateFrame % 60 == 0);
\tif (aTraceAndroidUpdate)
\t\tPvzAndroidStartupFileLog((std::string("GameSelector::Update enter frame ") + std::to_string(aAndroidUpdateFrame + 1)).c_str());
\t++aAndroidUpdateFrame;""",
    "GameSelector Update entry",
)
s = add_before_function_close(
    s, "void GameSelector::Update()", "GameSelector::Update exit",
    '\n\tif (aTraceAndroidUpdate) PvzAndroidStartupFileLog("GameSelector::Update exit");\n',
    "GameSelector Update exit",
)
s = insert_once(
    s,
    """void GameSelector::MouseDown(int x, int y, [[maybe_unused]] int theClickCount)
{""",
    """void GameSelector::MouseDown(int x, int y, [[maybe_unused]] int theClickCount)
{
\tPvzAndroidStartupFileLog("GameSelector::MouseDown entered");""",
    "GameSelector MouseDown",
)
s = insert_once(
    s,
    """void GameSelector::ButtonDepress(int theId)
{""",
    """void GameSelector::ButtonDepress(int theId)
{
\tPvzAndroidStartupFileLog((std::string("GameSelector::ButtonDepress id ") + std::to_string(theId)).c_str());""",
    "GameSelector ButtonDepress",
)
# The detailed trace uses a distinct local flag from the older first-frame log.
draw_start = s.find("void GameSelector::Draw(Graphics* g)")
if draw_start < 0:
    raise SystemExit("GameSelector::Draw not found after diagnostics patch")
draw_open = s.find("{", draw_start)
depth = 0
draw_end = -1
for index in range(draw_open, len(s)):
    if s[index] == "{":
        depth += 1
    elif s[index] == "}":
        depth -= 1
        if depth == 0:
            draw_end = index + 1
            break
if draw_end < 0:
    raise SystemExit("GameSelector::Draw closing brace not found")
draw_body = s[draw_start:draw_end]
for declaration in (
    "\tstatic unsigned int aAndroidDrawFrame = 0;\n",
    "\tconst bool aTraceAndroidDraw = aAndroidDrawFrame < 3;\n",
):
    first = draw_body.find(declaration)
    if first >= 0:
        tail = draw_body[first + len(declaration):].replace(declaration, "", 1)
        draw_body = draw_body[:first + len(declaration)] + tail
s = s[:draw_start] + draw_body + s[draw_end:]

# Normalize any duplicate trace declarations left by an earlier partial patch.
draw_start = s.find("void GameSelector::Draw(Graphics* g)")
if draw_start < 0:
    raise SystemExit("GameSelector::Draw not found after diagnostics patch")
draw_open = s.find("{", draw_start)
depth = 0
draw_end = -1
for index in range(draw_open, len(s)):
    if s[index] == "{":
        depth += 1
    elif s[index] == "}":
        depth -= 1
        if depth == 0:
            draw_end = index + 1
            break
if draw_end < 0:
    raise SystemExit("GameSelector::Draw closing brace not found")
draw_body = s[draw_start:draw_end]
for declaration in (
    "\tstatic unsigned int aAndroidDrawFrame = 0;\n",
    "\tconst bool aTraceAndroidDraw = aAndroidDrawFrame < 3;\n",
):
    first = draw_body.find(declaration)
    if first >= 0:
        tail = draw_body[first + len(declaration):].replace(declaration, "", 1)
        draw_body = draw_body[:first + len(declaration)] + tail
s = s[:draw_start] + draw_body + s[draw_end:]

# Deduplicate every first-frame flag in GameSelector::Draw. Older diagnostic
# patch revisions may already have inserted aLoggedFirstFrame, while this
# patch adds aLoggedDetailedFrame. Keep the first declaration and remove later
# declarations and their matching one-time log blocks.
draw_start = s.find("void GameSelector::Draw(Graphics* g)")
if draw_start < 0:
    raise SystemExit("GameSelector::Draw not found before writing diagnostics")
draw_open = s.find("{", draw_start)
depth = 0
draw_end = -1
for index in range(draw_open, len(s)):
    if s[index] == "{":
        depth += 1
    elif s[index] == "}":
        depth -= 1
        if depth == 0:
            draw_end = index + 1
            break
if draw_end < 0:
    raise SystemExit("GameSelector::Draw closing brace not found")
draw_body = s[draw_start:draw_end]
for flag in ("aLoggedFirstFrame", "aLoggedDetailedFrame"):
    declaration = f"\tstatic bool {flag} = false;"
    while draw_body.count(declaration) > 1:
        duplicate_at = draw_body.rfind(declaration)
        line_start = draw_body.rfind("\n", 0, duplicate_at) + 1
        line_end = draw_body.find("\n", duplicate_at)
        if line_end < 0:
            line_end = len(draw_body)
        # Remove the declaration and any immediately following one-time log
        # block that refers to the same flag.
        block_end = line_end
        following = draw_body[block_end + 1:]
        match = re.match(
            rf"\n\tif \(!{flag}\)\n\t\{{.*?\n\t\}}",
            following,
            flags=re.S,
        )
        if match:
            block_end += 1 + match.end()
        draw_body = draw_body[:line_start] + draw_body[block_end:]
s = s[:draw_start] + draw_body + s[draw_end:]

selector.write_text(s, encoding="utf-8")

achievements = Path("src/Lawn/Widget/AchievementsScreen.cpp")
s = achievements.read_text(encoding="utf-8")
s = insert_once(
    s,
    """void AchievementsWidget::Draw(Graphics* g) {""",
    """void AchievementsWidget::Draw(Graphics* g) {
\tstatic unsigned int aAndroidAchievementsDrawCount = 0;
\tconst bool aTraceAndroidAchievements = aAndroidAchievementsDrawCount < 3;
\tif (aTraceAndroidAchievements) PvzAndroidStartupFileLog("AchievementsWidget::Draw enter");
\t++aAndroidAchievementsDrawCount;""",
    "AchievementsWidget Draw entry",
)
s = add_before_function_close(
    s, "void AchievementsWidget::Draw(Graphics* g)", "AchievementsWidget::Draw exit",
    '\n\tif (aTraceAndroidAchievements) PvzAndroidStartupFileLog("AchievementsWidget::Draw exit");\n',
    "AchievementsWidget Draw exit",
)
achievements.write_text(s, encoding="utf-8")

reanim = Path("src/PvzpLib/Reanimator.cpp")
s = reanim.read_text(encoding="utf-8")
s = insert_once(
    s,
    """\t\twhile (aImageFrame >= aImage->mNumCols)
\t\t{
\t\t\taImageFrame -= aImage->mNumCols;
\t\t}""",
    """\t\tif (aImage->mNumCols <= 0)
\t\t{
\t\t\tconst char* aTrackName = (mDefinition != nullptr && theTrackIndex >= 0 && theTrackIndex < mDefinition->mTracks.count)
\t\t\t\t? mDefinition->mTracks.tracks[theTrackIndex].mName : "<unknown>";
\t\t\tPvzAndroidStartupFileLog(
\t\t\t\t(std::string("Reanimation::DrawTrack invalid image columns: track=") + aTrackName +
\t\t\t\t", frame=" + std::to_string(aImageFrame) +
\t\t\t\t", cols=" + std::to_string(aImage->mNumCols) +
\t\t\t\t", width=" + std::to_string(aImage->mWidth) +
\t\t\t\t", height=" + std::to_string(aImage->mHeight)).c_str());
\t\t\treturn false;
\t\t}
\t\twhile (aImageFrame >= aImage->mNumCols)
\t\t{
\t\t\taImageFrame -= aImage->mNumCols;
\t\t}""",
    "Reanimator invalid image columns guard",
)
reanim.write_text(s, encoding="utf-8")
print("Added first-menu-frame, overlay, achievements, update, input, and invalid-image-column diagnostics.")


# Guard transformed texture blits against invalid source rectangles.
# Current upstream already clamps with ClampSrcRectToImage; older revisions
# used explicit srcLeft/srcRight arithmetic.
gl = Path("src/SexyAppFramework/graphics/GLInterface.cpp")
s = gl.read_text(encoding="utf-8")
func_start = s.find("void TextureData::BltTransformed(")
if func_start < 0:
    raise SystemExit("GLInterface BltTransformed function not found")
func_end = s.find("\nvoid ", func_start + 1)
if func_end < 0:
    func_end = len(s)
func = s[func_start:func_end]

if "ClampSrcRectToImage(" not in func:
    func = insert_once(
        func,
        """\tint srcBottom = srcTop  + theSrcRect.mHeight;
\tif (srcLeft >= srcRight || srcTop >= srcBottom) return;""",
        """\tint srcBottom = srcTop  + theSrcRect.mHeight;
\tif (mWidth <= 0 || mHeight <= 0 || mTexPieceWidth <= 0 || mTexPieceHeight <= 0 ||
\t\tmTexVecWidth <= 0 || mTexVecHeight <= 0) return;
\tsrcLeft = std::max(0, srcLeft);
\tsrcTop = std::max(0, srcTop);
\tsrcRight = std::min(mWidth, srcRight);
\tsrcBottom = std::min(mHeight, srcBottom);
\tif (srcLeft >= srcRight || srcTop >= srcBottom) return;""",
        "GLInterface source rectangle clamp",
    )
else:
    print("Skipped GLInterface source clamp; upstream already uses ClampSrcRectToImage.")

# Ensure the texture-piece loop cannot stall on an empty piece.
if "TextureDataPiece& piece = GetTexture(srcX, srcY, w, h, u1, v1, u2, v2, uvb);" in func:
    func = insert_once(
        func,
        """\t\t\tTextureDataPiece& piece = GetTexture(srcX, srcY, w, h, u1, v1, u2, v2, uvb);
\t\t\tPackUvBounds(uvb, packedUvBounds);""",
        """\t\t\tTextureDataPiece& piece = GetTexture(srcX, srcY, w, h, u1, v1, u2, v2, uvb);
\t\t\tif (w <= 0 || h <= 0) return;
\t\t\tPackUvBounds(uvb, packedUvBounds);""",
        "GLInterface texture progress guard",
    )
elif "if (w <= 0 || h <= 0) return;" not in func:
    print("Skipped texture-piece progress guard; upstream loop differs.")

s = s[:func_start] + func + s[func_end:]
# Do not patch GetTexture's return path here: it returns TextureDataPiece&,
# so a GLuint sentinel would be an invalid type and is unsafe.
gl.write_text(s, encoding="utf-8")

# The achievements sheet is supplied by the Mixed Bag pak and may not have
# the original 7x3 layout. Log its actual dimensions once and skip invalid cells.
achievements = Path("src/Lawn/Widget/AchievementsScreen.cpp")
s = achievements.read_text(encoding="utf-8")
s = insert_once(
    s,
    """\t\tRect aSrcRect(70 * (i % 7), 70 * (i / 7), 70, 70);
\t\tRect aDestRect(aImageXPos, aImageYPos, 56, 56);""",
    """\t\tstatic bool aLoggedAchievementSheet = false;
\t\tif (!aLoggedAchievementSheet)
\t\t{
\t\t\taLoggedAchievementSheet = true;
\t\t\tPvzAndroidStartupFileLog(
\t\t\t\t(std::string("AchievementsWidget icon sheet: width=") + std::to_string(IMAGE_ACHEESEMENTS_ICONS->mWidth) +
\t\t\t\t", height=" + std::to_string(IMAGE_ACHEESEMENTS_ICONS->mHeight) +
\t\t\t\t", cols=" + std::to_string(IMAGE_ACHEESEMENTS_ICONS->mNumCols) +
\t\t\t\t", rows=" + std::to_string(IMAGE_ACHEESEMENTS_ICONS->mNumRows)).c_str());
\t\t}
\t\tRect aSrcRect(70 * (i % 7), 70 * (i / 7), 70, 70);
\t\tRect aDestRect(aImageXPos, aImageYPos, 56, 56);""",
    "Achievements icon sheet dimensions",
)
s = insert_once(
    s,
    """\t\tg->DrawImage(IMAGE_ACHEESEMENTS_ICONS, aDestRect, aSrcRect);
\t\tg->SetColorizeImages(false);""",
    """\t\tif (aSrcRect.mX >= 0 && aSrcRect.mY >= 0 &&
\t\t\taSrcRect.mX + aSrcRect.mWidth <= IMAGE_ACHEESEMENTS_ICONS->mWidth &&
\t\t\taSrcRect.mY + aSrcRect.mHeight <= IMAGE_ACHEESEMENTS_ICONS->mHeight)
\t\t\tg->DrawImage(IMAGE_ACHEESEMENTS_ICONS, aDestRect, aSrcRect);
\t\tg->SetColorizeImages(false);""",
    "Achievements icon source bounds",
)
achievements.write_text(s, encoding="utf-8")


# M3.2 wide gameplay viewport. Keep the framework's 800x600 logical UI
# coordinate system, but widen the GL world and Board to the drawable aspect.
# WidgetManager's existing centered destination rectangle then keeps legacy
# menus in the 4:3 safe area while Board receives the extra horizontal space.
def m3_replace_once(source, old, new, label):
    if new in source:
        return source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"M3.2 {label}: expected one source match, found {count}")
    return source.replace(old, new, 1)

renderer_h = Path("src/SexyAppFramework/graphics/GLRenderer.h")
s = renderer_h.read_text(encoding="utf-8")
s = m3_replace_once(
    s,
    "\tbool Init(int theWidth, int theHeight);",
    "\tbool Init(int theWidth, int theHeight);\n\tvoid SetProjection(int theWidth, int theHeight);",
    "GLRenderer projection declaration",
)
renderer_h.write_text(s, encoding="utf-8")

renderer_cpp = Path("src/SexyAppFramework/graphics/GLRenderer.cpp")
s = renderer_cpp.read_text(encoding="utf-8")
s = m3_replace_once(
    s,
    """\tglUseProgram(mProgram.Get());
\tfloat ortho[16];
\tMakeOrthoMatrix(0, static_cast<float>(theWidth), static_cast<float>(theHeight), 0, -10, 10, ortho);
\tglUniformMatrix4fv(mUfViewProjMtx, 1, GL_FALSE, ortho);""",
    """\tSetProjection(theWidth, theHeight);""",
    "GLRenderer initial projection",
)
if "void GLRenderer::SetProjection(int theWidth, int theHeight)" not in s:
    marker = "bool GLRenderer::Init(int theWidth, int theHeight)"
    if s.count(marker) != 1:
        raise SystemExit("M3.2 GLRenderer Init implementation not found uniquely")
    method = """void GLRenderer::SetProjection(int theWidth, int theHeight)
{
\tif (theWidth <= 0 || theHeight <= 0 || !mProgram)
\t\treturn;

\tSubmit();
\tglUseProgram(mProgram.Get());
\tfloat ortho[16];
\tMakeOrthoMatrix(0.0f, static_cast<float>(theWidth),
\t\tstatic_cast<float>(theHeight), 0.0f, -10.0f, 10.0f, ortho);
\tglUniformMatrix4fv(mUfViewProjMtx, 1, GL_FALSE, ortho);
}

"""
    s = s.replace(marker, method + marker, 1)
renderer_cpp.write_text(s, encoding="utf-8")

gl = Path("src/SexyAppFramework/graphics/GLInterface.cpp")
s = gl.read_text(encoding="utf-8")
s = m3_replace_once(
    s,
    """\t// Letterbox to 4:3
\tif (width * 3 > height * 4)
\t{
\t\tvw = height * 4 / 3;
\t\tvx = (width - vw) / 2;
\t}
\telse if (width * 3 < height * 4)
\t{
\t\tvh = width * 3 / 4;
\t\tvy = (height - vh) / 2;
\t}""",
    """\t// Wide displays reveal more horizontal game world. Keep the original
\t// 4:3 presentation only when the drawable is narrower than 4:3.
\tif (width * 3 < height * 4)
\t{
\t\tvh = width * 3 / 4;
\t\tvy = (height - vh) / 2;
\t}""",
    "GL viewport policy",
)
s = m3_replace_once(
    s,
    """bool GLInterface::Init()
{
\tPlatformGLInit();
\tglPixelStorei(GL_UNPACK_ALIGNMENT, 1);

\tif (!mRenderer->Init(mWidth, mHeight))""",
    """bool GLInterface::Init()
{
\tPlatformGLInit();
\tglPixelStorei(GL_UNPACK_ALIGNMENT, 1);

\t// The application keeps its legacy 800x600 UI coordinates. Expand only
\t// the horizontal world coordinate range to match a landscape drawable.
#ifndef __SWITCH__
\tint drawableWidth = 0, drawableHeight = 0;
\tif (SDL_GetWindowSizeInPixels(mApp->mWindow.get(), &drawableWidth, &drawableHeight) &&
\t\tdrawableWidth > 0 && drawableHeight > 0 && drawableWidth * 3 >= drawableHeight * 4)
\t{
\t\tconst int64_t scaledWidth =
\t\t\t(static_cast<int64_t>(mHeight) * drawableWidth + drawableHeight / 2) / drawableHeight;
\t\tmWidth = std::max(mApp->mWidth, static_cast<int>(scaledWidth));
\t}
#endif

\tif (!mRenderer->Init(mWidth, mHeight))""",
    "GLInterface dynamic world width",
)
s = m3_replace_once(
    s,
    """\tSetVideoOnlyDraw(false);
\treturn true;""",
    """\tSetVideoOnlyDraw(false);
\tUpdateViewport();
\treturn true;""",
    "initial viewport setup",
)
gl.write_text(s, encoding="utf-8")

lawn = Path("src/LawnApp.cpp")
s = lawn.read_text(encoding="utf-8")
# LawnApp.h only forward-declares Sexy::GLInterface. Accessing mWidth here
# requires the complete class definition in this translation unit.
gl_interface_include = '#include "SexyAppFramework/graphics/GLInterface.h"'
if gl_interface_include not in s:
    include_anchor = '#include "LawnApp.h"'
    if include_anchor not in s:
        raise SystemExit("LawnApp.cpp include anchor not found")
    s = s.replace(include_anchor, include_anchor + "\n" + gl_interface_include, 1)
s = m3_replace_once(
    s,
    """\tmBoard = new Board(this);
\tmBoard->Resize(0, 0, mWidth, mHeight);""",
    """\tmBoard = new Board(this);
\t// Board alone uses the expanded world width. Menus and dialogs retain
\t// mWidth (800) and are centered by WidgetManager's presentation offset.
\tconst int aBoardWidth = mGLInterface ? mGLInterface->mWidth : mWidth;
\tmBoard->Resize(0, 0, aBoardWidth, mHeight);""",
    "Board expanded bounds",
)
lawn.write_text(s, encoding="utf-8")

print("M3.2: wide GL world, matching projection/viewport, centered legacy UI, and expanded Board bounds installed.")


board = Path("src/Lawn/Board.cpp")
s = board.read_text(encoding="utf-8")
draw_start = s.find("void Board::DrawBackdrop(Graphics* g)")
draw_end = s.find("\nvoid Board::", draw_start + 1)
if draw_start < 0 or draw_end < 0:
    raise SystemExit("M3.2 DrawBackdrop function boundaries not found")
draw = s[draw_start:draw_end]
if "const int aBackdropOffset" not in draw:
    draw = m3_replace_once(
        draw,
        """void Board::DrawBackdrop(Graphics* g)
{""",
        """void Board::DrawBackdrop(Graphics* g)
{
\t// The stock background begins at -BOARD_OFFSET. On wider screens,
\t// move it farther left so the newly exposed world has no empty strip.
\tconst int aBackdropOffset = std::max(BOARD_OFFSET, (mWidth - BOARD_WIDTH) / 2);""",
        "dynamic background offset",
    )
# Replace every stock BOARD_OFFSET occurrence in this function. There are
# several repeated draw calls for unsodded backgrounds and tutorial overlays;
# requiring a single match incorrectly aborts on the valid upstream source.
offset_declaration = "const int aBackdropOffset = std::max(BOARD_OFFSET,"
if offset_declaration not in draw:
    raise SystemExit("M3.2 backdrop offset declaration is missing")
draw = draw.replace(offset_declaration, "const int aBackdropOffset = std::max(__M3_ORIGINAL_CONST__,", 1)
draw = draw.replace("BOARD_OFFSET", "aBackdropOffset")
draw = draw.replace("__M3_ORIGINAL_CONST__", "BOARD_OFFSET", 1)
s = s[:draw_start] + draw + s[draw_end:]
board.write_text(s, encoding="utf-8")
print("M3.2: DrawBackdrop extends its left edge to cover the full expanded Board viewport.")
