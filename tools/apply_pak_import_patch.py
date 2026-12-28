#!/usr/bin/env python3
"""Apply the narrow PAK-embedded-properties Android import adjustment."""
from pathlib import Path

target = Path("android/app/src/main/java/io/github/wszqkzqk/pvzportable/ResourceImportActivity.java")
source = target.read_text(encoding="utf-8")

replacements = [
    (
        "                    zis.closeEntry();\n                }\n                runOnUiThread(() -> {",
        "                    zis.closeEntry();\n                }\n                ensurePropertiesDirectory();\n                runOnUiThread(() -> {",
    ),
    (
        "                copyDocumentTree(sourceDir, gameDir);\n\n                runOnUiThread(() -> {",
        "                copyDocumentTree(sourceDir, gameDir);\n                ensurePropertiesDirectory();\n\n                runOnUiThread(() -> {",
    ),
    (
        "    private void copyDocumentTree(DocumentFile src, File destDir) throws IOException {",
        """    /**
     * A resource PAK may embed properties/resources.xml internally. The
     * engine reads those files through its PAK-backed file interface, but
     * the Android import screen also expects a properties/ marker directory.
     */
    private void ensurePropertiesDirectory() throws IOException {
        if (gameDir == null) throw new IOException("Game data directory is unavailable");
        File pak = new File(gameDir, "main.pak");
        if (!pak.isFile()) throw new IOException("main.pak was not found after import");
        File properties = new File(gameDir, "properties");
        if (!properties.isDirectory() && !properties.mkdirs()) {
            throw new IOException("Could not create properties directory");
        }
    }

    private void copyDocumentTree(DocumentFile src, File destDir) throws IOException {""",
    ),
]

for old, new in replacements:
    count = source.count(old)
    if count < 1:
        raise SystemExit(f"Expected at least one occurrence, found {count}: {old[:90]!r}")
    source = source.replace(old, new, 1)


# Make the Android package self-contained. A small ordinary Android Activity
# installs the bundled PAK before the SDLActivity is ever created; this avoids
# initializing the native engine against an empty resource directory.
installer = Path("android/app/src/main/java/io/github/wszqkzqk/pvzportable/BundledResourceActivity.java")
installer.write_text("""package io.github.wszqkzqk.pvzportable;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.util.Log;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;

public class BundledResourceActivity extends Activity {
    private static final String TAG = "PvZBundleSetup";

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        TextView status = new TextView(this);
        status.setText("PLANTS VS. ZOMBIES: MIXED BAG\\nANDROID TEST BUILD 73\\nПроверка игровых ресурсов…");
        status.setTextSize(22);
        status.setGravity(android.view.Gravity.CENTER);
        status.setTextColor(0xFFFFFFFF);
        status.setBackgroundColor(0xFF17241B);
        status.setPadding(48, 48, 48, 48);
        setContentView(status);

        new Thread(() -> {
            boolean ok = installResources();
            runOnUiThread(() -> {
                if (ok) {
                    startActivity(new Intent(this, PvZPortableActivity.class));
                } else {
                    Toast.makeText(this, "Не удалось подготовить игровые файлы.", Toast.LENGTH_LONG).show();
                }
                finish();
            });
        }, "PvZ-bundled-resource-install").start();
    }

    private boolean installResources() {
        File dir = getExternalFilesDir(null);
        if (dir == null) return false;
        try {
            if (!dir.exists() && !dir.mkdirs()) return false;
            File pak = new File(dir, "main.pak");
            if (!pak.isFile() || pak.length() < 100_000_000L) {
                File temp = new File(dir, "main.pak.installing");
                try (InputStream in = getAssets().open("main.pak");
                     OutputStream out = new FileOutputStream(temp)) {
                    byte[] buffer = new byte[1024 * 1024];
                    int count;
                    while ((count = in.read(buffer)) != -1) out.write(buffer, 0, count);
                    out.flush();
                }
                if (!temp.isFile() || temp.length() < 100_000_000L) {
                    temp.delete();
                    return false;
                }
                if (pak.exists() && !pak.delete()) {
                    temp.delete();
                    return false;
                }
                if (!temp.renameTo(pak)) {
                    temp.delete();
                    return false;
                }
            }
            File properties = new File(dir, "properties");
            if (!properties.isDirectory() && !properties.mkdirs()) return false;
            Log.i(TAG, "Bundled Mixed Bag PAK ready: " + pak.length() + " bytes");
            return true;
        } catch (Exception e) {
            Log.e(TAG, "Could not install bundled Mixed Bag resources", e);
            return false;
        }
    }
}
""", encoding="utf-8")

# Give this test APK an unmistakable launcher identity as well as a visible splash marker.
strings_file = Path("android/app/src/main/res/values/strings.xml")
strings_source = strings_file.read_text(encoding="utf-8")
if '<string name="app_name">PvZ Portable</string>' not in strings_source:
    raise SystemExit("Could not locate upstream app_name string")
strings_file.write_text(strings_source.replace(
    '<string name="app_name">PvZ Portable</string>',
    '<string name="app_name">PvZ Mixed Bag BUILD 73</string>', 1
), encoding="utf-8")

manifest = Path("android/app/src/main/AndroidManifest.xml")
manifest_source = manifest.read_text(encoding="utf-8")
manifest_source = manifest_source.replace(
    'android:name=".PvZPortableActivity"',
    'android:name=".PvZPortableActivity"',
    1
)
game_activity_start = manifest_source.index('android:name=".PvZPortableActivity"')
game_activity_end = manifest_source.index('</activity>', game_activity_start)
game_activity = manifest_source[game_activity_start:game_activity_end]
if game_activity.count('android:exported="true"') != 1:
    raise SystemExit("Could not locate game activity exported flag")
manifest_source = manifest_source[:game_activity_start] + game_activity.replace(
    'android:exported="true"', 'android:exported="false"', 1
) + manifest_source[game_activity_end:]
launcher_filter = """            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>"""
if manifest_source.count(launcher_filter) != 1:
    raise SystemExit("Could not locate unique game launcher intent filter")
manifest_source = manifest_source.replace(launcher_filter, "", 1)
new_activity = """
        <activity
            android:name=".BundledResourceActivity"
            android:theme="@android:style/Theme.Material.Light.NoActionBar"
            android:screenOrientation="userLandscape"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
"""
manifest_source = manifest_source.replace(
    '        <activity\n            android:name=".ResourceImportActivity"',
    new_activity + '\n        <activity\n            android:name=".ResourceImportActivity"',
    1
)
manifest.write_text(manifest_source, encoding="utf-8")

gradle = Path("android/app/build.gradle")
gradle_source = gradle.read_text(encoding="utf-8")
old_assets = """        main {
            java.srcDirs = [
                'src/main/java',
                sdlJavaDir
            ]
        }"""
new_assets = """        main {
            java.srcDirs = [
                'src/main/java',
                sdlJavaDir
            ]
            // Embed the supplied Mixed Bag PAK into the APK assets.
            assets.srcDirs += [file('../../../../app/src/main/assets')]
        }"""
if gradle_source.count(old_assets) != 1:
    raise SystemExit("Could not locate unique Android sourceSets block")
gradle.write_text(gradle_source.replace(old_assets, new_assets, 1), encoding="utf-8")
print("Applied standalone APK packaging and pre-SDL first-launch resource extraction.")

# Maven Central can rate-limit GitHub-hosted runners. Prefer Google's public
# mirror for Maven Central artifacts in both plugin and dependency resolution.
settings = Path("android/settings.gradle")
settings_source = settings.read_text(encoding="utf-8")
repo_block = "repositories {\n        google()"
if settings_source.count(repo_block) != 2:
    raise SystemExit("Could not locate both Gradle repository blocks")
settings_source = settings_source.replace(
    repo_block,
    "repositories {\n        maven { url 'https://maven-central.storage-download.googleapis.com/maven2' }\n        google()"
)
settings.write_text(settings_source, encoding="utf-8")
print("Configured Maven Central mirror to reduce CI HTTP 429 failures.")

target.write_text(source, encoding="utf-8")

# Instrument the native startup boundary. The upstream code previously ignored
# AddPakFile()'s return value, so a failed PAK mount could cascade into a crash
# later while parsing properties/resources.xml.
native = Path("src/SexyAppFramework/SexyAppBase.cpp")
native_source = native.read_text(encoding="utf-8")
old = '\tgPakInterface->AddPakFile(GetResourcePath("main.pak"));'
new = """\tconst std::string aMainPakPath = GetResourcePath("main.pak");
\tstd::error_code aPakStatError;
\tconst auto aMainPakSize = std::filesystem::file_size(PathFromU8(aMainPakPath), aPakStatError);
\tSDL_Log("PvZ startup: resource folder='%s', main.pak='%s', size=%llu, stat_error=%d",
\t\tGetResourceFolder().c_str(), aMainPakPath.c_str(),
\t\tstatic_cast<unsigned long long>(aMainPakSize), aPakStatError.value());
\tconst bool aPakMounted = gPakInterface->AddPakFile(aMainPakPath);
\tSDL_Log("PvZ startup: AddPakFile result=%s", aPakMounted ? "true" : "false");
\tif (!aPakMounted)
\t{
\t\tSDL_LogError(SDL_LOG_CATEGORY_APPLICATION, "PvZ startup aborted: main.pak could not be mounted");
\t\tPopup("Unable to load main.pak. Check the imported game resources.");
\t\tDoExit(1);
\t\treturn;
\t}"""
if native_source.count(old) != 1:
    raise SystemExit("Could not locate unique AddPakFile startup call")
native.write_text(native_source.replace(old, new, 1), encoding="utf-8")
print("Applied native PAK startup diagnostics and mount-failure guard.")

print("Applied PAK-embedded properties import adjustment.")

# Resolve verified Mixed Bag image-ID renames at the engine ResourceManager
# boundary. The manifest audit already proves these target IDs exist in the
# bundled PAK; without runtime aliases, upstream extraction asks for obsolete
# IDs and aborts LoadingImages before the title screen can finish loading.
resource_manager = Path("src/SexyAppFramework/misc/ResourceManager.cpp")
rm_source = resource_manager.read_text(encoding="utf-8")
method_marker = "SharedImageRef ResourceManager::GetImageThrow(const std::string &theId)\\n{"
method_start = rm_source.find(method_marker)
if method_start < 0 or rm_source.find(method_marker, method_start + 1) >= 0:
    raise SystemExit("Could not locate unique GetImageThrow implementation")
method_end = rm_source.find("\\nintptr_t", method_start)
if method_end < 0:
    raise SystemExit("Could not locate GetImageThrow method boundary")
method = rm_source[method_start:method_end]
lookup = "\\tResMap::iterator anItr = mImageMap.find(theId);"
alias_lookup = """\\t// Mixed Bag renamed these resources while the pinned engine still
\\t// requests the original PvZ IDs. Keep the aliases at the lookup boundary
\\t// so every caller (not only startup extraction) resolves them consistently.
\\tstd::string aLookupId = theId;
\\tif (theId == "IMAGE_ACHEESEMENTS_BACK_HIGHLIGHT") aLookupId = "IMAGE_ACHIEVEMENT_BACK_GLOW";
\\telse if (theId == "IMAGE_ACHEESEMENTS_BEJEWELED") aLookupId = "IMAGE_ACHIEVEMENT_BEJEWELED";
\\telse if (theId == "IMAGE_ACHEESEMENTS_BOOKWORM") aLookupId = "IMAGE_ACHIEVEMENT_BOOKWORM";
\\telse if (theId == "IMAGE_ACHEESEMENTS_CHINA") aLookupId = "IMAGE_ACHIEVEMENT_TILE_CHINA";
\\telse if (theId == "IMAGE_ACHEESEEMENTS_CHUZZLE") aLookupId = "IMAGE_ACHIEVEMENT_CHUZZLE";
\\telse if (theId == "IMAGE_ACHEESEMENTS_HOLE_TILE") aLookupId = "IMAGE_ACHIEVEMENT_TILE";
\\telse if (theId == "IMAGE_ACHEESEMENTS_ICONS") aLookupId = "IMAGE_ACHIEVEMENTS_PORTRAITS";
\\telse if (theId == "IMAGE_ACHEESEMENTS_MORE_BUTTON") aLookupId = "IMAGE_ACHIEVEMENT_MORE";
\\telse if (theId == "IMAGE_ACHEESEMENTS_MORE_BUTTON_HIGHLIGHT") aLookupId = "IMAGE_ACHIEVEMENT_MORE_HIGHLIGHT";
\\telse if (theId == "IMAGE_ACHEESEMENTS_MORE_ROCK") aLookupId = "IMAGE_ACHIEVEMENT_ROCK";
\\telse if (theId == "IMAGE_ACHEESEMENTS_PEGGLE") aLookupId = "IMAGE_ACHIEVEMENT_PEGGLE";
\\telse if (theId == "IMAGE_ACHEESEMENTS_PIPE") aLookupId = "IMAGE_ACHIEVEMENT_PIPE";
\\telse if (theId == "IMAGE_ACHEESEMENTS_TOP_BUTTON") aLookupId = "IMAGE_ACHIEVEMENT_TOP";
\\telse if (theId == "IMAGE_ACHEESEMENTS_TOP_BUTTON_HIGHLIGHT") aLookupId = "IMAGE_ACHIEVEMENT_TOP_HIGHLIGHT";
\\telse if (theId == "IMAGE_ACHEESEMENTS_ZUMA") aLookupId = "IMAGE_ACHIEVEMENT_ZUMA";
\\telse if (theId == "IMAGE_QUICKPLAY_BACK_BUTTON") aLookupId = "IMAGE_QUICKPLAY_LEFT_BUTTON";
\\telse if (theId == "IMAGE_QUICKPLAY_BACK_BUTTON_HIGHLIGHT") aLookupId = "IMAGE_QUICKPLAY_BACK_HIGHLIGHT";
\\telse if (theId == "IMAGE_QUICKPLAY_MINIGAMES_BUTTON") aLookupId = "IMAGE_QUICKPLAY_BUTTON";
\\telse if (theId == "IMAGE_QUICKPLAY_MINIGAMES_BUTTON_HIGHLIGHT") aLookupId = "IMAGE_QUICKPLAY_BUTTON_HIGHLIGHT";
\\telse if (theId == "IMAGE_QUICKPLAY_MINIGAMES_CLOUD") aLookupId = "IMAGE_CLOUD_FOREGROUND";
\\telse if (theId == "IMAGE_QUICKPLAY_PUZZLES_BUTTON") aLookupId = "IMAGE_QUICKPLAY_BUTTON";
\\telse if (theId == "IMAGE_QUICKPLAY_PUZZLES_BUTTON_HIGHLIGHT") aLookupId = "IMAGE_QUICKPLAY_BUTTON_HIGHLIGHT";
\\telse if (theId == "IMAGE_QUICKPLAY_PUZZLES_CLOUD") aLookupId = "IMAGE_CLOUD_FOREGROUND";
\\telse if (theId == "IMAGE_QUICKPLAY_SURVIVAL_BUTTON") aLookupId = "IMAGE_QUICKPLAY_BUTTON";
\\telse if (theId == "IMAGE_QUICKPLAY_SURVIVAL_BUTTON_HIGHLIGHT") aLookupId = "IMAGE_QUICKPLAY_BUTTON_HIGHLIGHT";
\\telse if (theId == "IMAGE_QUICKPLAY_SURVIVAL_CLOUD") aLookupId = "IMAGE_CLOUD_FOREGROUND";
\\telse if (theId == "IMAGE_SELECTORSCREEN_ACHIEVEMENTS_BG") aLookupId = "IMAGE_ACHIEVEMENT_SELECTOR_TILE";
\\telse if (theId == "IMAGE_SELECTORSCREEN_ACHIEVEMENTS_PEDESTAL") aLookupId = "IMAGE_ACHIEVEMENT_BUTTON";
\\telse if (theId == "IMAGE_SELECTORSCREEN_ACHIEVEMENTS_PEDESTAL_PRESS") aLookupId = "IMAGE_ACHIEVEMENT_HIGHLIGHT";
\\telse if (theId == "IMAGE_SELECTORSCREEN_MOREWAYSTOPLAY_BG") aLookupId = "IMAGE_QUICKPLAY_BACKGROUND";
\\tResMap::iterator anItr = mImageMap.find(aLookupId);"""
if method.count(lookup) != 1:
    raise SystemExit("Expected one GetImageThrow lookup to replace")
method = method.replace(lookup, alias_lookup, 1)
rm_source = rm_source[:method_start] + method + rm_source[method_end:]
resource_manager.write_text(rm_source, encoding="utf-8")
print("Applied 30 verified Mixed Bag image-ID compatibility aliases to GetImageThrow.")



# Add stage-by-stage native startup diagnostics to the pinned engine. These
# checkpoints are intentionally lightweight and use SDL_Log so Android logcat
# receives them even in non-debug/release builds.
lawn = Path("src/LawnApp.cpp")
lawn_source = lawn.read_text(encoding="utf-8")
# Persist startup checkpoints to app-specific external storage so a crash can
# be diagnosed without a PC or ADB. The file is:
# Android/data/io.github.wszqkzqk.pvzportable/files/pvz-startup.log
if "#include <fstream>" not in lawn_source:
    lawn_source = lawn_source.replace("#include <iterator>", "#include <iterator>\n#include <fstream>\n#include <string>", 1)
helper_marker = "bool gIsPartnerBuild = false;"
helper = """void PvzAndroidStartupFileLog(const char* message)
{
#if defined(__ANDROID__) && !defined(__TERMUX__)
    const char* resourcePath = SDL_GetAndroidExternalStoragePath();
    if (resourcePath != nullptr)
    {
        std::ofstream log(std::string(resourcePath) + "/pvz-startup.log", std::ios::app);
        if (log)
        {
            log << message << '\\n';
            log.flush();
        }
    }
#else
    (void)message;
#endif
}

"""
if "static void PvzAndroidStartupFileLog" not in lawn_source:
    if lawn_source.count(helper_marker) != 1:
        raise SystemExit("Could not locate LawnApp helper insertion point")
    lawn_source = lawn_source.replace(helper_marker, helper + helper_marker, 1)
stage_replacements = [
    (
        "\tSexyApp::Init();",
        "\tSDL_Log(\"PvZ stage: LawnApp::Init enter; SDL init next\");\n\tSexyApp::Init();\n\tSDL_Log(\"PvZ stage: SexyApp::Init returned; shutdown=%d\", mShutdown ? 1 : 0);",
    ),
    (
        "\tif (!mResourceManager->ParseResourcesFile(\"properties/resources.xml\"))",
        "\tSDL_Log(\"PvZ stage: parsing properties/resources.xml\");\n\tif (!mResourceManager->ParseResourcesFile(\"properties/resources.xml\"))",
    ),
    (
        "\tmProfileMgr->Load();",
        "\tSDL_Log(\"PvZ stage: Init definitions loaded; loading profiles\");\n\tmProfileMgr->Load();\n\tSDL_Log(\"PvZ stage: profiles loaded\");",
    ),
    (
        "\tmTitleScreen = std::make_unique<TitleScreen>(this);",
        "\tSDL_Log(\"PvZ stage: creating TitleScreen\");\n\tmTitleScreen = std::make_unique<TitleScreen>(this);\n\tSDL_Log(\"PvZ stage: TitleScreen created\");",
    ),
    (
        "\tmEffectSystem->EffectSystemInitialize();",
        "\tSDL_Log(\"PvZ stage: initializing effect system\");\n\tmEffectSystem->EffectSystemInitialize();\n\tSDL_Log(\"PvZ stage: effect system initialized\");",
    ),
    (
        "\tReanimatorLoadDefinitions(gLawnReanimationArray, ReanimationType::NUM_REANIMS);",
        "\tSDL_Log(\"PvZ stage: loading reanimation definitions\");\n\tReanimatorLoadDefinitions(gLawnReanimationArray, ReanimationType::NUM_REANIMS);\n\tSDL_Log(\"PvZ stage: reanimation definitions loaded\");",
    ),
    (
        "\tLoadGroup(\"LoadingImages\", 9);",
        "\tSDL_Log(\"PvZ stage: loading image group\");\n\tLoadGroup(\"LoadingImages\", 9);\n\tSDL_Log(\"PvZ stage: image group finished; loading fonts\");",
    ),
    (
        "\tLoadGroup(\"LoadingFonts\", 54);",
        "\tLoadGroup(\"LoadingFonts\", 54);\n\tSDL_Log(\"PvZ stage: font group finished\");",
    ),
    (
        "\tmMusic->MusicInit();",
        "\tSDL_Log(\"PvZ stage: initializing music\");\n\tmMusic->MusicInit();\n\tSDL_Log(\"PvZ stage: music initialized\");",
    ),
    (
        "\tPvzpFoleyInitialize(gLawnFoleyParamArray, std::size(gLawnFoleyParamArray));",
        "\tSDL_Log(\"PvZ stage: initializing Foley definitions\");\n\tPvzpFoleyInitialize(gLawnFoleyParamArray, std::size(gLawnFoleyParamArray));\n\tSDL_Log(\"PvZ stage: Foley definitions initialized\");",
    ),
    (
        "\tPvzpParticleLoadDefinitions(gLawnParticleArray, std::size(gLawnParticleArray));",
        "\tSDL_Log(\"PvZ stage: loading particle definitions\");\n\tPvzpParticleLoadDefinitions(gLawnParticleArray, std::size(gLawnParticleArray));\n\tSDL_Log(\"PvZ stage: particle definitions loaded\");",
    ),
    (
        "\tLoadGroup(\"LoadingSounds\", 54);",
        "\tSDL_Log(\"PvZ stage: loading sound group\");\n\tLoadGroup(\"LoadingSounds\", 54);\n\tSDL_Log(\"PvZ stage: sound group finished\");",
    ),
]
for old, new in stage_replacements:
    count = lawn_source.count(old)
    if count != 1:
        raise SystemExit(f"Expected one LawnApp.cpp checkpoint target, found {count}: {old!r}")
    lawn_source = lawn_source.replace(old, new, 1)

# Mirror every stage checkpoint into a persistent text file.
import re
lawn_source = re.sub(
    r'(\tSDL_Log\("(PvZ stage: [^"]+)"[^;]*\);)',
    lambda match: match.group(1) + '\n\tPvzAndroidStartupFileLog("' + match.group(2) + '");',
    lawn_source,
)

# Record the actual resource-manager error inside the loading thread. The
# generic stage markers above are emitted even when LoadGroup has failed.
old_load_error = """\tif (mResourceManager->HadError() || !ExtractResourcesByName(mResourceManager.get(), theGroupName))
\t{
\t\tShowResourceError();
\t\tmLoadingFailed = true;
\t}"""
new_load_error = """\tif (mResourceManager->HadError() || !ExtractResourcesByName(mResourceManager.get(), theGroupName))
\t{
\t\tconst std::string aMsg = std::string("PvZ LoadGroup FAILED: group=") + theGroupName +
\t\t\t", hadError=" + (mResourceManager->HadError() ? "1" : "0") +
\t\t\t", error=" + mResourceManager->GetErrorText();
\t\tSDL_LogError(SDL_LOG_CATEGORY_APPLICATION, "%s", aMsg.c_str());
\t\tPvzAndroidStartupFileLog(aMsg.c_str());
\t\tShowResourceError();
\t\tmLoadingFailed = true;
\t}"""
if lawn_source.count(old_load_error) != 1:
    raise SystemExit("Could not locate unique LoadGroup error block")
lawn_source = lawn_source.replace(old_load_error, new_load_error, 1)

old_flags = "\tif (mLoadingFailed || mShutdown || mCloseRequest)\n\t\treturn;\n\tmDefaultFont = FONT_PICO129;"
new_flags = """\tif (mLoadingFailed || mShutdown || mCloseRequest)
\t{
\t\tconst std::string aFlags = std::string("PvZ abort before MusicInit: mLoadingFailed=") +
\t\t\t(mLoadingFailed ? "1" : "0") + ", mShutdown=" + (mShutdown ? "1" : "0") +
\t\t\t", mCloseRequest=" + (mCloseRequest ? "1" : "0");
\t\tSDL_LogError(SDL_LOG_CATEGORY_APPLICATION, "%s", aFlags.c_str());
\t\tPvzAndroidStartupFileLog(aFlags.c_str());
\t\treturn;
\t}
\tmDefaultFont = FONT_PICO129;"""
if lawn_source.count(old_flags) != 1:
    raise SystemExit("Could not locate unique post-font abort block")
lawn_source = lawn_source.replace(old_flags, new_flags, 1)

lawn.write_text(lawn_source, encoding="utf-8")
print("Applied LawnApp startup and loading-thread stage diagnostics.")

# Export the persistent startup logger to widget and framework translation units.
header = Path("src/LawnApp.h")
header_source = header.read_text(encoding="utf-8")
header_marker = "extern bool gIsPartnerBuild;"
declaration = "void PvzAndroidStartupFileLog(const char* message);"
if declaration not in header_source:
    if header_source.count(header_marker) != 1:
        raise SystemExit("Could not locate unique LawnApp.h logger declaration point")
    header_source = header_source.replace(header_marker, declaration + "\n" + header_marker, 1)
header.write_text(header_source, encoding="utf-8")



# Android fix: DefinitionIsCompiled() can find compiled files inside main.pak,
# but the original reader used std::ifstream only. Use OpenPakFile as fallback.
definition = Path("src/PvzpLib/Definition.cpp")
definition_source = definition.read_text(encoding="utf-8")
old_reader = """\tstd::ifstream aFileStream(Sexy::PathFromU8(aFullCompiledPath), std::ios::binary);
\tif (!aFileStream)
\t{
\t\taFileStream.open(Sexy::PathFromU8(theCompiledFilePath), std::ios::binary);
\t}

\tif (!aFileStream) return false;

\taFileStream.seekg(0, std::ios::end);
\tsize_t aCompressedSize = (size_t)aFileStream.tellg();
\taFileStream.seekg(0, std::ios::beg);
\tstd::vector<uint8_t> aCompressedBuffer(aCompressedSize);
\taFileStream.read(reinterpret_cast<char*>(aCompressedBuffer.data()), (std::streamsize)aCompressedSize);
\tbool aReadCompressedFailed = !aFileStream || (size_t)aFileStream.gcount() != aCompressedSize;
\tif (aReadCompressedFailed) {
\t\tPvzpLogLn("Failed to read compiled file: {}", theCompiledFilePath);
\t\treturn false;
\t}
"""
new_reader = """\tstd::vector<uint8_t> aCompressedBuffer;
\tauto aHasValidHeader = [](const std::vector<uint8_t>& aData) -> bool
\t{
\t\tif (aData.size() < sizeof(CompressedDefinitionHeader)) return false;
\t\tconst auto* aHeader = reinterpret_cast<const CompressedDefinitionHeader*>(aData.data());
\t\treturn aHeader->mCookie == 0xDEADFED4L && aHeader->mUncompressedSize > 0;
\t};
\tauto aReadLooseFile = [&](const std::string& aPath) -> bool
\t{
\t\tstd::ifstream aStream(Sexy::PathFromU8(aPath), std::ios::binary);
\t\tif (!aStream) return false;
\t\taStream.seekg(0, std::ios::end);
\t\tconst auto aEnd = aStream.tellg();
\t\tif (aEnd <= 0) return false;
\t\tstd::vector<uint8_t> aTemp(static_cast<size_t>(aEnd));
\t\taStream.seekg(0, std::ios::beg);
\t\taStream.read(reinterpret_cast<char*>(aTemp.data()), static_cast<std::streamsize>(aTemp.size()));
\t\tif (!aStream || static_cast<size_t>(aStream.gcount()) != aTemp.size() || !aHasValidHeader(aTemp))
\t\t{
\t\t\tPvzpLogLn("Ignoring invalid compiled cache/loose file: {}", aPath);
\t\t\treturn false;
\t\t}
\t\taCompressedBuffer.swap(aTemp);
\t\tPvzpLogLn("Read valid compiled loose file: {} bytes from {}", aCompressedBuffer.size(), aPath);
\t\treturn true;
\t};
\t// Prefer the authoritative resource in main.pak. A stale or truncated
\t// cache64 file from an earlier failed launch must never mask this entry.
\tbool aLoaded = false;
\t{
\t\t// Use the engine's own PAK stream API instead of reaching into
\t\t// PakCollection storage. FRead handles normal and LOW_MEMORY builds,
\t\t// including archive XOR decoding and record boundaries.
\t\tPFilePtr aPakFile = OpenPakFile(theCompiledFilePath.c_str(), "rb");
\t\tif (aPakFile && aPakFile->mRecord != nullptr)
\t\t{
\t\t\tconst bool aSeekEndOk = gPakInterface->FSeek(aPakFile.get(), 0, SEEK_END) == 0;
\t\t\tconst int aPakSize = aSeekEndOk ? gPakInterface->FTell(aPakFile.get()) : -1;
\t\t\tconst bool aSeekStartOk = aPakSize > 0 &&
\t\t\t\tgPakInterface->FSeek(aPakFile.get(), 0, SEEK_SET) == 0;
\t\t\tif (aSeekStartOk)
\t\t\t{
\t\t\t\tstd::vector<uint8_t> aTemp(static_cast<size_t>(aPakSize));
\t\t\t\tconst size_t aRead = gPakInterface->FRead(
\t\t\t\t\taTemp.data(), 1, aPakSize, aPakFile.get());
\t\t\t\tif (aRead == aTemp.size() && aHasValidHeader(aTemp))
\t\t\t\t{
\t\t\t\t\taCompressedBuffer.swap(aTemp);
\t\t\t\t\taLoaded = true;
\t\t\t\t\tPvzpLogLn("Read compiled resource through PAK stream: {} bytes from {}",
\t\t\t\t\t\taCompressedBuffer.size(), theCompiledFilePath);
\t\t\t\t}
\t\t\t\telse
\t\t\t\t{
\t\t\t\t\tPvzpLogLn("PAK stream returned invalid compiled resource: path={}, expected={}, actual={}",
\t\t\t\t\t\ttheCompiledFilePath, aTemp.size(), aRead);
\t\t\t\t}
\t\t\t}
\t\t\telse
\t\t\t{
\t\t\t\tPvzpLogLn("Could not seek compiled resource in PAK: path={}, size={}",
\t\t\t\t\ttheCompiledFilePath, aPakSize);
\t\t\t}
\t\t}
\t\telse
\t\t{
\t\t\tPvzpLogLn("Compiled resource has no PAK record: {}", theCompiledFilePath);
\t\t}
\t}
\tif (!aLoaded)
\t\taLoaded = aReadLooseFile(aFullCompiledPath);
\tif (!aLoaded)
\t\taLoaded = aReadLooseFile(theCompiledFilePath);
\tif (!aLoaded)
\t{
\t\tPvzpLogLn("Compiled resource not found or invalid in PAK/cache/loose files: {}", theCompiledFilePath);
\t\treturn false;
\t}
\tconst size_t aCompressedSize = aCompressedBuffer.size();
"""
if definition_source.count(old_reader) != 1:
    raise SystemExit("Could not locate the unique compiled-definition reader block; refusing to patch")
definition_source = definition_source.replace(old_reader, new_reader, 1)

# Reject corrupt/truncated compiled buffers instead of returning partially
# decompressed memory that can later be interpreted as a missing definition.
old_uncompress = """\t[[maybe_unused]] int aResult = uncompress(aUncompressedBuffer, &aUncompressedSizeResult, aSrc, theCompressedBufferSize - sizeof(CompressedDefinitionHeader));  // Compiler can't work out that this is used in the Debug build
\tPVZP_ASSERT(aResult == Z_OK);
\tPVZP_ASSERT(aUncompressedSizeResult == aHeader->mUncompressedSize);
\ttheUncompressedSize = aHeader->mUncompressedSize;
\treturn aUncompressedBuffer;
"""
new_uncompress = """\tconst int aResult = uncompress(aUncompressedBuffer, &aUncompressedSizeResult, aSrc, theCompressedBufferSize - sizeof(CompressedDefinitionHeader));
\tif (aResult != Z_OK || aUncompressedSizeResult != aHeader->mUncompressedSize)
\t{
\t\tPvzpLogLn("Compiled definition decompression failed: path={}, zlib={}, expected={}, actual={}", theCompiledFilePath, aResult, aHeader->mUncompressedSize, aUncompressedSizeResult);
\t\tdelete[] aUncompressedBuffer;
\t\treturn nullptr;
\t}
\ttheUncompressedSize = aHeader->mUncompressedSize;
\treturn aUncompressedBuffer;
"""
if definition_source.count(old_uncompress) != 1:
    raise SystemExit("Could not locate unique compiled-definition decompression block")
definition_source = definition_source.replace(old_uncompress, new_uncompress, 1)
required_definition_markers = (
    "Read compiled resource through PAK stream",
    "Compiled resource not found or invalid in PAK/cache/loose files",
    "Compiled definition decompression failed",
)
missing_definition_markers = [marker for marker in required_definition_markers if marker not in definition_source]
if missing_definition_markers:
    raise SystemExit(f"Compiled-definition patch incomplete; missing markers: {missing_definition_markers}")
definition.write_text(definition_source, encoding="utf-8")
print("Added strict zlib validation for compiled reanimation definitions.")

print("Patched compiled-definition loading to read resources from PAK archives.")


# Mixed Bag's main.pak contains no Zombatar assets. The upstream selector
# eagerly loads DelayLoad_Zombatar while constructing the main menu, so omit
# that resource group and make the unsupported entry point inert.
selector = Path("src/Lawn/Widget/GameSelector.cpp")
selector_source = selector.read_text(encoding="utf-8")
selector_replacements = [
    (
        '\tmResourceGroups.Acquire("DelayLoad_Zombatar");',
        '\t// Mixed Bag PAK has no Zombatar resources; do not load this group.',
    ),
    (
        '\tmZombatarWidget = std::make_unique<ZombatarWidget>(this);',
        '\t// ZombatarWidget requires assets absent from the Mixed Bag PAK; omit it on Android.',
    ),
    (
        '\t\tmZombatarWidget->Move(aNewX + BOARD_WIDTH, aNewY);',
        '\t\tif (mZombatarWidget) mZombatarWidget->Move(aNewX + BOARD_WIDTH, aNewY);',
    ),
    (
        '\ttheWidgetManager->AddWidget(mZombatarWidget.get());',
        '\tif (mZombatarWidget) theWidgetManager->AddWidget(mZombatarWidget.get());',
    ),
    (
        '\ttheWidgetManager->RemoveWidget(mZombatarWidget.get());',
        '\tif (mZombatarWidget) theWidgetManager->RemoveWidget(mZombatarWidget.get());',
    ),
    (
        '\tmWidgetManager->BringToFront(mZombatarWidget.get());',
        '\tif (mZombatarWidget) mWidgetManager->BringToFront(mZombatarWidget.get());',
    ),
    (
        '\tmZombatarButton->mClip = false;\n\tmZombatarButton->mBtnNoDraw = true;\n\tmZombatarButton->mMouseVisible = false;',
        '\tmZombatarButton->mClip = false;\n\tmZombatarButton->mBtnNoDraw = true;\n\tmZombatarButton->mMouseVisible = false;\n\tmZombatarButton->mDisabled = true;\n\tmZombatarButton->mVisible = false;',
    ),
    (
        '\tmZombatarButton->mDisabled = false;\n\tmZombatarButton->mVisible = true;',
        '\tmZombatarButton->mDisabled = true;\n\tmZombatarButton->mVisible = false;',
    ),
    (
        'void GameSelector::ShowZombatarScreen()\n{\n\tif (!mZombatarWidget)',
        'void GameSelector::ShowZombatarScreen()\n{\n\t// Zombatar is not part of the supplied Mixed Bag resource set.\n\treturn;\n\tif (!mZombatarWidget)',
    ),
]
for old, new in selector_replacements:
    count = selector_source.count(old)
    if count != 1:
        raise SystemExit(
            f"Could not safely apply Zombatar compatibility patch; expected one "
            f"occurrence, found {count}: {old[:100]!r}"
        )
    selector_source = selector_source.replace(old, new, 1)
selector.write_text(selector_source, encoding="utf-8")
print("Disabled eager Zombatar loading and hid its unsupported menu entry.")


# Emit the exact compatibility failure when a legacy compiled definition can be
# be decompressed and read from the PAK but its serialized DefMap is not
# compatible with this 64-bit engine. This separates I/O failures from schema
# and pointer-layout failures in the next Android log.
definition_source = definition.read_text(encoding="utf-8")
old_hash_check = """\tif (aCashHash != aDefHash) {
\t\tPvzpLogLn("Compiled file schema wrong: {}", theCompiledFilePath);
\t\treturn false;
\t} // a hash mismatch means the cached data is stale
"""
new_hash_check = """\tif (aCashHash != aDefHash) {
\t\tPvzpLogLn("Compiled schema mismatch: path={}, stored_hash=0x{:08X}, engine_hash=0x{:08X}, payload_size={}, engine_def_size={}",
\t\t\ttheCompiledFilePath, aCashHash, aDefHash, aUncompressedSize, theDefMap->mDefSize);
\t\treturn false;
\t} // a hash mismatch means the cached data is stale
"""
if definition_source.count(old_hash_check) != 1:
    raise SystemExit("Could not locate unique compiled schema hash check")
definition_source = definition_source.replace(old_hash_check, new_hash_check, 1)
old_compile = """\tbool aResult = DefinitionCompileFile(theXMLFilePath, aCompiledFilePath, theDefMap, theDefinition);
\tPvzpLogLn("compile {} ms:'{}'", (int)aTimer.GetDuration(), aCompiledFilePath);
"""
new_compile = """\tbool aResult = DefinitionCompileFile(theXMLFilePath, aCompiledFilePath, theDefMap, theDefinition);
\tPvzpLogLn("compile {} ms:'{}' (source_xml='{}')", (int)aTimer.GetDuration(), aCompiledFilePath, theXMLFilePath);
"""
if definition_source.count(old_compile) != 1:
    raise SystemExit("Could not locate unique XML fallback compile log")
definition_source = definition_source.replace(old_compile, new_compile, 1)
definition.write_text(definition_source, encoding="utf-8")
print("Added exact compiled-schema hash and XML fallback diagnostics.")



# Mixed Bag uses renamed achievement and quick-play resource IDs. Resolve the
# pinned engine's legacy IDs to real assets present in main.pak. The two
# source groups are loaded before LoadingImages so every alias is backed by
# an initialized image, not merely a manifest entry.
lawn = Path("src/LawnApp.cpp")
lawn_source = lawn.read_text(encoding="utf-8")
old_load = '\tLoadGroup("LoadingImages", 9);'
new_load = """\t// Mixed Bag stores these assets in separate groups with renamed IDs.
\t// Load them first; ResourceManager aliases below then resolve to live images.
\tconst int aAchievementTasks = mResourceManager->GetNumResources("DelayLoad_Achievements") * 9;
\tif (!mResourceManager->LoadResources("DelayLoad_Achievements"))
\t{
\t\tShowResourceError();
\t\tmLoadingFailed = true;
\t\treturn;
\t}
\tmCompletedLoadingThreadTasks += aAchievementTasks;
\tconst int aAwardScreenTasks = mResourceManager->GetNumResources("DelayLoad_AwardScreen") * 9;
\tif (!mResourceManager->LoadResources("DelayLoad_AwardScreen"))
\t{
\t\tShowResourceError();
\t\tmLoadingFailed = true;
\t\treturn;
\t}
\tmCompletedLoadingThreadTasks += aAwardScreenTasks;
\tconst int aQuickPlayTasks = mResourceManager->GetNumResources("DelayLoad_QuickPlay") * 9;
\tif (!mResourceManager->LoadResources("DelayLoad_QuickPlay"))
\t{
\t\tShowResourceError();
\t\tmLoadingFailed = true;
\t\treturn;
\t}
\tmCompletedLoadingThreadTasks += aQuickPlayTasks;
\tLoadGroup("LoadingImages", 9);"""
if lawn_source.count(old_load) != 1:
    raise SystemExit("Could not locate unique LoadingImages load point for Mixed Bag alias groups")
lawn_source = lawn_source.replace(old_load, new_load, 1)
old_tasks = '\tmNumLoadingThreadTasks += 636;'
new_tasks = old_tasks + '\n\tmNumLoadingThreadTasks += (mResourceManager->GetNumResources("DelayLoad_Achievements") + mResourceManager->GetNumResources("DelayLoad_AwardScreen") + mResourceManager->GetNumResources("DelayLoad_QuickPlay")) * 9;'
if lawn_source.count(old_tasks) != 1:
    raise SystemExit("Could not locate unique loading-task total")
lawn_source = lawn_source.replace(old_tasks, new_tasks, 1)
lawn.write_text(lawn_source, encoding="utf-8")
print("Preloaded Mixed Bag achievement and quick-play image groups.")

# Runtime aliases are intentionally narrow: each target ID is present in the
# Mixed Bag PAK manifest, and the groups above ensure the targets are loaded
# before the upstream LoadingImages extractor requests the legacy IDs.
resource_manager = Path("src/SexyAppFramework/misc/ResourceManager.cpp")
rm_source = resource_manager.read_text(encoding="utf-8")
if "#include <map>" not in rm_source:
    rm_source = rm_source.replace("#include <memory>", "#include <memory>\n#include <map>", 1)
alias_marker = "SharedImageRef ResourceManager::GetImage(const std::string &theId)"
alias_helper = """static const std::string* PvzMixedBagImageAlias(const std::string& theId)
{
\tstatic const std::map<std::string, std::string> aliases = {
\t\t{"IMAGE_ACHEESEMENTS_BACK_HIGHLIGHT", "IMAGE_ACHIEVEMENT_BACK_GLOW"},
\t\t{"IMAGE_ACHEESEMENTS_BEJEWELED", "IMAGE_ACHIEVEMENT_BEJEWELED"},
\t\t{"IMAGE_ACHEESEMENTS_BOOKWORM", "IMAGE_ACHIEVEMENT_BOOKWORM"},
\t\t{"IMAGE_ACHEESEMENTS_CHINA", "IMAGE_ACHIEVEMENT_TILE_CHINA"},
\t\t{"IMAGE_ACHEESEMENTS_CHUZZLE", "IMAGE_ACHIEVEMENT_CHUZZLE"},
\t\t{"IMAGE_ACHEESEMENTS_HOLE_TILE", "IMAGE_ACHIEVEMENT_TILE"},
\t\t{"IMAGE_ACHEESEMENTS_ICONS", "IMAGE_ACHIEVEMENTS_PORTRAITS"},
\t\t{"IMAGE_ACHEESEMENTS_MORE_BUTTON", "IMAGE_ACHIEVEMENT_MORE"},
\t\t{"IMAGE_ACHEESEMENTS_MORE_BUTTON_HIGHLIGHT", "IMAGE_ACHIEVEMENT_MORE_HIGHLIGHT"},
\t\t{"IMAGE_ACHEESEMENTS_MORE_ROCK", "IMAGE_ACHIEVEMENT_ROCK"},
\t\t{"IMAGE_ACHEESEMENTS_PEGGLE", "IMAGE_ACHIEVEMENT_PEGGLE"},
\t\t{"IMAGE_ACHEESEMENTS_PIPE", "IMAGE_ACHIEVEMENT_PIPE"},
\t\t{"IMAGE_ACHEESEMENTS_TOP_BUTTON", "IMAGE_ACHIEVEMENT_TOP"},
\t\t{"IMAGE_ACHEESEMENTS_TOP_BUTTON_HIGHLIGHT", "IMAGE_ACHIEVEMENT_TOP_HIGHLIGHT"},
\t\t{"IMAGE_ACHEESEMENTS_ZUMA", "IMAGE_ACHIEVEMENT_ZUMA"},
\t\t{"IMAGE_QUICKPLAY_BACK_BUTTON", "IMAGE_QUICKPLAY_LEFT_BUTTON"},
\t\t{"IMAGE_QUICKPLAY_BACK_BUTTON_HIGHLIGHT", "IMAGE_QUICKPLAY_BACK_HIGHLIGHT"},
\t\t{"IMAGE_QUICKPLAY_MINIGAMES_BUTTON", "IMAGE_QUICKPLAY_BUTTON"},
\t\t{"IMAGE_QUICKPLAY_MINIGAMES_BUTTON_HIGHLIGHT", "IMAGE_QUICKPLAY_BUTTON_HIGHLIGHT"},
\t\t{"IMAGE_QUICKPLAY_MINIGAMES_CLOUD", "IMAGE_CLOUD_FOREGROUND"},
\t\t{"IMAGE_QUICKPLAY_PUZZLES_BUTTON", "IMAGE_QUICKPLAY_BUTTON"},
\t\t{"IMAGE_QUICKPLAY_PUZZLES_BUTTON_HIGHLIGHT", "IMAGE_QUICKPLAY_BUTTON_HIGHLIGHT"},
\t\t{"IMAGE_QUICKPLAY_PUZZLES_CLOUD", "IMAGE_CLOUD_FOREGROUND"},
\t\t{"IMAGE_QUICKPLAY_SURVIVAL_BUTTON", "IMAGE_QUICKPLAY_BUTTON"},
\t\t{"IMAGE_QUICKPLAY_SURVIVAL_BUTTON_HIGHLIGHT", "IMAGE_QUICKPLAY_BUTTON_HIGHLIGHT"},
\t\t{"IMAGE_QUICKPLAY_SURVIVAL_CLOUD", "IMAGE_CLOUD_FOREGROUND"},
\t\t{"IMAGE_SELECTORSCREEN_ACHIEVEMENTS_BG", "IMAGE_ACHIEVEMENT_SELECTOR_TILE"},
\t\t{"IMAGE_SELECTORSCREEN_ACHIEVEMENTS_PEDESTAL", "IMAGE_ACHIEVEMENT_BUTTON"},
\t\t{"IMAGE_SELECTORSCREEN_ACHIEVEMENTS_PEDESTAL_PRESS", "IMAGE_ACHIEVEMENT_HIGHLIGHT"},
\t\t{"IMAGE_SELECTORSCREEN_MOREWAYSTOPLAY_BG", "IMAGE_QUICKPLAY_BACKGROUND"},
\t};
\tauto it = aliases.find(theId);
\treturn it == aliases.end() ? nullptr : &it->second;
}

"""
if rm_source.count(alias_marker) != 1:
    raise SystemExit("Could not locate unique ResourceManager::GetImage insertion point")
if "PvzMixedBagImageAlias" not in rm_source:
    rm_source = rm_source.replace(alias_marker, alias_helper + alias_marker, 1)
old_get = """SharedImageRef ResourceManager::GetImage(const std::string &theId)
{
\tResMap::iterator anItr = mImageMap.find(theId);
\tif (anItr != mImageMap.end())
\t\treturn ((ImageRes*)anItr->second.get())->mImage;
\telse
\t\treturn nullptr;
}"""
new_get = """SharedImageRef ResourceManager::GetImage(const std::string &theId)
{
\tResMap::iterator anItr = mImageMap.find(theId);
\tif (anItr != mImageMap.end())
\t\treturn ((ImageRes*)anItr->second.get())->mImage;

\tconst std::string* anAlias = PvzMixedBagImageAlias(theId);
\tif (anAlias != nullptr)
\t{
\t\tResMap::iterator anAliasItr = mImageMap.find(*anAlias);
\t\tif (anAliasItr != mImageMap.end())
\t\t\treturn ((ImageRes*)anAliasItr->second.get())->mImage;
\t}
\treturn nullptr;
}"""
if rm_source.count(old_get) != 1:
    raise SystemExit("Could not locate unique ResourceManager::GetImage body")
rm_source = rm_source.replace(old_get, new_get, 1)
old_throw = """SharedImageRef ResourceManager::GetImageThrow(const std::string &theId)
{
\tResMap::iterator anItr = mImageMap.find(theId);
\tif (anItr != mImageMap.end())
\t{
\t\tImageRes *aRes = (ImageRes*)anItr->second.get();
\t\tif ((MemoryImage*) aRes->mImage != nullptr)
\t\t\treturn aRes->mImage;

\t\tif (mAllowMissingProgramResources && aRes->mFromProgram)
\t\t\treturn nullptr;
\t}


\tFail(std::format("Image resource not found: {}", theId));
\tthrow ResourceManagerException(GetErrorText());
}"""
new_throw = """SharedImageRef ResourceManager::GetImageThrow(const std::string &theId)
{
\tResMap::iterator anItr = mImageMap.find(theId);
\tif (anItr != mImageMap.end())
\t{
\t\tImageRes *aRes = (ImageRes*)anItr->second.get();
\t\tif ((MemoryImage*) aRes->mImage != nullptr)
\t\t\treturn aRes->mImage;

\t\tif (mAllowMissingProgramResources && aRes->mFromProgram)
\t\t\treturn nullptr;
\t}

\tconst std::string* anAlias = PvzMixedBagImageAlias(theId);
\tif (anAlias != nullptr)
\t{
\t\tResMap::iterator anAliasItr = mImageMap.find(*anAlias);
\t\tif (anAliasItr != mImageMap.end())
\t\t{
\t\t\tImageRes *anAliasRes = (ImageRes*)anAliasItr->second.get();
\t\t\tif ((MemoryImage*) anAliasRes->mImage != nullptr)
\t\t\t\treturn anAliasRes->mImage;
\t\t}
\t}

\tFail(std::format("Image resource not found: {}", theId));
\tthrow ResourceManagerException(GetErrorText());
}"""
if rm_source.count(old_throw) != 1:
    raise SystemExit("Could not locate unique ResourceManager::GetImageThrow body")
rm_source = rm_source.replace(old_throw, new_throw, 1)
resource_manager.write_text(rm_source, encoding="utf-8")
print("Installed 30 runtime image aliases backed by existing Mixed Bag resources.")
