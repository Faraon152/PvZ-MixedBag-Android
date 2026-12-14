#pragma once

#include <android/asset_manager.h>
#include <cstdint>
#include <mutex>
#include <string>
#include <unordered_map>
#include <vector>

// Reader for the original PvZ PAK container used by the supplied source.
// The container is XOR-obfuscated byte-by-byte with 0xF7, including its header.
// Keep the AAsset open for the lifetime of this object.
class AndroidPakArchive {
public:
    struct Entry {
        std::string name;
        uint64_t offset = 0;
        uint32_t size = 0;
    };

    AndroidPakArchive() = default;
    ~AndroidPakArchive();
    AndroidPakArchive(const AndroidPakArchive&) = delete;
    AndroidPakArchive& operator=(const AndroidPakArchive&) = delete;

    bool open(AAssetManager* manager, const char* assetName, std::string* error);
    void close();
    bool isOpen() const { return asset_ != nullptr; }
    size_t entryCount() const { return entries_.size(); }
    bool contains(const std::string& path) const;
    bool readFile(const std::string& path, std::vector<uint8_t>* out, std::string* error);
    std::vector<std::string> listNames() const;

private:
    static std::string normalize(const std::string& path);
    bool readExact(void* dst, size_t bytes);
    bool readDecoded(void* dst, size_t bytes);

    AAsset* asset_ = nullptr;
    uint64_t assetLength_ = 0;
    std::unordered_map<std::string, Entry> entries_;
    std::vector<std::string> orderedKeys_;
    mutable std::mutex mutex_;
};
