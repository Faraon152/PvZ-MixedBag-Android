#include "AndroidResourceManifest.h"

#include <algorithm>
#include <cctype>
#include <cstdlib>
#include <utility>

namespace {
struct Tag {
    std::string name;
    std::unordered_map<std::string, std::string> attributes;
    bool closing = false;
};

bool isNameChar(char c) {
    const unsigned char u = static_cast<unsigned char>(c);
    return std::isalnum(u) || c == '_' || c == '-' || c == ':' || c == '.';
}

void skipSpace(const std::string& s, size_t& p) {
    while (p < s.size() && std::isspace(static_cast<unsigned char>(s[p]))) ++p;
}

bool parseTag(const std::string& xml, size_t& p, Tag& tag) {
    while (p < xml.size()) {
        const size_t open = xml.find('<', p);
        if (open == std::string::npos) { p = xml.size(); return false; }
        p = open + 1;
        if (p < xml.size() && xml[p] == '?') {
            const size_t end = xml.find("?>", p + 1);
            p = end == std::string::npos ? xml.size() : end + 2;
            continue;
        }
        if (p < xml.size() && xml[p] == '!') {
            if (xml.compare(p, 3, "!--") == 0) {
                const size_t end = xml.find("-->", p + 3);
                p = end == std::string::npos ? xml.size() : end + 3;
            } else {
                const size_t end = xml.find('>', p + 1);
                p = end == std::string::npos ? xml.size() : end + 1;
            }
            continue;
        }
        break;
    }
    if (p >= xml.size()) return false;
    tag = {};
    if (xml[p] == '/') { tag.closing = true; ++p; }
    const size_t nameStart = p;
    while (p < xml.size() && isNameChar(xml[p])) ++p;
    if (p == nameStart) return false;
    tag.name = xml.substr(nameStart, p - nameStart);
    while (p < xml.size()) {
        skipSpace(xml, p);
        if (p >= xml.size()) return false;
        if (xml[p] == '>') { ++p; return true; }
        if (xml[p] == '/') {
            ++p;
            if (p < xml.size() && xml[p] == '>') { ++p; return true; }
            continue;
        }
        const size_t keyStart = p;
        while (p < xml.size() && isNameChar(xml[p])) ++p;
        if (p == keyStart) { ++p; continue; }
        std::string key = xml.substr(keyStart, p - keyStart);
        skipSpace(xml, p);
        if (p >= xml.size() || xml[p] != '=') continue;
        ++p;
        skipSpace(xml, p);
        if (p >= xml.size() || (xml[p] != '\'' && xml[p] != '"')) continue;
        const char quote = xml[p++];
        const size_t valueStart = p;
        const size_t valueEnd = xml.find(quote, p);
        if (valueEnd == std::string::npos) return false;
        tag.attributes.emplace(std::move(key), xml.substr(valueStart, valueEnd - valueStart));
        p = valueEnd + 1;
    }
    return false;
}

std::string attr(const Tag& tag, const char* key) {
    const auto it = tag.attributes.find(key);
    return it == tag.attributes.end() ? std::string{} : it->second;
}

std::string typeKey(AndroidResourceType type, const std::string& id) {
    return std::to_string(static_cast<int>(type)) + ":" + id;
}

AndroidResourceType resourceType(const std::string& name) {
    if (name == "Image") return AndroidResourceType::Image;
    if (name == "Sound") return AndroidResourceType::Sound;
    if (name == "Font") return AndroidResourceType::Font;
    return AndroidResourceType::Unknown;
}
}

bool AndroidResourceManifest::parse(const std::string& xml, std::string* error) {
    records_.clear();
    byKey_.clear();
    std::string defaultPath;
    std::string defaultPrefix;
    std::string currentGroup;
    size_t cursor = 0;
    Tag tag;
    while (parseTag(xml, cursor, tag)) {
        if (tag.closing) {
            if (tag.name == "Resources") { defaultPath.clear(); defaultPrefix.clear(); currentGroup.clear(); }
            continue;
        }
        if (tag.name == "Resources") {
            defaultPath.clear();
            defaultPrefix.clear();
            currentGroup = attr(tag, "id");
            continue;
        }
        if (tag.name == "SetDefaults") {
            const std::string path = attr(tag, "path");
            const std::string prefix = attr(tag, "idprefix");
            if (!path.empty()) defaultPath = path;
            if (!prefix.empty()) defaultPrefix = prefix;
            continue;
        }
        const AndroidResourceType type = resourceType(tag.name);
        if (type == AndroidResourceType::Unknown) continue;
        const std::string rawId = attr(tag, "id");
        const std::string rawPath = attr(tag, "path");
        if (rawId.empty() || rawPath.empty()) {
            if (error) *error = "Resource tag is missing id or path: " + tag.name;
            records_.clear(); byKey_.clear(); return false;
        }
        AndroidResourceRecord record;
        record.type = type;
        record.id = defaultPrefix + rawId;
        record.path = defaultPath.empty() ? rawPath : defaultPath + "\\" + rawPath;
        record.group = currentGroup;
        const std::string cols = attr(tag, "cols");
        const std::string rows = attr(tag, "rows");
        if (!cols.empty()) record.cols = std::max(1, std::atoi(cols.c_str()));
        if (!rows.empty()) record.rows = std::max(1, std::atoi(rows.c_str()));
        record.minSubdivide = tag.attributes.find("minsubdivide") != tag.attributes.end();
        const std::string alphaGrid = attr(tag, "alphagrid");
        if (!alphaGrid.empty()) {
            record.alphaGridPath = defaultPath.empty()
                ? alphaGrid : defaultPath + "\\" + alphaGrid;
        }
        for (char& ch : record.path) if (ch == '/') ch = '\\';
        for (char& ch : record.alphaGridPath) if (ch == '/') ch = '\\';
        const std::string key = typeKey(record.type, record.id);
        if (byKey_.find(key) != byKey_.end()) {
            if (error) *error = "Duplicate resource ID: " + record.id;
            records_.clear(); byKey_.clear(); return false;
        }
        byKey_.emplace(key, records_.size());
        records_.push_back(std::move(record));
    }
    if (records_.empty()) {
        if (error) *error = "No Image/Sound/Font entries found in ResourceManifest";
        return false;
    }
    return true;
}

const AndroidResourceRecord* AndroidResourceManifest::find(
    AndroidResourceType type, const std::string& id) const {
    const auto it = byKey_.find(typeKey(type, id));
    return it == byKey_.end() ? nullptr : &records_[it->second];
}

size_t AndroidResourceManifest::count(AndroidResourceType type) const {
    size_t result = 0;
    for (const auto& record : records_) if (record.type == type) ++result;
    return result;
}
