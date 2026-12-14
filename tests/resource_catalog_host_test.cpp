#include "AndroidPakArchive.h"
#include "AndroidResourceCatalog.h"
#include <cassert>
#include <iostream>
#include <string>

struct AAssetManager {};

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    AAssetManager manager{};
    AndroidPakArchive pak;
    std::string error;
    assert(pak.open(&manager, argv[1], &error));

    AndroidResourceCatalog catalog;
    assert(catalog.load(pak, &error));
    assert(catalog.isLoaded());
    assert(catalog.manifest().count(AndroidResourceType::Image) == 741);
    assert(catalog.manifest().count(AndroidResourceType::Sound) == 176);
    assert(catalog.manifest().count(AndroidResourceType::Font) == 21);

    std::string path;
    if (!catalog.resolveImagePath(pak, "IMAGE_QUICKPLAY_BACKGROUND", &path, &error)) { std::cerr << "resolve failed: " << error << "\n"; return 3; }
    assert(path == "images\\quickplay\\quickplay_main_bg.png");
    assert(catalog.resolveImagePath(pak, "IMAGE_PVZ_LOGO", &path, &error));
    assert(path == "images\\PvZ_Logo.jpg");

    error.clear();
    assert(!catalog.resolveImagePath(pak, "IMAGE_ID_THAT_DOES_NOT_EXIST", &path, &error));
    assert(!error.empty());
    assert(path.empty());

    std::cout << "Resource catalog integration test: PASS (manifest + PAK path resolution)\n";
    return 0;
}
