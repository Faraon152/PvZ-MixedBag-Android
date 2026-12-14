#pragma once

#include "AndroidResourceManifest.h"
#include <GLES2/gl2.h>
#include <cstdint>
#include <string>
#include <unordered_map>

class AndroidPakArchive;
class AndroidResourceCatalog;
class GlesSpriteRenderer;

struct AndroidTexture {
    GLuint handle = 0;
    uint32_t width = 0;
    uint32_t height = 0;
};

// GL-context-bound cache. Call release() before destroying the EGL context.
class AndroidTextureCache {
public:
    const AndroidTexture* loadImage(const AndroidResourceCatalog& catalog,
                                    AndroidPakArchive& pak,
                                    GlesSpriteRenderer& renderer,
                                    const std::string& resourceId,
                                    std::string* error = nullptr);
    void release();
    size_t size() const { return textures_.size(); }

private:
    std::unordered_map<std::string, AndroidTexture> textures_;
};
