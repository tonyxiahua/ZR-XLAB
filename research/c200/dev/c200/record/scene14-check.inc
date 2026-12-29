// SPDX-License-Identifier: GPL-2.0-or-later
// Compile-only checks. Pre-include zr_log.cpp with ZR_XLAB_MAIN10 defined.
// Both the assembly data and these checks consume the same linear levels.
namespace {
#define ZR_LEVELS(...) __VA_ARGS__,
constexpr uint16_t chart14[] = {
#include "scene14-levels.inc"
};
#undef ZR_LEVELS

constexpr bool flat_cell(unsigned r, unsigned g, unsigned b, unsigned yy, unsigned cb,
                         unsigned cr) {
    const uint16_t cell[] = {static_cast<uint16_t>(r), static_cast<uint16_t>(g),
                             static_cast<uint16_t>(g), static_cast<uint16_t>(b)};
    constexpr unsigned cols[] = {0, 0};
    uint16_t y[4]{}, uv[2]{};
    return scene_pair(cell, cell, 2, cols, 2, y, uv) && y[0] == yy && y[1] == yy &&
           y[2] == yy && y[3] == yy && uv[0] == cb && uv[1] == cr;
}

constexpr bool neutral_tiles(unsigned start, unsigned end) {
    for (unsigned i = start; i < end; ++i) {
        const unsigned v = chart14[i];
        if ((i && v <= chart14[i - 1]) || !flat_cell(v, v, v, 96 + i, 512, 512))
            return false;
    }
    return true;
}

static_assert(sizeof(chart14) / sizeof(*chart14) == 512);
static_assert(neutral_tiles(0, 128));
static_assert(neutral_tiles(128, 256));
static_assert(neutral_tiles(256, 384));
static_assert(neutral_tiles(384, 512));
static_assert(flat_cell(0, 0, 0, 95, 512, 512));
static_assert(flat_cell(184, 184, 184, 171, 512, 512));
static_assert(flat_cell(1474, 1474, 1474, 347, 512, 512));
static_assert(flat_cell(2949, 2949, 2949, 420, 512, 512));
static_assert(flat_cell(5898, 5898, 5898, 496, 512, 512));
static_assert(flat_cell(11796, 11796, 11796, 573, 512, 512));
static_assert(flat_cell(14745, 14745, 14745, 598, 512, 512));
static_assert(flat_cell(16383, 16383, 16383, 610, 512, 512));
// Reference RGB from OpenColorIO Studio 5.0.0, then quantized full-range 709 Y'CbCr.
static_assert(flat_cell(16383, 0, 0, 384, 446, 624));
static_assert(flat_cell(0, 16383, 0, 540, 430, 461));
static_assert(flat_cell(0, 0, 16383, 406, 611, 479));
static_assert(flat_cell(0, 16383, 16383, 577, 527, 459));
static_assert(flat_cell(16383, 0, 16383, 489, 569, 567));
static_assert(flat_cell(16383, 16383, 0, 580, 422, 524));
} // namespace
