#pragma once
#include <stddef.h>
#include <sys/types.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct AAssetManager AAssetManager;
typedef struct AAsset AAsset;
enum { AASSET_MODE_UNKNOWN = 0, AASSET_MODE_RANDOM = 1 };
AAsset* AAssetManager_open(AAssetManager* manager, const char* filename, int mode);
void AAsset_close(AAsset* asset);
int AAsset_read(AAsset* asset, void* buffer, size_t count);
off64_t AAsset_seek64(AAsset* asset, off64_t offset, int whence);
off64_t AAsset_getLength64(AAsset* asset);

#ifdef __cplusplus
}
#endif
