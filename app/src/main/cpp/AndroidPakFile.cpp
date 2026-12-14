#include "AndroidPakFile.h"

#include "AndroidPakArchive.h"

#include <algorithm>
#include <cstdio>
#include <cstring>
#include <limits>

bool AndroidPakFile::open(AndroidPakArchive& archive, const std::string& path, std::string* error) {
    std::vector<uint8_t> decoded;
    if (!archive.readFile(path, &decoded, error)) {
        close();
        return false;
    }
    return openBytes(std::move(decoded));
}

bool AndroidPakFile::openBytes(std::vector<uint8_t> bytes) {
    close();
    bytes_ = std::move(bytes);
    position_ = 0;
    open_ = true;
    return true;
}

void AndroidPakFile::close() {
    bytes_.clear();
    bytes_.shrink_to_fit();
    position_ = 0;
    open_ = false;
}

size_t AndroidPakFile::read(void* destination, size_t bytes) {
    if (!open_ || (!destination && bytes != 0)) return 0;
    const size_t available = bytes_.size() - position_;
    const size_t count = std::min(bytes, available);
    if (count != 0) std::memcpy(destination, bytes_.data() + position_, count);
    position_ += count;
    return count;
}

size_t AndroidPakFile::readItems(void* destination, size_t itemSize, size_t itemCount) {
    if (itemSize == 0 || itemCount == 0) return 0;
    if (itemCount > std::numeric_limits<size_t>::max() / itemSize) return 0;
    const size_t requested = itemSize * itemCount;
    return read(destination, requested) / itemSize;
}

bool AndroidPakFile::seek(int64_t offset, int origin) {
    if (!open_) return false;
    int64_t base = 0;
    switch (origin) {
        case SEEK_SET: base = 0; break;
        case SEEK_CUR:
            if (position_ > static_cast<size_t>(std::numeric_limits<int64_t>::max())) return false;
            base = static_cast<int64_t>(position_);
            break;
        case SEEK_END:
            if (bytes_.size() > static_cast<size_t>(std::numeric_limits<int64_t>::max())) return false;
            base = static_cast<int64_t>(bytes_.size());
            break;
        default: return false;
    }
    if ((offset > 0 && base > std::numeric_limits<int64_t>::max() - offset) ||
        (offset < 0 && base < std::numeric_limits<int64_t>::min() - offset)) return false;
    const int64_t target = base + offset;
    if (target < 0 || static_cast<uint64_t>(target) > bytes_.size()) return false;
    position_ = static_cast<size_t>(target);
    return true;
}

int64_t AndroidPakFile::tell() const {
    return open_ ? static_cast<int64_t>(position_) : -1;
}

size_t AndroidPakFile::size() const { return open_ ? bytes_.size() : 0; }
bool AndroidPakFile::eof() const { return !open_ || position_ >= bytes_.size(); }
bool AndroidPakFile::isOpen() const { return open_; }

int AndroidPakFile::getc() {
    // Match the original PakInterface::FGetC behavior: text reads omit CR
    // bytes, while binary reads through read()/readItems() remain unchanged.
    uint8_t value = 0;
    while (read(&value, 1) == 1) {
        if (value != '\r') return static_cast<int>(value);
    }
    return EOF;
}

int AndroidPakFile::ungetc(int character) {
    if (!open_ || character == EOF || position_ == 0) return EOF;
    --position_;
    return character;
}

char* AndroidPakFile::gets(char* destination, int capacity) {
    if (!open_ || !destination || capacity <= 0) return nullptr;
    int count = 0;
    while (count < capacity - 1) {
        const int character = getc();
        if (character == EOF) break;
        destination[count++] = static_cast<char>(character);
        if (character == '\n') break;
    }
    if (count == 0) return nullptr;
    destination[count] = '\0';
    return destination;
}
