#include "AndroidPakArchive.h"
#include <algorithm>
#include <cassert>
#include <iterator>
#include <iostream>
#include <string>

struct AAssetManager {};

int main(int argc, char** argv) {
    if (argc != 2) {
        std::cerr << "Usage: pak_archive_host_test /path/to/main.pak\n";
        return 2;
    }
    AAssetManager manager{};
    AndroidPakArchive archive;
    std::string error;
    if (!archive.open(&manager, argv[1], &error) || !error.empty()) {
        std::cerr << "PAK OPEN ERROR: " << error << std::endl;
        return 1;
    }
    assert(archive.entryCount() == 3438);
    assert(archive.contains("properties/resources.xml"));

    std::vector<uint8_t> bytes;
    assert(archive.readFile("properties\\resources.xml", &bytes, &error));
    const std::string xml(bytes.begin(), bytes.end());
    assert(xml.find("<?xml") == 0);
    assert(bytes.size() == 64154);

    const uint8_t pngSignature[8] = {0x89, 'P', 'N', 'G', 0x0D, 0x0A, 0x1A, 0x0A};
    struct PngFixture { const char* path; uint32_t width; uint32_t height; };
    const PngFixture fixtures[] = {
        {"images\\quickplay\\quickplay_main_bg.png", 1923, 925},
        {"images\\PvZ_Logo_.png", 700, 281},
    };
    for (const auto& fixture : fixtures) {
        assert(archive.readFile(fixture.path, &bytes, &error));
        assert(bytes.size() >= 24);
        assert(std::equal(std::begin(pngSignature), std::end(pngSignature), bytes.begin()));
        const auto be32 = [&](size_t offset) {
            return (static_cast<uint32_t>(bytes[offset]) << 24) |
                   (static_cast<uint32_t>(bytes[offset + 1]) << 16) |
                   (static_cast<uint32_t>(bytes[offset + 2]) << 8) |
                   static_cast<uint32_t>(bytes[offset + 3]);
        };
        assert(be32(16) == fixture.width);
        assert(be32(20) == fixture.height);
    }

    // Representative JPEG and GIF payloads are present in the real Mixed Bag PAK.
    assert(archive.readFile("images\\titlescreen.jpg", &bytes, &error));
    assert(bytes.size() > 3 && bytes[0] == 0xFF && bytes[1] == 0xD8 && bytes[2] == 0xFF);
    assert(archive.readFile("images\\wavecenter.gif", &bytes, &error));
    assert(bytes.size() > 10 && bytes[0] == 'G' && bytes[1] == 'I' &&
           bytes[2] == 'F' && bytes[3] == '8' &&
           (bytes[4] == '7' || bytes[4] == '9') && bytes[5] == 'a');

    std::cout << "PAK archive test: PASS (" << archive.entryCount()
              << " entries; XML, PNG, JPEG and GIF payloads validated)\n";
    return 0;
}
