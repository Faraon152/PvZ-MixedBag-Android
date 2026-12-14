#pragma once

#include <GLES2/gl2.h>
#include <cstdint>
#include <string>
#include <vector>

class GlesSpriteRenderer {
public:
    bool initialize(std::string* error = nullptr);
    void shutdown();
    GLuint createTexture(const std::vector<uint8_t>& rgba, uint32_t width,
                         uint32_t height, std::string* error = nullptr);
    void beginFrame(int surfaceWidth, int surfaceHeight);
    void draw(GLuint texture, float x, float y, float width, float height,
              float u0 = 0.0f, float v0 = 0.0f,
              float u1 = 1.0f, float v1 = 1.0f);
    void endFrame();
    bool isInitialized() const { return program_ != 0; }

private:
    GLuint program_ = 0;
    GLint positionLocation_ = -1;
    GLint texCoordLocation_ = -1;
    GLint samplerLocation_ = -1;
};
