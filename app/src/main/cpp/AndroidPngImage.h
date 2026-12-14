#pragma once

#include <cstdint>
#include <string>
#include <vector>

struct AndroidRgbaImage {
    uint32_t width = 0;
    uint32_t height = 0;
    std::vector<uint8_t> pixels; // tightly packed RGBA8, top row first
};

// Uses Android's platform image decoder (API 30+) for PNG, JPEG and GIF data
// read from the Mixed Bag PAK. Animated formats are decoded as their first frame.
// The encoded buffer may be released after this call.
bool decodeAndroidImageRgba(const std::vector<uint8_t>& encoded,
                   AndroidRgbaImage* output,
                   std::string* error = nullptr);
