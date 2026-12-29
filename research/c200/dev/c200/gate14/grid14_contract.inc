// SPDX-License-Identifier: GPL-2.0-or-later
// Standalone, compile-only. No main, guest, device, or recorded scene.
#define ZR_XLAB_MAIN10 1
#include "../color/zr_log.cpp"
#include "../record/scene14-check.inc"
#include "zr_grid14.inc"

namespace grid14_check {
constexpr zr_grid14_view exact{6048, 4032, 6048, 4032, 0, 0, 6048, 4032,
                               6048, 4032, ZR_GRID14_SECONDARY};
constexpr auto reject = ZR_GRID14_REJECT;

constexpr bool routes() {
    auto v = exact;
    if (grid14::choose(nullptr) != reject || grid14::choose(&v) != ZR_GRID14_SITES)
        return false;
    v.feed = ZR_GRID14_DECODED; // Eligible only for the last conversion stage.
    if (grid14::choose(&v) != ZR_GRID14_SITES) return false;
    v.feed = ZR_GRID14_UNKNOWN;
    if (grid14::choose(&v) != reject) return false;
    v = exact; v.scene_h = 3402; // Cropped source enlarged before the ISP.
    if (grid14::choose(&v) != reject) return false;
    v = exact; v.scene_w -= 2;
    if (grid14::choose(&v) != reject) return false;
    v = exact; v.input_h = v.height = 3402; // Missing source rows.
    if (grid14::choose(&v) != reject) return false;
    v = exact; v.top = 314; v.height = 3402; // Later vertical crop.
    if (grid14::choose(&v) != reject) return false;
    v = exact; v.left = 4; v.width -= 8;
    if (grid14::choose(&v) != reject) return false;
    v = exact; v.input_w = 6064; v.input_h = 4040; // No measured active window.
    if (grid14::choose(&v) != reject) return false;
    v = exact; v.input_w += 2;
    if (grid14::choose(&v) != reject) return false;
    v = exact; v.input_h += 2;
    if (grid14::choose(&v) != reject) return false;
    v = exact; v.visible_h = 3402;
    if (grid14::choose(&v) != ZR_GRID14_CELLS) return false;
    v.visible_h = 4032; v.visible_w = 5376;
    if (grid14::choose(&v) != ZR_GRID14_CELLS) return false;
    v = {2048, 1152, 2048, 1152, 0, 0, 2048, 1152, 1024, 576, ZR_GRID14_DECODED};
    if (grid14::choose(&v) != ZR_GRID14_CELLS) return false;
    v.top = 2;
    if (grid14::choose(&v) != reject) return false;
    v.top = 0; v.left = UINT32_MAX - 1;
    if (grid14::choose(&v) != reject) return false;
    v.left = 0; v.visible_w = 8194;
    if (grid14::choose(&v) != reject) return false;
    v.visible_w = 8192; v.visible_h = 4322;
    if (grid14::choose(&v) != reject) return false;
    v.visible_h = 0;
    if (grid14::choose(&v) != reject) return false;
    v.visible_h = 576; v.width = 1023;
    if (grid14::choose(&v) != reject) return false;
    v.width = 1024; v.height = 0;
    return grid14::choose(&v) == reject;
}

constexpr bool ramp() {
    uint16_t raw[36]{}, y[12]{}, uv[6]{}, old[12]{}, old_uv[6]{};
    for (unsigned i = 0; i < 36; ++i)
        raw[i] = static_cast<uint16_t>((i % 6) * 8 + (i / 6) * 24);
    constexpr unsigned cols[] = {0, 0, 2, 2, 4, 4};
    if (!scene_pair(raw + 12, raw + 12, 6, cols, 6, old, old_uv) ||
        !grid14::pair(raw, 36, 6, 6, 2, y, 12, uv, 6)) return false;
    // Interior linear samples 64, 72, 88, 96. Expected toe values are
    // rounded from 95 + 76.2102946929 * raw / (0.01125 * 16383).
    return old[2] == old[3] && old[3] == old[8] && old[8] == old[9] &&
           y[2] == 121 && y[3] == 125 && y[8] == 131 && y[9] == 135 &&
           uv[2] == 512 && uv[3] == 512;
}

constexpr bool patch(uint16_t r, uint16_t g, uint16_t b, unsigned code, unsigned cb, unsigned cr) {
    const uint16_t raw[] = {r, g, g, b};
    uint16_t y[4]{}, uv[2]{};
    return grid14::pair(raw, 4, 2, 2, 0, y, 4, uv, 2) && y[0] == code && y[1] == code &&
           y[2] == code && y[3] == code && uv[0] == cb && uv[1] == cr;
}
constexpr bool neutrals() {
    for (unsigned i = 0; i < 512; ++i) {
        const auto level = chart14[i];
        if (!patch(level, level, level, 96 + i, 512, 512)) return false;
    }
    return patch(0, 0, 0, 95, 512, 512) && patch(16383, 16383, 16383, 610, 512, 512);
}

constexpr bool bounds() {
    uint16_t raw[16]{}, y[8]{}, uv[4]{};
    for (unsigned i = 0; i < 16; ++i) {
        raw[i] = 16384;
        if (grid14::pair(raw, 16, 4, 4, i < 8 ? 0 : 2, y, 8, uv, 4)) return false;
        raw[i] = 0;
    }
    raw[8] = UINT16_MAX; // lower neighbour of the pair, not one of its rows
    if (grid14::pair(raw, 16, 4, 4, 0, y, 8, uv, 4)) return false;
    raw[8] = 0;
    using grid14::pair;
    return !pair(nullptr, 16, 4, 4, 0, y, 8, uv, 4) &&
           !pair(raw, 16, 4, 4, 0, nullptr, 8, uv, 4) &&
           !pair(raw, 16, 4, 4, 0, y, 8, nullptr, 4) &&
           !pair(raw, 15, 4, 4, 0, y, 8, uv, 4) &&
           !pair(raw, 16, 4, 4, 0, y, 7, uv, 4) &&
           !pair(raw, 16, 4, 4, 0, y, 8, uv, 3) &&
           !pair(raw, 16, 4, 4, 1, y, 8, uv, 4) &&
           !pair(raw, 16, 4, 4, 4, y, 8, uv, 4) &&
           !pair(raw, 16, 4, 4, UINT32_MAX - 1, y, 8, uv, 4) &&
           !pair(raw, 16, 4, 3, 0, y, 8, uv, 4) &&
           !pair(raw, 16, 3, 4, 0, y, 8, uv, 4) &&
           !pair(raw, 16, 0, 4, 0, y, 8, uv, 4) &&
           !pair(raw, SIZE_MAX, 8194, 2, 0, y, SIZE_MAX, uv, SIZE_MAX) &&
           !pair(raw, SIZE_MAX, 2, 4322, 0, y, 8, uv, 4);
}

// Independent scalar reference. Select same-channel neighbours at the
// shortest Manhattan distance, using reflection at the outer boundary.
// This implementation has no stencil indices or four Bayer phase formulas.
constexpr unsigned reflect(int i, unsigned limit) {
    if (i < 0) return 1;
    return static_cast<unsigned>(i) < limit ? static_cast<unsigned>(i) : limit - 2;
}
constexpr int32_t nearest_component(const uint16_t *p, unsigned w, unsigned h,
                                    unsigned x, unsigned y, unsigned channel_id) {
    unsigned best = 3, total = 0, n = 0;
    for (int dy = -1; dy <= 1; ++dy) {
        for (int dx = -1; dx <= 1; ++dx) {
            const unsigned u = reflect(static_cast<int>(x) + dx, w);
            const unsigned v = reflect(static_cast<int>(y) + dy, h);
            if ((u % 2) + (v % 2) != channel_id) continue;
            const unsigned distance = (dx ? 1U : 0U) + (dy ? 1U : 0U);
            if (distance > best) continue;
            if (distance < best) {
                best = distance;
                total = 0;
                n = 0;
            }
            total += p[v * w + u];
            ++n;
        }
    }
    return static_cast<int32_t>((uint64_t{total} * 1048576 + n * 16383 / 2) / (n * 16383));
}
constexpr bool dimensions(unsigned w, unsigned h) {
    uint16_t p[12 * 12]{};
    for (unsigned i = 0; i < w * h; ++i)
        p[i] = static_cast<uint16_t>((i * 179 + i * i * 353 + 17 * w + h) % 16384);
    // Each worker sees the entire scene, not a reflected boundary between pairs.
    for (unsigned row = 0; row < h; row += 2) {
        uint16_t y[26]{}, uv[14]{};
        y[0] = y[2 * w + 1] = uv[0] = uv[w + 1] = 0xbeef;
        if (!grid14::pair(p, w * h, w, h, row, y + 1, 2 * w, uv + 1, w) ||
            y[0] != 0xbeef || y[2 * w + 1] != 0xbeef ||
            uv[0] != 0xbeef || uv[w + 1] != 0xbeef) return false;
        for (unsigned x = 0; x < w; x += 2) {
            grid14::stencil s{};
            if (!grid14::read_block(p, w, h, x, row, s)) return false;
            zr_rgb10 rgb[4]{};
            for (unsigned k = 0; k < 4; ++k) {
                const auto actual = grid14::interpolate(s, k);
                const unsigned u = x + k % 2, v = row + k / 2;
                const zr_linear_rgb expected{nearest_component(p, w, h, u, v, 0),
                                             nearest_component(p, w, h, u, v, 1),
                                             nearest_component(p, w, h, u, v, 2)};
                if (actual.r != expected.r || actual.g != expected.g || actual.b != expected.b)
                    return false;
                rgb[k] = convert(expected, scene.rows);
            }
            const auto q = subsample(rgb);
            for (unsigned k = 0; k < 4; ++k)
                if (q.y[k] != y[1 + x + k % 2 + w * (k / 2)]) return false;
            if (q.cb != uv[1 + x] || q.cr != uv[2 + x]) return false;
        }
    }
    return true;
}
constexpr bool widths(unsigned h) {
    for (unsigned w = 2; w <= 12; w += 2)
        if (!dimensions(w, h)) return false;
    return true;
}
static_assert(routes());
static_assert(bounds());
static_assert(ramp());
static_assert(neutrals());
static_assert(patch(16383, 0, 0, 384, 446, 624));
static_assert(patch(0, 16383, 0, 540, 430, 461));
static_assert(patch(0, 0, 16383, 406, 611, 479));
static_assert(patch(0, 16383, 16383, 577, 527, 459));
static_assert(patch(16383, 0, 16383, 489, 569, 567));
static_assert(patch(16383, 16383, 0, 580, 422, 524));
static_assert(widths(2));
static_assert(widths(4));
static_assert(widths(6));
static_assert(widths(8));
static_assert(widths(10));
static_assert(widths(12));
} // namespace grid14_check
