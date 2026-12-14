#include "AndroidPakArchive.h"

#include <algorithm>
#include <cctype>
#include <cstdio>
#include <limits>

namespace {
constexpr uint32_t kPakMagic = 0xBAC04AC0u;
constexpr uint8_t kEndFlag = 0x80u;
constexpr uint8_t kXorKey = 0xF7u;
constexpr size_t kMaxNameLength = 255;

uint32_t readLe32(const uint8_t* p) {
    return static_cast<uint32_t>(p[0]) |
           (static_cast<uint32_t>(p[1]) << 8) |
           (static_cast<uint32_t>(p[2]) << 16) |
           (static_cast<uint32_t>(p[3]) << 24);
}
}

AndroidPakArchive::~AndroidPakArchive() { close(); }

void AndroidPakArchive::close() {
    std::lock_guard<std::mutex> lock(mutex_);
    if (asset_) AAsset_close(asset_);
    asset_ = nullptr;
    assetLength_ = 0;
    entries_.clear();
    orderedKeys_.clear();
}

bool AndroidPakArchive::readExact(void* dst, size_t bytes) {
    auto* out = static_cast<uint8_t*>(dst);
    size_t done = 0;
    while (done < bytes) {
        const int request = static_cast<int>(std::min<size_t>(bytes - done, 1024 * 1024));
        const int got = AAsset_read(asset_, out + done, request);
        if (got <= 0) return false;
        done += static_cast<size_t>(got);
    }
    return true;
}

bool AndroidPakArchive::readDecoded(void* dst, size_t bytes) {
    if (!readExact(dst, bytes)) return false;
    auto* p = static_cast<uint8_t*>(dst);
    for (size_t i = 0; i < bytes; ++i) p[i] ^= kXorKey;
    return true;
}

std::string AndroidPakArchive::normalize(const std::string& path) {
    std::string result;
    result.reserve(path.size());
    bool previousSlash = false;
    for (unsigned char ch : path) {
        char c = (ch == '/') ? '\\' : static_cast<char>(std::toupper(ch));
        if (c == '\\') {
            if (!previousSlash) result.push_back(c);
            previousSlash = true;
        } else {
            result.push_back(c);
            previousSlash = false;
        }
    }
    while (!result.empty() && result.front() == '\\') result.erase(result.begin());
    return result;
}

bool AndroidPakArchive::open(AAssetManager* manager, const char* assetName, std::string* error) {
    close();
    if (!manager || !assetName) {
        if (error) *error = "AssetManager or asset name is null";
        return false;
    }

    AAsset* candidate = AAssetManager_open(manager, assetName, AASSET_MODE_RANDOM);
    if (!candidate) {
        if (error) *error = std::string("Cannot open APK asset: ") + assetName +
                            ". Put the mod's main.pak in app/src/main/assets/";
        return false;
    }

    asset_ = candidate;
    assetLength_ = static_cast<uint64_t>(AAsset_getLength64(asset_));
    if (assetLength_ < 9 || AAsset_seek64(asset_, 0, SEEK_SET) < 0) {
        if (error) *error = "PAK is too small or cannot be seeked";
        close();
        return false;
    }

    uint8_t header[8]{};
    if (!readDecoded(header, sizeof(header))) {
        if (error) *error = "Cannot read PAK header";
        close();
        return false;
    }
    const uint32_t magic = readLe32(header);
    const uint32_t version = readLe32(header + 4);
    if (magic != kPakMagic || version != 0) {
        if (error) *error = "Unsupported PAK header (bad magic or version)";
        close();
        return false;
    }

    uint64_t payloadBytes = 0;
    bool foundEnd = false;
    for (uint32_t record = 0; record < 100000; ++record) {
        uint8_t flags = 0;
        if (!readDecoded(&flags, 1)) break;
        if ((flags & kEndFlag) != 0) {
            foundEnd = true;
            break;
        }

        uint8_t nameLength = 0;
        if (!readDecoded(&nameLength, 1) || nameLength == 0 || nameLength > kMaxNameLength) {
            if (error) *error = "Invalid PAK entry name length";
            close();
            return false;
        }
        std::vector<uint8_t> nameBytes(nameLength);
        uint8_t sizeBytes[4]{};
        uint8_t timestamp[8]{};
        if (!readDecoded(nameBytes.data(), nameBytes.size()) ||
            !readDecoded(sizeBytes, sizeof(sizeBytes)) ||
            !readDecoded(timestamp, sizeof(timestamp))) {
            if (error) *error = "Truncated PAK directory";
            close();
            return false;
        }
        const uint32_t fileSize = readLe32(sizeBytes);
        std::string name(nameBytes.begin(), nameBytes.end());
        const std::string key = normalize(name);
        const bool hasParentSegment = key == ".." || key.rfind("..\\", 0) == 0 ||
                                      key.find("\\..\\") != std::string::npos ||
                                      (key.size() >= 3 && key.compare(key.size() - 3, 3, "\\..") == 0);
        if (key.empty() || hasParentSegment) {
            if (error) *error = "Unsafe or empty path in PAK directory";
            close();
            return false;
        }
        if (payloadBytes > std::numeric_limits<uint64_t>::max() - fileSize) {
            if (error) *error = "PAK payload size overflow";
            close();
            return false;
        }
        Entry entry;
        entry.name = name;
        entry.size = fileSize;
        if (entries_.find(key) != entries_.end()) {
            if (error) *error = "Duplicate path in PAK directory: " + name;
            close();
            return false;
        }
        entries_.emplace(key, std::move(entry));
        orderedKeys_.push_back(key);
        payloadBytes += fileSize;
    }

    if (!foundEnd) {
        if (error) *error = "PAK directory has no end marker";
        close();
        return false;
    }

    const off64_t dataStart = AAsset_seek64(asset_, 0, SEEK_CUR);
    if (dataStart < 0 || static_cast<uint64_t>(dataStart) + payloadBytes != assetLength_) {
        if (error) *error = "PAK directory/payload sizes do not match archive length";
        close();
        return false;
    }

    uint64_t nextOffset = static_cast<uint64_t>(dataStart);
    for (const std::string& key : orderedKeys_) {
        Entry& entry = entries_.at(key);
        entry.offset = nextOffset;
        nextOffset += entry.size;
    }
    if (AAsset_seek64(asset_, 0, SEEK_SET) < 0) {
        if (error) *error = "Cannot reset PAK stream";
        close();
        return false;
    }
    return true;
}

bool AndroidPakArchive::contains(const std::string& path) const {
    std::lock_guard<std::mutex> lock(mutex_);
    return entries_.find(normalize(path)) != entries_.end();
}

bool AndroidPakArchive::readFile(const std::string& path, std::vector<uint8_t>* out, std::string* error) {
    if (!out) {
        if (error) *error = "Output buffer is null";
        return false;
    }
    std::lock_guard<std::mutex> lock(mutex_);
    if (!asset_) {
        if (error) *error = "PAK is not open";
        return false;
    }
    const auto it = entries_.find(normalize(path));
    if (it == entries_.end()) {
        if (error) *error = "File not found in PAK: " + path;
        return false;
    }
    const Entry& entry = it->second;
    if (entry.offset > assetLength_ || entry.size > assetLength_ - entry.offset ||
        AAsset_seek64(asset_, static_cast<off64_t>(entry.offset), SEEK_SET) < 0) {
        if (error) *error = "Invalid PAK entry bounds: " + path;
        return false;
    }
    out->resize(entry.size);
    if (entry.size && !readExact(out->data(), entry.size)) {
        if (error) *error = "Cannot read PAK entry: " + path;
        out->clear();
        return false;
    }
    for (uint8_t& byte : *out) byte ^= kXorKey;
    return true;
}

std::vector<std::string> AndroidPakArchive::listNames() const {
    std::lock_guard<std::mutex> lock(mutex_);
    std::vector<std::string> names;
    names.reserve(entries_.size());
    for (const auto& pair : entries_) names.push_back(pair.second.name);
    std::sort(names.begin(), names.end());
    return names;
}
