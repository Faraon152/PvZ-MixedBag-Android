#include "AndroidResourceManifest.h"
#include <cassert>
#include <iostream>
#include <string>

static void testDefaultsAndLookup() {
    const std::string xml = R"XML(
        <?xml version="1.0"?>
        <!-- Resource defaults apply to following entries in this group. -->
        <Resources>
          <SetDefaults path="images/ui" idprefix="UI_"/>
          <Image id="LOGO" path="logo"/>
          <Sound id="CLICK" path="click.wav"/>
          <Font id="SMALL" path="small.fnt"/>
        </Resources>
        <Resources>
          <SetDefaults path="images\\world"/>
          <Image id="LAWN" path="day.png"/>
        </Resources>
    )XML";
    AndroidResourceManifest manifest;
    std::string error;
    assert(manifest.parse(xml, &error));
    assert(manifest.count(AndroidResourceType::Image) == 2);
    assert(manifest.count(AndroidResourceType::Sound) == 1);
    assert(manifest.count(AndroidResourceType::Font) == 1);
    const auto* logo = manifest.find(AndroidResourceType::Image, "UI_LOGO");
    assert(logo && logo->path == "images\\ui\\logo");
    const auto* click = manifest.find(AndroidResourceType::Sound, "UI_CLICK");
    assert(click && click->path == "images\\ui\\click.wav");
    const auto* font = manifest.find(AndroidResourceType::Font, "UI_SMALL");
    assert(font && font->path == "images\\ui\\small.fnt");
    const auto* lawn = manifest.find(AndroidResourceType::Image, "LAWN");
    assert(lawn && lawn->path == "images\\\\world\\day.png");
}

static void testRejectsInvalidEntriesAndDuplicates() {
    AndroidResourceManifest manifest;
    std::string error;
    assert(!manifest.parse("<Resources><Image id='NO_PATH'/></Resources>", &error));
    assert(!error.empty());
    error.clear();
    assert(!manifest.parse("<Resources><Image id='SAME' path='a'/><Image id='SAME' path='b'/></Resources>", &error));
    assert(error.find("Duplicate") != std::string::npos);
}

static void testUnknownTagsAreIgnored() {
    AndroidResourceManifest manifest;
    std::string error;
    const std::string xml = "<Resources><Group name='ignored'><ImageData id='x' path='y'/></Group><Image id='KNOWN' path='known.png'/></Resources>";
    assert(manifest.parse(xml, &error));
    assert(manifest.records().size() == 1);
    assert(manifest.find(AndroidResourceType::Image, "KNOWN"));
    assert(!manifest.find(AndroidResourceType::Sound, "KNOWN"));
}

int main() {
    testDefaultsAndLookup();
    testRejectsInvalidEntriesAndDuplicates();
    testUnknownTagsAreIgnored();
    std::cout << "Resource manifest unit tests: PASS\n";
}
