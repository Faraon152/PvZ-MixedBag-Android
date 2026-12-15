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
