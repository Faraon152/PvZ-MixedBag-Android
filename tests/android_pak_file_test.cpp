#include "AndroidPakFile.h"
#include <cassert>
#include <cstdio>
#include <cstdint>
#include <vector>

int main() {
    AndroidPakFile file;
    assert(!file.isOpen());
    assert(file.openBytes({10, 20, 30, 40, 50}));
    assert(file.isOpen());
    assert(file.size() == 5);
    assert(file.tell() == 0);

    uint8_t first[2]{};
    assert(file.read(first, sizeof(first)) == 2);
    assert(first[0] == 10 && first[1] == 20);
    assert(file.tell() == 2);

    assert(file.seek(-1, SEEK_CUR));
    assert(file.getc() == 20);
    assert(file.seek(-1, SEEK_END));
    assert(file.getc() == 50);
    assert(file.eof());
    assert(file.getc() == EOF);

    assert(!file.seek(1, SEEK_END));
    assert(!file.seek(-6, SEEK_END));
    assert(file.seek(0, SEEK_SET));
    uint8_t items[4]{};
    assert(file.readItems(items, 2, 2) == 2);
    assert(items[0] == 10 && items[1] == 20 && items[2] == 30 && items[3] == 40);
    assert(file.readItems(items, 2, 2) == 0);

    file.close();
    assert(!file.isOpen());

    // Text helpers follow the original PvZ PAK stream behavior (CR is skipped).
    assert(file.openBytes({'A', '\r', '\n', 'B', '\n'}));
    char line[8]{};
    assert(file.gets(line, sizeof(line)) == line);
    assert(line[0] == 'A' && line[1] == '\n' && line[2] == '\0');
    assert(file.getc() == 'B');
    assert(file.ungetc('B') == 'B');
    assert(file.getc() == 'B');
    assert(file.gets(line, sizeof(line)) == line);
    assert(line[0] == '\n' && line[1] == '\0');
    assert(file.gets(line, sizeof(line)) == nullptr);

    file.close();
    assert(!file.isOpen());
    assert(file.tell() == -1);
    return 0;
}
