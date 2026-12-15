#pragma once

#include <cstddef>
#include <string>
#include <unordered_map>
#include <vector>

enum class AndroidResourceType { Image, Sound, Font, Unknown };

struct AndroidResourceRecord {
    AndroidResourceType type = AndroidResourceType::Unknown;
    std::string id;
    std::string path;
    std::string group;
    std::string alphaGridPath;
    int cols = 1;
    int rows = 1;
    bool minSubdivide = false;
};

// Parses the simple ResourceManifest subset used by PvZ resources.xml.
// SetDefaults changes the path and ID prefix for following resources in a
// <Resources> group. Unknown tags are skipped rather than treated as assets.
class AndroidResourceManifest {
public:
    bool parse(const std::string& xml, std::string* error = nullptr);
    const AndroidResourceRecord* find(AndroidResourceType type,
                                      const std::string& id) const;
    const std::vector<AndroidResourceRecord>& records() const { return records_; }
    size_t count(AndroidResourceType type) const;

private:
    std::vector<AndroidResourceRecord> records_;
    std::unordered_map<std::string, size_t> byKey_;
};
