#include "AndroidTextureCache.h"

#include "AndroidPakArchive.h"
#include "AndroidPakFile.h"
#include "AndroidResourceCatalog.h"
#include "AndroidPngImage.h"
#include "GlesSpriteRenderer.h"

#include <algorithm>
#include <cctype>
#include <vector>

const AndroidTexture* AndroidTextureCache::loadImage(
    const AndroidResourceCatalog& catalog, AndroidPakArchive& pak,
    GlesSpriteRenderer& renderer, const std::string& resourceId,
    std::string* error) {
    const auto cached = textures_.find(resourceId);
    if (cached != textures_.end()) return &cached->second;

    std::string path;
    if (!catalog.resolveImagePath(pak, resourceId, &path, error)) return nullptr;

    // Android's NDK decoder handles the formats used by this PAK. GIF is
    // intentionally static for now: AImageDecoder supplies its first frame.
    const size_t dot = path.find_last_of('.');
    std::string extension = dot == std::string::npos ? std::string{} : path.substr(dot);
    std::transform(extension.begin(), extension.end(), extension.begin(),
                   [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    if (extension != ".png" && extension != ".jpg" &&
        extension != ".jpeg" && extension != ".gif") {
        if (error) *error = "Unsupported image extension: " + path;
        return nullptr;
    }

    AndroidPakFile file;
    if (!file.open(pak, path, error)) return nullptr;
    constexpr size_t kMaxEncodedImageBytes = 64u * 1024u * 1024u;
    if (file.size() > kMaxEncodedImageBytes) {
        if (error) *error = "Encoded image exceeds 64 MiB safety limit: " + path;
        return nullptr;
    }
    std::vector<uint8_t> encoded(file.size());
    if (file.read(encoded.data(), encoded.size()) != encoded.size()) {
        if (error) *error = "Short read while loading image: " + path;
        return nullptr;
    }
    AndroidRgbaImage decoded;
    if (!decodeAndroidImageRgba(encoded, &decoded, error)) return nullptr;
    const GLuint texture = renderer.createTexture(decoded.pixels, decoded.width,
                                                   decoded.height, error);
    if (!texture) return nullptr;

    AndroidTexture value;
    value.handle = texture;
    value.width = decoded.width;
    value.height = decoded.height;
    const auto inserted = textures_.emplace(resourceId, value);
    return &inserted.first->second;
}

void AndroidTextureCache::release() {
    for (auto& pair : textures_) {
        if (pair.second.handle) glDeleteTextures(1, &pair.second.handle);
    }
    textures_.clear();
}
