// SPDX-License-Identifier: GPL-2.0-or-later
// Compile-only. Reuse the actual scene converter. No guest, main or media writer.
#include "nikon-xlab-chart10.h"
#define ZR_XLAB_MAIN10 1
#include "../color/zr_log.cpp"
#include "../record/scene14-check.inc"

namespace grid_check {

constexpr bool window() {
    uint8_t row[5 * 16] = {};
    unsigned mid = 0;
    bool flat = false;
    for (unsigned n = 0; n < 25; ++n) {
        const unsigned p = (n / 5) * 16 + (n % 5) * 2;
        row[p] = static_cast<uint8_t>(400U + (n * 7U) % 25U);
        row[p + 1] = 1;
    }
    if (!zr_grid10_patch(row, 16, 5, 5, 2, 2, &mid, &flat) || mid != 412 || flat) return false;
    if (zr_grid10_patch(row, 9, 5, 5, 2, 2, &mid, &flat) ||
        zr_grid10_patch(row, 8, 5, 5, 2, 2, &mid, &flat) ||
        zr_grid10_patch(row, 16, 5, 5, 1, 2, &mid, &flat) ||
        zr_grid10_patch(row, 16, 5, 5, 3, 2, &mid, &flat) ||
        zr_grid10_patch(row, 16, 5, 5, 2, 1, &mid, &flat) ||
        zr_grid10_patch(row, 16, 5, 5, 2, 3, &mid, &flat)) return false;
    row[4 * 16 + 9] = 4;
    return !zr_grid10_patch(row, 16, 5, 5, 2, 2, &mid, &flat);
}

constexpr bool layout() {
    uint8_t marker[1] = {};
    ZrGridPlanes v{{marker, marker, marker}, {3840, 1920, 1920}, 1920, 1080};
    if (!zr_grid10_layout(&v) || zr_grid10_layout(nullptr)) return false;
    v.h = 1088;
    if (zr_grid10_layout(&v)) return false;
    v.h = 1080;
    v.step[2] = 1918;
    if (zr_grid10_layout(&v)) return false;
    v.step[2] = 1921;
    if (zr_grid10_layout(&v)) return false;
    v.step[2] = 65538;
    if (zr_grid10_layout(&v)) return false;
    v.step[2] = 1920;
    v.p[1] = nullptr;
    return !zr_grid10_layout(&v);
}

constexpr bool point_bounds(unsigned w, unsigned h) {
    for (unsigned i = 0; i < 560; ++i) {
        const ZrGridPoint pt = zr_grid10_point(i, w, h);
        const unsigned p = i < 512 ? 0 : (i - 512) % 3;
        const unsigned plane_w = p ? w / 2 : w;
        const unsigned plane_h = p ? h / 2 : h;
        const unsigned col = i < 512 ? i % 32 : (i - 512) / 3 % 8;
        const unsigned row = i < 512 ? i / 32 : (i - 512) / 24 + 4;
        const unsigned cols = i < 512 ? 32 : 8, rows = i < 512 ? 24 : 6;
        if (pt.plane != p || pt.x != (2 * col + 1) * plane_w / (2 * cols) ||
            pt.y != (2 * row + 1) * plane_h / (2 * rows) ||
            pt.x < 2 || pt.y < 2 || pt.x + 2 >= plane_w || pt.y + 2 >= plane_h) return false;
    }
    return true;
}

constexpr void mark(uint8_t *plane, unsigned stride, unsigned x, unsigned y, unsigned code) {
    for (unsigned j = y - 2; j <= y + 2; ++j) {
        for (unsigned i = x - 2; i <= x + 2; ++i) {
            plane[stride * j + 2 * i] = static_cast<uint8_t>(code);
            plane[stride * j + 2 * i + 1] = static_cast<uint8_t>(code >> 8);
        }
    }
}

struct Triple { unsigned y, cb, cr; };

constexpr Triple pixel(uint16_t red, uint16_t green, uint16_t blue) {
    const uint16_t samples[] = {red, green, green, blue};
    const unsigned coords[] = {0, 0};
    uint16_t y[4] = {}, uv[2] = {};
    if (!scene_pair(samples, samples, 2, coords, 2, y, uv)) return {1024, 1024, 1024};
    return {y[0], uv[0], uv[1]};
}

constexpr Triple broad(unsigned n) {
    constexpr uint16_t greys[] = {0, 184, 1474, 2949, 5898, 11796, 14745, 16383};
    constexpr unsigned flags[] = {4, 2, 1, 3, 5, 6, 0, 7};
    if (n < 8) return pixel(greys[n], greys[n], greys[n]);
    const unsigned c = flags[n - 8];
    return pixel(c & 4 ? 16383 : 0, c & 2 ? 16383 : 0, c & 1 ? 16383 : 0);
}

struct Fixture { ZrGridObservation actual; bool ok; };

// Only fill the known centre windows. Each plane has a different row stride
// and extra invisible rows. Coordinates here never call zr_grid10_point.
constexpr Fixture observe(bool expand8) {
    uint8_t y[2064 * 584] = {}, cb[1056 * 292] = {}, cr[1088 * 292] = {};
    ZrGridPlanes v{{y, cb, cr}, {2064, 1056, 1088}, 1024, 576};
    for (unsigned i = 0; i < 512; ++i) {
        const auto level = chart14[i];
        unsigned code = pixel(level, level, level).y;
        if (expand8) code = ((code / 4) * 1023 + 127) / 255;
        mark(y, 2064, 16 + 32 * (i % 32), 12 + 24 * (i / 32), code);
    }
    for (unsigned i = 0; i < 16; ++i) {
        const Triple t = broad(i);
        const unsigned x = 64 + 128 * (i % 8), j = 432 + 96 * (i / 8);
        mark(y, 2064, x, j, t.y);
        mark(cb, 1056, x / 2, j / 2, t.cb);
        mark(cr, 1088, x / 2, j / 2, t.cr);
    }
    Fixture f{};
    f.ok = zr_grid10_sample(&v, &f.actual);
    return f;
}

constexpr Fixture full = observe(false);
constexpr Fixture reduced = observe(true);
constexpr ZrGridDelta loss = zr_grid10_delta(&full.actual, &reduced.actual);
constexpr ZrGridDelta identical = zr_grid10_delta(&full.actual, &full.actual);
constexpr unsigned low2(unsigned wanted) {
    unsigned count = 0;
    for (unsigned i = 0; i < 512; ++i)
        count += (reduced.actual.le[2 * i] & 3u) == wanted;
    return count;
}

static_assert(window() && layout());
static_assert(point_bounds(1024, 576) && point_bounds(1920, 1080));
static_assert(point_bounds(3840, 2160) && point_bounds(7680, 4320));
static_assert(full.ok && full.actual.distinct == 512 && full.actual.exact == 512 &&
              full.actual.uniform == 560);
static_assert(reduced.ok && reduced.actual.distinct == 128 && reduced.actual.exact == 128 &&
              reduced.actual.uniform == 560);
static_assert(low2(0) == 76 && low2(1) == 340 && low2(2) == 96 && low2(3) == 0);
static_assert(loss.same == 128 && loss.sum == 550 && loss.maximum == 3);
static_assert(identical.same == 512 && identical.sum == 0 && identical.maximum == 0);

#ifdef ZR_GRID10_DUMP
// Optional compiler-produced observations. Extract just the sample sections.
__attribute__((used, section(".rodata.grid_full"))) constexpr auto native_record = full.actual;
__attribute__((used, section(".rodata.grid_reduced"))) constexpr auto low_record = reduced.actual;
#endif
} // namespace grid_check
