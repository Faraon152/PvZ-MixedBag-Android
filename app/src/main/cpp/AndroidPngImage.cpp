#include "AndroidPngImage.h"

#include <android/bitmap.h>
#include <android/imagedecoder.h>

#include <algorithm>
#include <limits>
#include <utility>

bool decodeAndroidImageRgba(const std::vector<uint8_t>& encoded,
                   AndroidRgbaImage* output,
                   std::string* error) {
    auto fail = [&](const char* message) {
        if (error) *error = message;
        if (output) *output = {};
        return false;
    };
    if (!output) return fail("output image pointer is null");
    *output = {};
    if (encoded.empty()) return fail("encoded image is empty");

    AImageDecoder* decoder = nullptr;
    const int createResult =
        AImageDecoder_createFromBuffer(encoded.data(), encoded.size(), &decoder);
    if (createResult != ANDROID_IMAGE_DECODER_SUCCESS || !decoder) {
        if (error) *error = "AImageDecoder_createFromBuffer failed (result " +
                            std::to_string(static_cast<int>(createResult)) + ")";
        return false;
    }

    const AImageDecoderHeaderInfo* header = AImageDecoder_getHeaderInfo(decoder);
    const int32_t width = AImageDecoderHeaderInfo_getWidth(header);
    const int32_t height = AImageDecoderHeaderInfo_getHeight(header);
    constexpr int32_t kMaxDimension = 16384;
    constexpr uint64_t kMaxPixels = 64ull * 1024ull * 1024ull;
    const uint64_t pixelCount = width > 0 && height > 0
        ? static_cast<uint64_t>(width) * static_cast<uint64_t>(height) : 0;
    if (width <= 0 || height <= 0 || width > kMaxDimension ||
        height > kMaxDimension || pixelCount > kMaxPixels ||
        pixelCount > (std::numeric_limits<size_t>::max() / 4u)) {
        AImageDecoder_delete(decoder);
        return fail("invalid or oversized image dimensions");
    }

    const int formatResult = AImageDecoder_setAndroidBitmapFormat(
        decoder, ANDROID_BITMAP_FORMAT_RGBA_8888);
    if (formatResult != ANDROID_IMAGE_DECODER_SUCCESS) {
        AImageDecoder_delete(decoder);
        if (error) *error = "AImageDecoder_setAndroidBitmapFormat failed (result " +
                            std::to_string(formatResult) + ")";
        return false;
    }
    const size_t stride = AImageDecoder_getMinimumStride(decoder);
    const size_t rowBytes = static_cast<size_t>(width) * 4u;
    if (stride < rowBytes || static_cast<size_t>(height) >
                                  std::numeric_limits<size_t>::max() / stride) {
        AImageDecoder_delete(decoder);
        return fail("invalid image decoder stride");
    }

    std::vector<uint8_t> decoded(stride * static_cast<size_t>(height));
    const int decodeResult =
        AImageDecoder_decodeImage(decoder, decoded.data(), stride, decoded.size());
    AImageDecoder_delete(decoder);
    if (decodeResult != ANDROID_IMAGE_DECODER_SUCCESS) {
        if (error) *error = "AImageDecoder_decodeImage failed (result " +
                            std::to_string(static_cast<int>(decodeResult)) + ")";
        return false;
    }

    output->width = static_cast<uint32_t>(width);
    output->height = static_cast<uint32_t>(height);
    output->pixels.resize(rowBytes * static_cast<size_t>(height));
    for (int32_t y = 0; y < height; ++y) {
        const uint8_t* source = decoded.data() + static_cast<size_t>(y) * stride;
        uint8_t* destination = output->pixels.data() + static_cast<size_t>(y) * rowBytes;
        std::copy(source, source + rowBytes, destination);
    }
    return true;
}
