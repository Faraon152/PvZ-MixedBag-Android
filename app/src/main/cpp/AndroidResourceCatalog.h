#pragma once

#include "AndroidResourceManifest.h"
#include <string>

class AndroidPakArchive;

// Owns the parsed resource manifest and resolves manifest image paths to real
// PAK entries. It deliberately contains no GL objects and is safe to test on host.
class AndroidResourceCatalog {
public:
    bool load(AndroidPakArchive& pak, std::string* error = nullptr);
    bool isLoaded() const { return loaded_; }
    const AndroidResourceManifest& manifest() const { return manifest_; }
    const AndroidResourceRecord* find(AndroidResourceType type,
                                      const std::string& id) const;
    bool resolveImagePath(const AndroidPakArchive& pak, const std::string& id,
                          std::string* resolvedPath,
                          std::string* error = nullptr) const;

private:
    AndroidResourceManifest manifest_;
    bool loaded_ = false;
};
