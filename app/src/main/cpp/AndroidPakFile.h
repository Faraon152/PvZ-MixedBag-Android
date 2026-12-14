#pragma once

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

class AndroidPakArchive;

// A seekable, per-file stream over a decoded entry from AndroidPakArchive.
// Each instance owns its byte buffer, so concurrent game subsystems do not
// contend for the archive's underlying AAsset cursor.
class AndroidPakFile {
public:
    AndroidPakFile() = default;

    bool open(AndroidPakArchive& archive, const std::string& path, std::string* error = nullptr);
    bool openBytes(std::vector<uint8_t> bytes);
    void close();

    size_t read(void* destination, size_t bytes);
    size_t readItems(void* destination, size_t itemSize, size_t itemCount);
    bool seek(int64_t offset, int origin);
    int64_t tell() const;
    size_t size() const;
    bool eof() const;
    int getc();
    int ungetc(int character);
    char* gets(char* destination, int capacity);
    bool isOpen() const;

private:
    std::vector<uint8_t> bytes_;
    size_t position_ = 0;
    bool open_ = false;
};
