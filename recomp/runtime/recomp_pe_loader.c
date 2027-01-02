#include "recomp_pe_loader.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint16_t rd_u16(const uint8_t* p) {
    uint16_t v;
    memcpy(&v, p, 2);
    return v;
}

static uint32_t rd_u32(const uint8_t* p) {
    uint32_t v;
    memcpy(&v, p, 4);
    return v;
}

int recomp_load_pe32_memory(RecompCtx* ctx, const uint8_t* data, size_t size, RecompPeInfo* out_info) {
    if (!ctx || !ctx->mem || !data || size < 0x100u) return -1;
    if (data[0] != 'M' || data[1] != 'Z') return -2;

    uint32_t pe_off = rd_u32(data + 0x3Cu);
    if ((size_t)pe_off + 24u > size) return -3;
    if (memcmp(data + pe_off, "PE\0\0", 4) != 0) return -4;

    uint16_t num_sections = rd_u16(data + pe_off + 6u);
    uint16_t opt_size = rd_u16(data + pe_off + 20u);
    size_t opt_off = (size_t)pe_off + 24u;
    if (opt_off + opt_size > size || opt_size < 96u) return -5;
    if (rd_u16(data + opt_off) != 0x010Bu) return -6; /* PE32 only */

    uint32_t entry_rva = rd_u32(data + opt_off + 16u);
    uint32_t image_base = rd_u32(data + opt_off + 28u);
    uint32_t size_of_image = rd_u32(data + opt_off + 56u);
    uint32_t size_of_headers = rd_u32(data + opt_off + 60u);

    if (image_base != ctx->mem_base) return -7;
    if (size_of_image > ctx->mem_size) return -8;

    size_t hdr_copy = size_of_headers < size ? size_of_headers : size;
    if (recomp_map_buffer(ctx, image_base, data, hdr_copy) != 0) return -9;

    size_t sec_off = opt_off + opt_size;
    for (uint16_t i = 0; i < num_sections; ++i) {
        size_t s = sec_off + (size_t)i * 40u;
        if (s + 40u > size) return -10;
        uint32_t sec_rva = rd_u32(data + s + 12u);
        uint32_t raw_size = rd_u32(data + s + 16u);
        uint32_t raw_off = rd_u32(data + s + 20u);
        if (raw_size == 0u) continue;
        if ((size_t)raw_off + raw_size > size) return -11;
        if (recomp_map_buffer(ctx, image_base + sec_rva, data + raw_off, raw_size) != 0) return -12;
    }

    ctx->eip = image_base + entry_rva;
    if (out_info) {
        out_info->image_base = image_base;
        out_info->entry_va = image_base + entry_rva;
        out_info->size_of_image = size_of_image;
        out_info->num_sections = num_sections;
    }
    return 0;
}

int recomp_load_pe32_file(RecompCtx* ctx, const char* path, RecompPeInfo* out_info) {
    if (!path) return -1;
    FILE* f = fopen(path, "rb");
    if (!f) return -2;
    if (fseek(f, 0, SEEK_END) != 0) { fclose(f); return -3; }
    long len = ftell(f);
    if (len <= 0 || fseek(f, 0, SEEK_SET) != 0) { fclose(f); return -4; }
    uint8_t* buf = (uint8_t*)malloc((size_t)len);
    if (!buf) { fclose(f); return -5; }
    size_t got = fread(buf, 1, (size_t)len, f);
    fclose(f);
    if (got != (size_t)len) { free(buf); return -6; }
    int rc = recomp_load_pe32_memory(ctx, buf, (size_t)len, out_info);
    free(buf);
    return rc;
}
