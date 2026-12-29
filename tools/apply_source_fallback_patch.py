#!/usr/bin/env python3
"""Patch the generated Android bootstrap to install optional GOTY XML sources."""
from pathlib import Path

activity = Path(
    "third_party/PvZ-Portable/android/app/src/main/java/"
    "io/github/wszqkzqk/pvzportable/BundledResourceActivity.java"
)
source = activity.read_text(encoding="utf-8")

if "installSourceFallback(dir)" not in source:
    import_anchor = "import java.io.OutputStream;\n"
    extra_imports = (
        "import java.io.FileNotFoundException;\n"
        "import java.io.IOException;\n"
        "import java.util.zip.ZipEntry;\n"
        "import java.util.zip.ZipInputStream;\n"
    )
    if source.count(import_anchor) != 1:
        raise SystemExit("Cannot locate Java import insertion point")
    source = source.replace(import_anchor, import_anchor + extra_imports, 1)

    call_anchor = (
        '            File properties = new File(dir, "properties");\n'
        '            if (!properties.isDirectory() && !properties.mkdirs()) return false;\n'
        '            Log.i(TAG, "Bundled Mixed Bag PAK ready: " + pak.length() + " bytes");'
    )
    call_replacement = (
        '            File properties = new File(dir, "properties");\n'
        '            if (!properties.isDirectory() && !properties.mkdirs()) return false;\n'
        '            if (!installSourceFallback(dir)) return false;\n'
        '            Log.i(TAG, "Bundled Mixed Bag PAK ready: " + pak.length() + " bytes");'
    )
    if source.count(call_anchor) != 1:
        raise SystemExit("Cannot locate resource installer insertion point")
    source = source.replace(call_anchor, call_replacement, 1)

    method = r'''
    /**
     * Installs original XML definitions from source-fallback.zip into the
     * resource root. The archive is optional so diagnostic builds can still
     * start; without it, incompatible legacy compiled definitions may fail.
     */
    private boolean installSourceFallback(File root) {
        File marker = new File(root, ".source-fallback-v3-mixedbag.ok");
        if (marker.isFile()) return true;
        try (InputStream asset = getAssets().open("source-fallback.zip");
             ZipInputStream zip = new ZipInputStream(asset)) {
            byte[] buffer = new byte[32768];
            String rootPath = root.getCanonicalPath() + File.separator;
            ZipEntry entry;
            int files = 0;
            while ((entry = zip.getNextEntry()) != null) {
                File target = new File(root, entry.getName());
                String targetPath = target.getCanonicalPath();
                if (!targetPath.startsWith(rootPath)) {
                    throw new IOException("Unsafe source archive path: " + entry.getName());
                }
                if (entry.isDirectory()) {
                    if (!target.isDirectory() && !target.mkdirs()) {
                        throw new IOException("Cannot create " + target);
                    }
                } else {
                    File parent = target.getParentFile();
                    if (parent != null && !parent.isDirectory() && !parent.mkdirs()) {
                        throw new IOException("Cannot create " + parent);
                    }
                    try (OutputStream out = new FileOutputStream(target)) {
                        int count;
                        while ((count = zip.read(buffer)) != -1) out.write(buffer, 0, count);
                    }
                    files++;
                }
                zip.closeEntry();
            }
            File trailFile = new File(root, "particles/IceTrail.trail");
            File trailParent = trailFile.getParentFile();
            if (trailParent != null && !trailParent.isDirectory() && !trailParent.mkdirs()) {
                throw new IOException("Cannot create " + trailParent);
            }
            try (InputStream trailAsset = getAssets().open("IceTrail.trail");
                 FileOutputStream trailOut = new FileOutputStream(trailFile)) {
                int count;
                while ((count = trailAsset.read(buffer)) != -1) trailOut.write(buffer, 0, count);
            }
            try (FileOutputStream out = new FileOutputStream(marker)) {
                out.write(("files=" + files + "\ntrail=particles/IceTrail.trail\n").getBytes("UTF-8"));
            }
            Log.i(TAG, "Installed " + files + " original XML source files and IceTrail.trail");
            return true;
        } catch (FileNotFoundException missing) {
            Log.w(TAG, "source-fallback.zip is not bundled; legacy XML fallback is unavailable");
            return true;
        } catch (Exception error) {
            Log.e(TAG, "Could not install original XML source fallback", error);
            return false;
        }
    }
'''
    insert_at = source.rfind("\n}")
    if insert_at < 0:
        raise SystemExit("Cannot locate Java class end")
    source = source[:insert_at] + "\n" + method + source[insert_at:]

source = source.replace("ANDROID TEST BUILD 73", "ANDROID TEST BUILD 75")
activity.write_text(source, encoding="utf-8")
print("Patched BundledResourceActivity with safe optional XML source extraction.")

strings = Path("third_party/PvZ-Portable/android/app/src/main/res/values/strings.xml")
if strings.exists():
    value = strings.read_text(encoding="utf-8")
    value = value.replace("PvZ Mixed Bag BUILD 73", "PvZ Mixed Bag BUILD 75")
    strings.write_text(value, encoding="utf-8")

payload = Path("app/src/main/assets/source-fallback.zip")
if payload.is_file():
    print(f"Source fallback archive found: {payload.stat().st_size} bytes")
else:
    print("WARNING: source-fallback.zip is not in app/src/main/assets; installer will log that XML fallback is unavailable.")
