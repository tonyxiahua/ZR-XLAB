// SPDX-License-Identifier: GPL-2.0-or-later
// Optional adapter built in the same translation unit as the fixed-point
// encoder. Linear scene RGB uses its own primary basis, never the RWG one.
#include "nikon-xlab-main10.h"

namespace {

struct scene_matrix {
    int32_t rows[3][3];
};

// OpenColorIO Studio 5.0.0, Linear Rec.709 (sRGB) to ACES2065-1.
constexpr scene_matrix scene_to_cine() {
    constexpr double to_ap0[3][3] = {
        {0.439632981919492, 0.382988698151553, 0.177378319928956},
        {0.0897764429588422, 0.813439428748978, 0.0967841282921771},
        {0.0175411703831728, 0.111546553302387, 0.870912276314442}};
    scene_matrix m{};
    make_matrix(m.rows, to_ap0);
    return m;
}

constexpr auto scene = scene_to_cine();
constexpr unsigned white14 = 16383;

constexpr int32_t linear14(unsigned sum, unsigned count) {
    const unsigned scale = count * white14;
    return static_cast<int32_t>((int64_t{ZR_LINEAR_ONE} * sum + scale / 2) / scale);
}

constexpr bool scene_cell(const uint16_t *row, unsigned pitch, unsigned x, zr_rgb10 &out) {
    if ((x & 1U) || x >= pitch - 1)
        return false;
    const unsigned r = row[x], g0 = row[x + 1], g1 = row[pitch + x], b = row[pitch + x + 1];
    if ((r | g0 | g1 | b) > white14)
        return false;
    // Average the two greens in linear light before quantizing or applying the toe.
    out = convert({linear14(r, 1), linear14(g0 + g1, 2), linear14(b, 1)}, scene.rows);
    return true;
}

constexpr bool scene_pair(const uint16_t *top, const uint16_t *bottom, unsigned pitch,
                          const unsigned *sx, unsigned w, uint16_t *y, uint16_t *uv) {
    if (!top || !bottom || !sx || !y || !uv || !w || w > 8192 || pitch < 2 ||
        pitch > 16384 || ((w | pitch) & 1U))
        return false;
    for (unsigned x = 0; x < w; x += 2) {
        zr_rgb10 rgb[4]{};
        if (!scene_cell(top, pitch, sx[x], rgb[0]) ||
            !scene_cell(top, pitch, sx[x + 1], rgb[1]) ||
            !scene_cell(bottom, pitch, sx[x], rgb[2]) ||
            !scene_cell(bottom, pitch, sx[x + 1], rgb[3]))
            return false;
        const auto b = subsample(rgb);
        y[x] = b.y[0];
        y[x + 1] = b.y[1];
        y[w + x] = b.y[2];
        y[w + x + 1] = b.y[3];
        uv[x] = b.cb;
        uv[x + 1] = b.cr;
    }
    return true;
}

// These checks are evaluated by the compiler, without a guest or test binary.
constexpr bool scene_layout_ok() {
    constexpr uint16_t hi = 16383;
    constexpr uint16_t upper[] = {hi, 0, 0, hi, 0, 0, hi, 0}; // red, green
    constexpr uint16_t lower[] = {0, 0, hi, hi, 0, hi, hi, hi}; // blue, white
    constexpr unsigned map[] = {0, 2, 2, 0};
    uint16_t y[8]{}, uv[4]{};
    if (!scene_pair(upper, lower, 4, map, 4, y, uv) || y[0] != 384 || y[1] != 540 ||
        y[2] != 540 || y[3] != 384 || y[4] != 406 || y[5] != 610 || y[6] != 610 ||
        y[7] != 406 || uv[0] != 500 || uv[1] != 519 || uv[2] != 500 || uv[3] != 519)
        return false;
    constexpr uint16_t grey[] = {0, 0, 2949, 2949, 0, 0, 2949, 2949};
    constexpr uint16_t near[] = {14745, 14745, 3, 3, 14745, 14745, 3, 3};
    return scene_pair(grey, near, 4, map, 2, y, uv) && y[0] == 95 && y[1] == 420 &&
           y[2] == 598 && y[3] == 96 && uv[0] == 512 && uv[1] == 512;
}

constexpr bool scene_rejects_bad_input() {
    constexpr uint16_t good[] = {0, 0, 0, 0};
    constexpr uint16_t bad[] = {0, 0, 0, 16384};
    constexpr unsigned col[] = {0, 0}, odd[] = {0, 1}, over[] = {0, UINT32_MAX - 1};
    uint16_t y[4]{}, uv[2]{};
    return !scene_pair(nullptr, good, 2, col, 2, y, uv) &&
           !scene_pair(good, bad, 2, col, 2, y, uv) &&
           !scene_pair(good, good, 2, odd, 2, y, uv) &&
           !scene_pair(good, good, 2, over, 2, y, uv) &&
           !scene_pair(good, good, 2, col, 1, y, uv) &&
           !scene_pair(good, good, 3, col, 2, y, uv) &&
           !scene_pair(good, good, 2, col, 2, y, nullptr);
}

constexpr bool scene_precision_ok() {
    // 14-bit scene levels 2 and 4 differ even though both would collapse
    // into the same cell in a linear eight-bit intermediate.
    constexpr uint16_t low[] = {2, 2, 4, 4, 2, 2, 4, 4};
    constexpr uint16_t high[] = {6, 6, 8, 8, 6, 6, 8, 8};
    constexpr unsigned cols[] = {0, 2};
    uint16_t y[4]{}, uv[2]{};
    return scene_pair(low, high, 4, cols, 2, y, uv) && y[0] == 96 && y[1] == 97 &&
           y[2] == 97 && y[3] == 98 && uv[0] == 512 && uv[1] == 512;
}

static_assert(scene_layout_ok());
static_assert(scene_rejects_bad_input());
static_assert(scene_precision_ok());
static_assert(linear14(white14, 1) == ZR_LINEAR_ONE && linear14(white14, 2) == ZR_LINEAR_ONE / 2);

} // namespace

extern "C" bool zr_xlab_slog3_pair(const uint16_t *top, const uint16_t *bottom,
                                    unsigned pitch, const unsigned *sx, unsigned width,
                                    uint16_t *y, uint16_t *uv) {
    return scene_pair(top, bottom, pitch, sx, width, y, uv);
}
