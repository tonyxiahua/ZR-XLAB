// SPDX-License-Identifier: GPL-2.0-or-later
// Compile only. No main or camera I/O.
#ifdef ZR_AREA14_EXTENDED
#include "../gate14/grid14_contract.inc"
#else
#define ZR_XLAB_MAIN10 1
#include "../color/zr_log.cpp"
#include "../gate14/zr_grid14.inc"
#endif
#include "zr_area14.inc"

namespace area_checks {
constexpr zr_grid14_view sample{6048, 4032, 6048, 4032, 0, 314, 6048, 3402, 3840, 2160,
                                ZR_GRID14_SECONDARY};
constexpr bool routes() {
    using area14::accepts;
    if (accepts(nullptr)) return false;
    constexpr unsigned sizes[] = {6048, 5376, 3840, 1920};
    unsigned count = 0;
    for (unsigned w : sizes) {
        for (unsigned visible : sizes) {
            zr_grid14_view v{w, w * 9 / 16, w, w * 9 / 16, 0, 0, w, w * 9 / 16,
                             visible, visible * 9 / 16, ZR_GRID14_SECONDARY};
            const auto permitted = visible <= w && visible != 6048;
            if (accepts(&v) != permitted) return false;
            if (permitted) ++count;
        }
    }
    if (count != 9 || !accepts(&sample)) return false;
    for (unsigned i = 0; i < 21; ++i) {
        auto v = sample;
        switch (i) {
        case 0: v.feed = ZR_GRID14_DECODED; break;
        case 1: v.feed = ZR_GRID14_UNKNOWN; break;
        case 2: v.scene_w -= 2; break;
        case 3: v.scene_h -= 2; break;
        case 4: v.scene_w = 16386; break;
        case 5: v.scene_h = 16386; break;
        case 6: ++v.scene_w; break;
        case 7: ++v.scene_h; break;
        case 8: ++v.top; break;
        case 9: v.top = 632; break;
        case 10: v.left = UINT32_MAX - 1; break;
        case 11: v.height -= 2; break;
        case 12: v.width -= 2; break;
        case 13: v.visible_w += 2; break;
        case 14: v.visible_h -= 2; break;
        case 15: v.visible_w = 6048; v.visible_h = 4032; break;
        case 16: v.top = 0; v.height = v.visible_h = 4032; v.visible_w = 6048; break;
        case 17: v = {2048, 1152, 2048, 1152, 64, 36, 1920, 1080, 1920, 1080,
                      ZR_GRID14_SECONDARY}; break;
        case 18: v.visible_w = 0; break;
        case 19: v.width = 0; break;
        case 20: v = {5376, 3024, 5376, 3024, 0, 0, 1920, 1080, 3840, 2160,
                      ZR_GRID14_SECONDARY}; break;
        default: return false;
        }
        if (accepts(&v)) return false;
    }
    return true;
}
static_assert(routes());

constexpr bool widths() {
    constexpr unsigned pairs[][4] = {{6048, 5376, 9, 8}, {6048, 3840, 63, 40},
        {6048, 1920, 63, 20}, {5376, 5376, 1, 1}, {5376, 3840, 7, 5},
        {5376, 1920, 14, 5}, {3840, 3840, 1, 1}, {3840, 1920, 2, 1}, {1920, 1920, 1, 1}};
    for (const auto &p : pairs) {
        const auto x = area14::reduced(p[0], p[1]);
        const auto y = area14::reduced(p[0] * 9 / 16, p[1] * 9 / 16);
        if (!area14::allowed(x) || x.source != p[2] || x.output != p[3] ||
            x.source != y.source || x.output != y.output) return false;
        for (unsigned i = 0; i < x.source; ++i) {
            const auto a = area14::split(i, x);
            if (a.first + a.second != x.output ||
                a.index * x.source > i * x.output || (a.index + 1) * x.source <= i * x.output ||
                (a.second && a.first + i * x.output != (a.index + 1) * x.source)) return false;
        }
    }
    return !area14::allowed({64, 63}) && !area14::allowed({4, 5}) && !area14::allowed({1, 0});
}
static_assert(widths());

constexpr bool same_size() {
    // 34 columns cross the 32-site boundary. The two outer rows and four
    // outer columns are forbidden and contain deliberately invalid samples.
    uint16_t pixels[38 * 6]{}, flat[34 * 4]{};
    for (auto &p : pixels) p = 65535;
    for (unsigned i = 0; i < 34 * 4; ++i) {
        flat[i] = static_cast<uint16_t>((i * 977 + i * i * 467) % 16384);
        pixels[(i / 34 + 1) * 38 + 2 + i % 34] = flat[i];
    }
    for (unsigned row = 0; row < 4; row += 2) {
        uint16_t y[69]{}, uv[35]{}, ref[68]{}, chroma[34]{};
        y[68] = uv[34] = 2048;
        if (!area14::render({pixels + 40, 38, 34, 4}, 34, 4, row, y, 68, uv, 34) ||
            !grid14::pair(flat, 136, 34, 4, row, ref, 68, chroma, 34) ||
            y[68] != 2048 || uv[34] != 2048) return false;
        for (unsigned i = 0; i < 68; ++i)
            if (y[i] != ref[i] || (i < 34 && uv[i] != chroma[i])) return false;
    }
    return true;
}
static_assert(same_size());

constexpr bool reject() {
    uint16_t raw[36]{}, y[8]{}, uv[4]{};
    using area14::render;
    constexpr auto n = size_t{sample.input_w} * sample.input_h;
    if (area14::pair(&sample, 0, raw, n - 1, y, 8, uv, 4) ||
        area14::pair(&sample, 0, nullptr, n, y, 8, uv, 4) ||
        render({raw, 5, 6, 6}, 4, 4, 0, y, 8, uv, 4) ||
        render({raw, 6, 6, 6}, 4, 2, 0, y, 8, uv, 4) ||
        render({raw, 6, 6, 6}, 4, 4, 1, y, 8, uv, 4) ||
        render({raw, 6, 6, 6}, 4, 4, 4, y, 8, uv, 4) ||
        render({raw, 6, 6, 6}, 4, 4, 0, y, 7, uv, 4) ||
        render({raw, 6, 6, 6}, 4, 4, 0, y, 8, uv, 3) ||
        render({raw, 6, 6, 6}, 4, 4, 0, nullptr, 8, uv, 4) ||
        render({raw, 6, 6, 6}, 4, 4, 0, y, 8, nullptr, 4) ||
        render({nullptr, 6, 6, 6}, 4, 4, 0, y, 8, uv, 4) ||
        render({raw, 6, 6, 6}, 8, 8, 0, y, 8, uv, 4)) return false;
    raw[35] = 16384;
    return !render({raw, 6, 6, 6}, 4, 4, 2, y, 8, uv, 4);
}
static_assert(reject());

constexpr bool half() {
    // Inside a 4x4 crop, the NW red site is 1. Others are zero. Check
    // the pre-curve footprint by hand, including the reflected borders.
    uint16_t raw[16]{};
    raw[0] = 16383;
    area14::block b{{}, 0, 0, 2};
    if (!area14::accumulate({raw, 4, 4, 4}, {2, 1}, {2, 1}, b)) return false;
    const auto nw = b.cells[0][0].pixel(4);
    return nw.r == 9 * ZR_LINEAR_ONE / 16 && !nw.g && !nw.b &&
           !b.cells[0][1].r && !b.cells[1][0].r && !b.cells[1][1].r;
}
static_assert(half());

#ifdef ZR_AREA14_EXTENDED
// Independent output-centric reference. Use unreduced image dimensions
// instead of splitting input pixels across adjacent bins. RGB comes from
// the previous nearest-same-colour Manhattan search, not the production
// stencil. Reuse only the already checked transfer and chroma arithmetic.
constexpr unsigned overlap(unsigned a, unsigned length, unsigned b, unsigned span) {
    const unsigned lo = a > b ? a : b;
    const unsigned hi = a + length < b + span ? a + length : b + span;
    return hi > lo ? hi - lo : 0U;
}
constexpr zr_linear_rgb box(const uint16_t *raw, unsigned in, unsigned out,
                             unsigned x, unsigned y) {
    uint64_t total[3]{};
    const unsigned last_x = (x + 1) * in, last_y = (y + 1) * in;
    for (unsigned j = y * in / out; j * out < last_y; ++j) {
        for (unsigned i = x * in / out; i * out < last_x; ++i) {
            const unsigned weight = overlap(i * out, out, x * in, in) *
                                    overlap(j * out, out, y * in, in);
            for (unsigned channel = 0; channel < 3; ++channel) {
                const auto t = grid14_check::nearest_component(raw, in, in, i, j, channel);
                total[channel] += static_cast<uint64_t>(t) * weight;
            }
        }
    }
    const unsigned area = in * in;
    return {static_cast<int32_t>((total[0] + area / 2) / area),
            static_cast<int32_t>((total[1] + area / 2) / area),
            static_cast<int32_t>((total[2] + area / 2) / area)};
}
constexpr bool reference(unsigned in, unsigned out, unsigned row) {
    // 126x126 covers both 63:40 and 63:20. Poison unselected memory.
    uint16_t raw[126 * 126]{}, storage[130 * 130]{};
    const unsigned pitch = in + 4;
    for (unsigned i = 0; i < pitch * pitch; ++i) storage[i] = 65535;
    for (unsigned i = 0; i < in * in; ++i) {
        raw[i] = static_cast<uint16_t>((i * 179 + i * i * 37 + in + i / in * 311) % 16384);
        storage[(i / in + 2) * pitch + 2 + i % in] = raw[i];
    }
    uint16_t y[161]{}, uv[81]{};
    y[2 * out] = uv[out] = 65535;
    const area14::plane p{storage + 2 * pitch + 2, pitch, in, in};
    if (!area14::render(p, out, out, row, y, 2 * out, uv, out) ||
        y[2 * out] != 65535 || uv[out] != 65535) return false;
    for (unsigned x = 0; x < out; x += area14::tile) {
        const unsigned n = out - x > area14::tile ? area14::tile : out - x;
        const auto r = area14::reduced(in, out);
        area14::block b{{}, x, row, n};
        if (!area14::accumulate(p, r, r, b)) return false;
        for (unsigned j = 0; j < n; j += 2) {
            zr_rgb10 encoded[4]{};
            for (unsigned k = 0; k < 4; ++k) {
                const auto predicted = box(raw, in, out, x + j + k % 2, row + k / 2);
                const auto actual = b.cells[k / 2][j + k % 2].pixel(r.source * r.source);
                if (predicted.r != actual.r || predicted.g != actual.g || predicted.b != actual.b)
                    return false;
                encoded[k] = convert(predicted, scene.rows);
            }
            const auto q = subsample(encoded);
            const unsigned u = x + j;
            if (q.y[0] != y[u] || q.y[1] != y[u + 1] ||
                q.y[2] != y[out + u] || q.y[3] != y[out + u + 1] ||
                q.cb != uv[u] || q.cr != uv[u + 1]) return false;
        }
    }
    return true;
}

constexpr bool white() {
    uint16_t raw[126 * 126]{}, y[80]{}, uv[40]{};
    for (auto &v : raw) v = 16383;
    if (!area14::render({raw, 126, 126, 126}, 40, 40, 20, y, 80, uv, 40)) return false;
    for (auto value : y) if (value != 610) return false;
    for (auto value : uv) if (value != 512) return false;
    return true;
}
static_assert(white());
static_assert(reference(34, 34, 0));
static_assert(reference(34, 34, 16));
static_assert(reference(34, 34, 32));
static_assert(reference(54, 48, 0));
static_assert(reference(54, 48, 24));
static_assert(reference(54, 48, 46));
static_assert(reference(126, 80, 0));
static_assert(reference(126, 80, 40));
static_assert(reference(126, 80, 78));
static_assert(reference(126, 40, 0));
static_assert(reference(126, 40, 20));
static_assert(reference(126, 40, 38));
static_assert(reference(56, 40, 0));
static_assert(reference(56, 40, 20));
static_assert(reference(56, 40, 38));
static_assert(reference(112, 40, 0));
static_assert(reference(112, 40, 20));
static_assert(reference(112, 40, 38));
static_assert(reference(68, 34, 0));
static_assert(reference(68, 34, 16));
static_assert(reference(68, 34, 32));
#endif
} // namespace area_checks
