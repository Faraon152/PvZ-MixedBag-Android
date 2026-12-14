// Host-only stand-in for Android's AAssetManager API, used to test the real
// PAK parser against a supplied main.pak without requiring an Android SDK.
#include <android/asset_manager.h>
#include <cstdio>

struct AAssetManager {};
struct AAsset { FILE* file; off64_t length; };

extern "C" AAsset* AAssetManager_open(AAssetManager*, const char* filename, int) {
    FILE* file = std::fopen(filename, "rb");
    if (!file) return nullptr;
    if (fseeko(file, 0, SEEK_END) != 0) { std::fclose(file); return nullptr; }
    const off64_t length = static_cast<off64_t>(ftello(file));
    if (fseeko(file, 0, SEEK_SET) != 0) { std::fclose(file); return nullptr; }
    return new AAsset{file, length};
}
extern "C" void AAsset_close(AAsset* asset) {
    if (asset) { std::fclose(asset->file); delete asset; }
}
extern "C" int AAsset_read(AAsset* asset, void* buffer, size_t count) {
    return static_cast<int>(std::fread(buffer, 1, count, asset->file));
}
extern "C" off64_t AAsset_seek64(AAsset* asset, off64_t offset, int whence) {
    if (fseeko(asset->file, offset, whence) != 0) return -1;
    return ftello(asset->file);
}
extern "C" off64_t AAsset_getLength64(AAsset* asset) { return asset->length; }
