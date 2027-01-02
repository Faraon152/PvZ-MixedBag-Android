#include "recomp_fs_reg_shim.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define RECOMP_MAX_FILES     64
#define RECOMP_HANDLE_BASE   0x00001000u
#define RECOMP_REG_BASE      0x80001000u
#define RECOMP_MAX_REG_ITEMS 128
#define RECOMP_PATH_CAP      512
#define RECOMP_VAL_CAP       256

/* Win32 constants */
#define GENERIC_READ_BIT   0x80000000u
#define GENERIC_WRITE_BIT  0x40000000u
#define CREATE_ALWAYS_DISP 2u
#define OPEN_EXISTING_DISP 3u
#define OPEN_ALWAYS_DISP   4u
#define FILE_ATTR_NORMAL   0x00000080u
#define ERROR_SUCCESS_W32  0u
#define ERROR_FILE_NOT_FND 2u
#define REG_SZ_TYPE        1u
#define REG_DWORD_TYPE     4u

typedef struct FileSlot {
    FILE*   fp;
    uint8_t used;
} FileSlot;

typedef struct RegEntry {
    char     name[128];
    uint32_t type;
    uint32_t dword_val;
    char     str_val[RECOMP_VAL_CAP];
    uint8_t  used;
} RegEntry;

static char     g_root_dir[RECOMP_PATH_CAP] = ".";
static FileSlot g_files[RECOMP_MAX_FILES];
static RegEntry g_reg[RECOMP_MAX_REG_ITEMS];

static void read_guest_cstr(const RecompCtx* ctx, uint32_t va, char* out, size_t cap) {
    if (!va || cap == 0) { if (cap) out[0] = '\0'; return; }
    size_t i = 0;
    while (i + 1 < cap) {
        uint8_t ch = recomp_r8(ctx, va + (uint32_t)i);
        if (ch == 0) break;
        out[i++] = (char)ch;
    }
    out[i] = '\0';
}

static void normalize_guest_path(const char* in, char* out, size_t cap) {
    size_t n = 0;
    size_t rlen = strlen(g_root_dir);
    if (rlen > 0 && rlen + 2 < cap) {
        memcpy(out, g_root_dir, rlen);
        n = rlen;
        if (out[n - 1] != '/') out[n++] = '/';
    }
    for (size_t i = 0; in[i] && n + 1 < cap; ++i) {
        char c = in[i];
        if (c == '\\') c = '/';
        /* Skip leading slash after root */
        if (i == 0 && c == '/') continue;
        /* Collapse simple .. traversal attempts */
        if (c == '.' && in[i + 1] == '.' && (in[i + 2] == '/' || in[i + 2] == '\\' || in[i + 2] == '\0')) {
            i += 1;
            continue;
        }
        out[n++] = c;
    }
    out[n] = '\0';
}

void recomp_fs_reg_init(void) {
    memset(g_files, 0, sizeof(g_files));
    memset(g_reg, 0, sizeof(g_reg));
    snprintf(g_root_dir, sizeof(g_root_dir), ".");
}

void recomp_fs_reg_shutdown(void) {
    for (int i = 0; i < RECOMP_MAX_FILES; ++i) {
        if (g_files[i].used && g_files[i].fp) {
            fclose(g_files[i].fp);
        }
        g_files[i].fp = NULL;
        g_files[i].used = 0u;
    }
}

int recomp_fs_set_root(const char* root_dir) {
    if (!root_dir || !root_dir[0]) return -1;
    size_t len = strlen(root_dir);
    if (len >= sizeof(g_root_dir)) return -2;
    memcpy(g_root_dir, root_dir, len + 1);
    return 0;
}

static uint32_t alloc_file_slot(FILE* fp) {
    for (int i = 0; i < RECOMP_MAX_FILES; ++i) {
        if (!g_files[i].used) {
            g_files[i].fp = fp;
            g_files[i].used = 1u;
            return RECOMP_HANDLE_BASE + (uint32_t)i;
        }
    }
    fclose(fp);
    return RECOMP_INVALID_HANDLE;
}

static FILE* lookup_file(uint32_t h) {
    if (h < RECOMP_HANDLE_BASE) return NULL;
    uint32_t idx = h - RECOMP_HANDLE_BASE;
    if (idx >= RECOMP_MAX_FILES || !g_files[idx].used) return NULL;
    return g_files[idx].fp;
}

/* HANDLE CreateFileA(name, access, share, sec, disp, flags, tmpl) -> 7 args */
uint32_t shim_CreateFileA(RecompCtx* ctx) {
    uint32_t name_va = recomp_r32(ctx, ctx->esp + 4u);
    uint32_t access  = recomp_r32(ctx, ctx->esp + 8u);
    uint32_t disp    = recomp_r32(ctx, ctx->esp + 20u);
    ctx->esp += 28u;

    char guest_path[RECOMP_PATH_CAP];
    char host_path[RECOMP_PATH_CAP];
    read_guest_cstr(ctx, name_va, guest_path, sizeof(guest_path));
    normalize_guest_path(guest_path, host_path, sizeof(host_path));

    const char* mode = "rb";
    if (disp == CREATE_ALWAYS_DISP) {
        mode = (access & GENERIC_READ_BIT) ? "w+b" : "wb";
    } else if (disp == OPEN_ALWAYS_DISP) {
        FILE* probe = fopen(host_path, "r+b");
        if (probe) return alloc_file_slot(probe);
        mode = "w+b";
    } else if (disp == OPEN_EXISTING_DISP) {
        mode = (access & GENERIC_WRITE_BIT) ? "r+b" : "rb";
    }

    FILE* fp = fopen(host_path, mode);
    if (!fp) return RECOMP_INVALID_HANDLE;
    return alloc_file_slot(fp);
}

/* BOOL ReadFile(handle, buf, nbytes, out_read, overlapped) -> 5 args */
uint32_t shim_ReadFile(RecompCtx* ctx) {
    uint32_t h        = recomp_r32(ctx, ctx->esp + 4u);
    uint32_t buf_va   = recomp_r32(ctx, ctx->esp + 8u);
    uint32_t nbytes   = recomp_r32(ctx, ctx->esp + 12u);
    uint32_t read_va  = recomp_r32(ctx, ctx->esp + 16u);
    ctx->esp += 20u;

    FILE* fp = lookup_file(h);
    if (!fp) return 0u;
    if (nbytes == 0u) {
        if (read_va) recomp_w32(ctx, read_va, 0u);
        return 1u;
    }
    uint8_t* tmp = (uint8_t*)malloc(nbytes);
    if (!tmp) return 0u;
    size_t got = fread(tmp, 1, nbytes, fp);
    if (got > 0u) (void)recomp_map_buffer(ctx, buf_va, tmp, got);
    free(tmp);
    if (read_va) recomp_w32(ctx, read_va, (uint32_t)got);
    return 1u;
}

/* BOOL WriteFile(handle, buf, nbytes, out_written, overlapped) -> 5 args */
uint32_t shim_WriteFile(RecompCtx* ctx) {
    uint32_t h        = recomp_r32(ctx, ctx->esp + 4u);
    uint32_t buf_va   = recomp_r32(ctx, ctx->esp + 8u);
    uint32_t nbytes   = recomp_r32(ctx, ctx->esp + 12u);
    uint32_t writ_va  = recomp_r32(ctx, ctx->esp + 16u);
    ctx->esp += 20u;

    FILE* fp = lookup_file(h);
    if (!fp) return 0u;
    uint8_t* tmp = (uint8_t*)malloc(nbytes ? nbytes : 1u);
    if (!tmp) return 0u;
    for (uint32_t i = 0; i < nbytes; ++i) tmp[i] = recomp_r8(ctx, buf_va + i);
    size_t put = nbytes ? fwrite(tmp, 1, nbytes, fp) : 0u;
    free(tmp);
    if (writ_va) recomp_w32(ctx, writ_va, (uint32_t)put);
    return 1u;
}

/* DWORD SetFilePointer(handle, dist, dist_hi, method) -> 4 args */
uint32_t shim_SetFilePointer(RecompCtx* ctx) {
    uint32_t h      = recomp_r32(ctx, ctx->esp + 4u);
    int32_t  dist   = (int32_t)recomp_r32(ctx, ctx->esp + 8u);
    uint32_t method = recomp_r32(ctx, ctx->esp + 16u);
    ctx->esp += 16u;

    FILE* fp = lookup_file(h);
    if (!fp) return RECOMP_INVALID_HANDLE;
    int origin = SEEK_SET;
    if (method == 1u) origin = SEEK_CUR;
    else if (method == 2u) origin = SEEK_END;
    if (fseek(fp, (long)dist, origin) != 0) return RECOMP_INVALID_HANDLE;
    long pos = ftell(fp);
    return pos >= 0 ? (uint32_t)pos : RECOMP_INVALID_HANDLE;
}

/* DWORD GetFileSize(handle, out_hi) -> 2 args */
uint32_t shim_GetFileSize(RecompCtx* ctx) {
    uint32_t h     = recomp_r32(ctx, ctx->esp + 4u);
    uint32_t hi_va = recomp_r32(ctx, ctx->esp + 8u);
    ctx->esp += 8u;

    FILE* fp = lookup_file(h);
    if (!fp) return RECOMP_INVALID_HANDLE;
    long cur = ftell(fp);
    if (cur < 0 || fseek(fp, 0, SEEK_END) != 0) return RECOMP_INVALID_HANDLE;
    long end = ftell(fp);
    (void)fseek(fp, cur, SEEK_SET);
    if (hi_va) recomp_w32(ctx, hi_va, 0u);
    return end >= 0 ? (uint32_t)end : RECOMP_INVALID_HANDLE;
}

/* BOOL CloseHandle(handle) -> 1 arg */
uint32_t shim_CloseHandle(RecompCtx* ctx) {
    uint32_t h = recomp_r32(ctx, ctx->esp + 4u);
    ctx->esp += 4u;

    if (h < RECOMP_HANDLE_BASE) return 0u;
    uint32_t idx = h - RECOMP_HANDLE_BASE;
    if (idx >= RECOMP_MAX_FILES || !g_files[idx].used) return 0u;
    if (g_files[idx].fp) fclose(g_files[idx].fp);
    g_files[idx].fp = NULL;
    g_files[idx].used = 0u;
    return 1u;
}

/* DWORD GetFileAttributesA(name) -> 1 arg */
uint32_t shim_GetFileAttributesA(RecompCtx* ctx) {
    uint32_t name_va = recomp_r32(ctx, ctx->esp + 4u);
    ctx->esp += 4u;

    char guest_path[RECOMP_PATH_CAP];
    char host_path[RECOMP_PATH_CAP];
    read_guest_cstr(ctx, name_va, guest_path, sizeof(guest_path));
    normalize_guest_path(guest_path, host_path, sizeof(host_path));

    FILE* fp = fopen(host_path, "rb");
    if (!fp) return RECOMP_INVALID_ATTRS;
    fclose(fp);
    return FILE_ATTR_NORMAL;
}

/* --- INI-backed ADVAPI32 Registry --- */

static RegEntry* find_reg(const char* name, int create) {
    for (int i = 0; i < RECOMP_MAX_REG_ITEMS; ++i) {
        if (g_reg[i].used && strcmp(g_reg[i].name, name) == 0) return &g_reg[i];
    }
    if (!create) return NULL;
    for (int i = 0; i < RECOMP_MAX_REG_ITEMS; ++i) {
        if (!g_reg[i].used) {
            memset(&g_reg[i], 0, sizeof(g_reg[i]));
            snprintf(g_reg[i].name, sizeof(g_reg[i].name), "%s", name);
            g_reg[i].used = 1u;
            return &g_reg[i];
        }
    }
    return NULL;
}

int recomp_reg_save(const char* ini_path) {
    if (!ini_path) return -1;
    FILE* fp = fopen(ini_path, "w");
    if (!fp) return -2;
    for (int i = 0; i < RECOMP_MAX_REG_ITEMS; ++i) {
        if (!g_reg[i].used) continue;
        if (g_reg[i].type == REG_DWORD_TYPE) {
            fprintf(fp, "D:%s=%u\n", g_reg[i].name, g_reg[i].dword_val);
        } else {
            fprintf(fp, "S:%s=%s\n", g_reg[i].name, g_reg[i].str_val);
        }
    }
    fclose(fp);
    return 0;
}

int recomp_reg_load(const char* ini_path) {
    if (!ini_path) return -1;
    FILE* fp = fopen(ini_path, "r");
    if (!fp) return -2;
    char line[512];
    while (fgets(line, sizeof(line), fp)) {
        size_t len = strlen(line);
        while (len > 0 && (line[len - 1] == '\n' || line[len - 1] == '\r')) line[--len] = '\0';
        if (len < 4 || line[1] != ':') continue;
        char kind = line[0];
        char* eq = strchr(line + 2, '=');
        if (!eq) continue;
        *eq = '\0';
        const char* name = line + 2;
        const char* val  = eq + 1;
        RegEntry* e = find_reg(name, 1);
        if (!e) continue;
        if (kind == 'D') {
            e->type = REG_DWORD_TYPE;
            e->dword_val = (uint32_t)strtoul(val, NULL, 10);
        } else {
            e->type = REG_SZ_TYPE;
            snprintf(e->str_val, sizeof(e->str_val), "%s", val);
        }
    }
    fclose(fp);
    return 0;
}

/* LONG RegOpenKeyExA(hKey, subKey, opts, sam, phkResult) -> 5 args */
uint32_t shim_RegOpenKeyExA(RecompCtx* ctx) {
    uint32_t out_va = recomp_r32(ctx, ctx->esp + 20u);
    ctx->esp += 20u;
    if (out_va) recomp_w32(ctx, out_va, RECOMP_REG_BASE);
    return ERROR_SUCCESS_W32;
}

/* LONG RegCreateKeyExA(hKey, subKey, rsv, cls, opts, sam, sec, phkResult, disp) -> 9 args */
uint32_t shim_RegCreateKeyExA(RecompCtx* ctx) {
    uint32_t out_va = recomp_r32(ctx, ctx->esp + 32u);
    uint32_t dsp_va = recomp_r32(ctx, ctx->esp + 36u);
    ctx->esp += 36u;
    if (out_va) recomp_w32(ctx, out_va, RECOMP_REG_BASE);
    if (dsp_va) recomp_w32(ctx, dsp_va, 1u);
    return ERROR_SUCCESS_W32;
}

/* LONG RegSetValueExA(hKey, valName, rsv, type, data, cbData) -> 6 args */
uint32_t shim_RegSetValueExA(RecompCtx* ctx) {
    uint32_t name_va = recomp_r32(ctx, ctx->esp + 8u);
    uint32_t type    = recomp_r32(ctx, ctx->esp + 16u);
    uint32_t data_va = recomp_r32(ctx, ctx->esp + 20u);
    uint32_t cb      = recomp_r32(ctx, ctx->esp + 24u);
    ctx->esp += 24u;

    char name[128];
    read_guest_cstr(ctx, name_va, name, sizeof(name));
    RegEntry* e = find_reg(name, 1);
    if (!e) return ERROR_FILE_NOT_FND;
    e->type = type;
    if (type == REG_DWORD_TYPE && cb >= 4u) {
        e->dword_val = recomp_r32(ctx, data_va);
    } else {
        read_guest_cstr(ctx, data_va, e->str_val, sizeof(e->str_val));
    }
    return ERROR_SUCCESS_W32;
}

/* LONG RegQueryValueExA(hKey, valName, rsv, pType, pData, pcbData) -> 6 args */
uint32_t shim_RegQueryValueExA(RecompCtx* ctx) {
    uint32_t name_va = recomp_r32(ctx, ctx->esp + 8u);
    uint32_t type_va = recomp_r32(ctx, ctx->esp + 16u);
    uint32_t data_va = recomp_r32(ctx, ctx->esp + 20u);
    uint32_t cb_va   = recomp_r32(ctx, ctx->esp + 24u);
    ctx->esp += 24u;

    char name[128];
    read_guest_cstr(ctx, name_va, name, sizeof(name));
    RegEntry* e = find_reg(name, 0);
    if (!e) return ERROR_FILE_NOT_FND;
    if (type_va) recomp_w32(ctx, type_va, e->type);

    if (e->type == REG_DWORD_TYPE) {
        if (cb_va) recomp_w32(ctx, cb_va, 4u);
        if (data_va) recomp_w32(ctx, data_va, e->dword_val);
    } else {
        uint32_t slen = (uint32_t)strlen(e->str_val) + 1u;
        if (cb_va) recomp_w32(ctx, cb_va, slen);
        if (data_va) (void)recomp_map_buffer(ctx, data_va, e->str_val, slen);
    }
    return ERROR_SUCCESS_W32;
}

/* LONG RegCloseKey(hKey) -> 1 arg */
uint32_t shim_RegCloseKey(RecompCtx* ctx) {
    ctx->esp += 4u;
    return ERROR_SUCCESS_W32;
}

int recomp_bind_fs_reg_shim(uint32_t iat_va, const char* dll, const char* sym) {
    if (!sym) return -1;
    if (strcmp(sym, "CreateFileA") == 0)        return recomp_register_import(iat_va, dll, sym, shim_CreateFileA);
    if (strcmp(sym, "ReadFile") == 0)           return recomp_register_import(iat_va, dll, sym, shim_ReadFile);
    if (strcmp(sym, "WriteFile") == 0)          return recomp_register_import(iat_va, dll, sym, shim_WriteFile);
    if (strcmp(sym, "SetFilePointer") == 0)     return recomp_register_import(iat_va, dll, sym, shim_SetFilePointer);
    if (strcmp(sym, "GetFileSize") == 0)        return recomp_register_import(iat_va, dll, sym, shim_GetFileSize);
    if (strcmp(sym, "CloseHandle") == 0)        return recomp_register_import(iat_va, dll, sym, shim_CloseHandle);
    if (strcmp(sym, "GetFileAttributesA") == 0) return recomp_register_import(iat_va, dll, sym, shim_GetFileAttributesA);
    if (strcmp(sym, "RegOpenKeyExA") == 0)      return recomp_register_import(iat_va, dll, sym, shim_RegOpenKeyExA);
    if (strcmp(sym, "RegCreateKeyExA") == 0)    return recomp_register_import(iat_va, dll, sym, shim_RegCreateKeyExA);
    if (strcmp(sym, "RegQueryValueExA") == 0)   return recomp_register_import(iat_va, dll, sym, shim_RegQueryValueExA);
    if (strcmp(sym, "RegSetValueExA") == 0)     return recomp_register_import(iat_va, dll, sym, shim_RegSetValueExA);
    if (strcmp(sym, "RegCloseKey") == 0)        return recomp_register_import(iat_va, dll, sym, shim_RegCloseKey);
    return -1;
}
