#include "GlesSpriteRenderer.h"

#include <algorithm>
#include <cstddef>

namespace {
constexpr float kLogicalWidth = 800.0f;
constexpr float kLogicalHeight = 600.0f;

GLuint compileShader(GLenum type, const char* source, std::string* error) {
    const GLuint shader = glCreateShader(type);
    glShaderSource(shader, 1, &source, nullptr);
    glCompileShader(shader);
    GLint compiled = GL_FALSE;
    glGetShaderiv(shader, GL_COMPILE_STATUS, &compiled);
    if (compiled == GL_TRUE) return shader;
    GLint length = 0;
    glGetShaderiv(shader, GL_INFO_LOG_LENGTH, &length);
    std::string log(static_cast<size_t>(std::max(length, 1)), '\0');
    glGetShaderInfoLog(shader, length, nullptr, log.data());
    if (error) *error = "shader compilation failed: " + log;
    glDeleteShader(shader);
    return 0;
}
}

bool GlesSpriteRenderer::initialize(std::string* error) {
    static const char* vertexSource =
        "attribute vec2 aPosition;\n"
        "attribute vec2 aTexCoord;\n"
        "varying vec2 vTexCoord;\n"
        "void main(){ gl_Position=vec4(aPosition,0.0,1.0); vTexCoord=aTexCoord; }\n";
    static const char* fragmentSource =
        "precision mediump float;\n"
        "varying vec2 vTexCoord;\n"
        "uniform sampler2D uTexture;\n"
        "void main(){ gl_FragColor=texture2D(uTexture,vTexCoord); }\n";

    shutdown();
    const GLuint vertex = compileShader(GL_VERTEX_SHADER, vertexSource, error);
    if (!vertex) return false;
    const GLuint fragment = compileShader(GL_FRAGMENT_SHADER, fragmentSource, error);
    if (!fragment) {
        glDeleteShader(vertex);
        return false;
    }
    program_ = glCreateProgram();
    glAttachShader(program_, vertex);
    glAttachShader(program_, fragment);
    glBindAttribLocation(program_, 0, "aPosition");
    glBindAttribLocation(program_, 1, "aTexCoord");
    glLinkProgram(program_);
    glDeleteShader(vertex);
    glDeleteShader(fragment);

    GLint linked = GL_FALSE;
    glGetProgramiv(program_, GL_LINK_STATUS, &linked);
    if (linked != GL_TRUE) {
        GLint length = 0;
        glGetProgramiv(program_, GL_INFO_LOG_LENGTH, &length);
        std::string log(static_cast<size_t>(std::max(length, 1)), '\0');
        glGetProgramInfoLog(program_, length, nullptr, log.data());
        if (error) *error = "shader program link failed: " + log;
        shutdown();
        return false;
    }
    positionLocation_ = glGetAttribLocation(program_, "aPosition");
    texCoordLocation_ = glGetAttribLocation(program_, "aTexCoord");
    samplerLocation_ = glGetUniformLocation(program_, "uTexture");
    return true;
}

void GlesSpriteRenderer::shutdown() {
    if (program_) glDeleteProgram(program_);
    program_ = 0;
    positionLocation_ = texCoordLocation_ = samplerLocation_ = -1;
}

GLuint GlesSpriteRenderer::createTexture(const std::vector<uint8_t>& rgba,
                                         uint32_t width, uint32_t height,
                                         std::string* error) {
    if (!width || !height || rgba.size() !=
        static_cast<size_t>(width) * static_cast<size_t>(height) * 4u) {
        if (error) *error = "RGBA buffer size does not match image dimensions";
        return 0;
    }
    GLint maxTextureSize = 0;
    glGetIntegerv(GL_MAX_TEXTURE_SIZE, &maxTextureSize);
    if (width > static_cast<uint32_t>(maxTextureSize) ||
        height > static_cast<uint32_t>(maxTextureSize)) {
        if (error) *error = "image exceeds GL_MAX_TEXTURE_SIZE";
        return 0;
    }
    GLuint texture = 0;
    glGenTextures(1, &texture);
    glBindTexture(GL_TEXTURE_2D, texture);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, static_cast<GLsizei>(width),
                 static_cast<GLsizei>(height), 0, GL_RGBA, GL_UNSIGNED_BYTE,
                 rgba.data());
    const GLenum glError = glGetError();
    glBindTexture(GL_TEXTURE_2D, 0);
    if (glError != GL_NO_ERROR) {
        glDeleteTextures(1, &texture);
        if (error) *error = "glTexImage2D failed (GL error " +
                            std::to_string(static_cast<unsigned>(glError)) + ")";
        return 0;
    }
    return texture;
}

void GlesSpriteRenderer::beginFrame(int surfaceWidth, int surfaceHeight) {
    glViewport(0, 0, surfaceWidth, surfaceHeight);
    glClearColor(0.035f, 0.045f, 0.07f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT);
    if (surfaceWidth <= 0 || surfaceHeight <= 0) return;
    const float targetAspect = kLogicalWidth / kLogicalHeight;
    const float surfaceAspect = static_cast<float>(surfaceWidth) / surfaceHeight;
    int viewportWidth = surfaceWidth;
    int viewportHeight = surfaceHeight;
    if (surfaceAspect > targetAspect) {
        viewportWidth = static_cast<int>(surfaceHeight * targetAspect);
    } else {
        viewportHeight = static_cast<int>(surfaceWidth / targetAspect);
    }
    glViewport((surfaceWidth - viewportWidth) / 2,
               (surfaceHeight - viewportHeight) / 2,
               viewportWidth, viewportHeight);
    glUseProgram(program_);
    glUniform1i(samplerLocation_, 0);
    glEnable(GL_BLEND);
    // Android's RGBA_8888 decoder returns premultiplied-alpha pixels.
    glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
}

void GlesSpriteRenderer::draw(GLuint texture, float x, float y, float width,
                              float height, float u0, float v0,
                              float u1, float v1) {
    if (!program_ || !texture || width <= 0.0f || height <= 0.0f) return;
    const float left = (x / kLogicalWidth) * 2.0f - 1.0f;
    const float right = ((x + width) / kLogicalWidth) * 2.0f - 1.0f;
    const float top = 1.0f - (y / kLogicalHeight) * 2.0f;
    const float bottom = 1.0f - ((y + height) / kLogicalHeight) * 2.0f;
    // Interleaved position + UV; top row of decoded image is sampled at v=0.
    const GLfloat vertices[] = {
        left, top, u0, v0,
        left, bottom, u0, v1,
        right, top, u1, v0,
        right, bottom, u1, v1
    };
    glActiveTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D, texture);
    glEnableVertexAttribArray(static_cast<GLuint>(positionLocation_));
    glEnableVertexAttribArray(static_cast<GLuint>(texCoordLocation_));
    glVertexAttribPointer(static_cast<GLuint>(positionLocation_), 2, GL_FLOAT,
                          GL_FALSE, 4 * sizeof(GLfloat), vertices);
    glVertexAttribPointer(static_cast<GLuint>(texCoordLocation_), 2, GL_FLOAT,
                          GL_FALSE, 4 * sizeof(GLfloat), vertices + 2);
    glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
    glDisableVertexAttribArray(static_cast<GLuint>(positionLocation_));
    glDisableVertexAttribArray(static_cast<GLuint>(texCoordLocation_));
    glBindTexture(GL_TEXTURE_2D, 0);
}

void GlesSpriteRenderer::endFrame() {
    glDisable(GL_BLEND);
}
