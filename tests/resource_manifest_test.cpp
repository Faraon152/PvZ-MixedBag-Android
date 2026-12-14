#include "AndroidResourceManifest.h"
#include <cassert>
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>

int main(int argc, char** argv) {
    if (argc != 2) {
        std::cerr << "Usage: resource_manifest_test resources.xml\n";
        return 2;
    }
    std::ifstream input(argv[1], std::ios::binary);
    if (!input) { std::cerr << "Cannot open resources.xml\n"; return 2; }
    const std::string xml((std::istreambuf_iterator<char>(input)), {});
    AndroidResourceManifest manifest;
    std::string error;
    if (!manifest.parse(xml, &error)) {
        std::cerr << "Manifest parse failed: " << error << "\n";
        return 1;
    }
    const size_t images = manifest.count(AndroidResourceType::Image);
    const size_t sounds = manifest.count(AndroidResourceType::Sound);
    const size_t fonts = manifest.count(AndroidResourceType::Font);
    const auto* logo = manifest.find(AndroidResourceType::Image, "IMAGE_PVZ_LOGO");
    const auto* background = manifest.find(AndroidResourceType::Image,
                                            "IMAGE_QUICKPLAY_BACKGROUND");
    if (!logo || logo->path != "images\\PvZ_Logo" || !background ||
        background->path != "images\\quickplay\\quickplay_main_bg") {
        std::cerr << "Expected image resource ID lookup failed\n";
        return 1;
    }
    if (images != 741 || sounds != 176 || fonts != 21) {
        std::cerr << "Unexpected resource counts: images=" << images
                  << " sounds=" << sounds << " fonts=" << fonts << "\n";
        return 1;
    }
    std::cout << "Resource manifest test: PASS (" << images << " images, "
              << sounds << " sounds, " << fonts << " fonts)\n";
}
