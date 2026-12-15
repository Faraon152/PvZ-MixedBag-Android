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
print("Applied PAK-embedded properties import adjustment.")
