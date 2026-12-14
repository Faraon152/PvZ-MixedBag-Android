#include "AndroidResourceCatalog.h"
#include "AndroidPakArchive.h"

#include <vector>

bool AndroidResourceCatalog::load(AndroidPakArchive& pak, std::string* error) {
    loaded_ = false;
    std::vector<uint8_t> bytes;
    if (!pak.readFile("properties\\resources.xml", &bytes, error)) return false;
    const std::string xml(bytes.begin(), bytes.end());
    if (!manifest_.parse(xml, error)) return false;
    loaded_ = true;
    return true;
}

const AndroidResourceRecord* AndroidResourceCatalog::find(
    AndroidResourceType type, const std::string& id) const {
    return loaded_ ? manifest_.find(type, id) : nullptr;
}

bool AndroidResourceCatalog::resolveImagePath(
    const AndroidPakArchive& pak, const std::string& id,
    std::string* resolvedPath, std::string* error) const {
    if (!resolvedPath) {
        if (error) *error = "Output path pointer is null";
        return false;
    }
    resolvedPath->clear();
    const AndroidResourceRecord* record = find(AndroidResourceType::Image, id);
    if (!record) {
        if (error) *error = "Image resource ID not found: " + id;
        return false;
    }
    if (pak.contains(record->path)) {
        *resolvedPath = record->path;
        return true;
    }
    static const char* extensions[] = {".png", ".jpg", ".jpeg", ".gif"};
    for (const char* extension : extensions) {
        const std::string candidate = record->path + extension;
        if (pak.contains(candidate)) {
            *resolvedPath = candidate;
            return true;
        }
    }
    if (error) *error = "No image payload found for " + id + " (" + record->path + ")";
    return false;
}
