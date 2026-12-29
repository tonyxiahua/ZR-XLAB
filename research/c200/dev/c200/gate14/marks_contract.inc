// SPDX-License-Identifier: GPL-2.0-or-later
// Compile only. No image generation, decoder process or guest.
#include "nikon-xlab-gate-marks.h"

namespace gate_marks_check {
constexpr bool same_pos(ZrGatePosition a, ZrGatePosition b) {
    return a.col == b.col && a.row == b.row;
}
constexpr bool positions() {
    unsigned upper = 0, centre = 0, lower = 0;
    for (unsigned k = 0; k < 84; ++k) {
        const auto p = zr_gate_position(k);
        if (p.col >= 63 || p.row >= 42) return false;
        for (unsigned prior = 0; prior < k; ++prior)
            if (same_pos(p, zr_gate_position(prior))) return false;
        if (p.row < 3) ++upper;
        else if (p.row < 39) ++centre;
        else ++lower;
        for (unsigned i = 0; i < 16; ++i) {
            const auto point = zr_gate_point(p, i);
            const unsigned x = point.x, y = point.y;
            if (point.plane || x / 96 != p.col || y / 96 != p.row ||
                (x % 96) / 24 + 4 * ((y % 96) / 24) != i ||
                x % 24 != 12 || y % 24 != 12) return false;
            if (x < 2 || x + 2 >= 6048 || y < 2 || y + 2 >= 4032) return false;
            if (p.row < 3 && y + 2 >= 314) return false;
            if (p.row >= 39 && y - 2 < 316 + 3402) return false;
        }
    }
    return upper == 21 && centre == 42 && lower == 21 &&
           same_pos(zr_gate_position(0), {0, 0}) && same_pos(zr_gate_position(83), {62, 41});
}

constexpr unsigned bit(ZrGatePosition p, unsigned i, bool b) {
    if (i == 0 || i == 1) return i;
    unsigned digit = i < 8 ? (p.col >> (i - 2)) & 1 :
                     i < 14 ? (p.row >> (i - 8)) & 1 : i == 14 ? 1 : 0;
    return digit ^ ((b && (p.row < 3 || p.row >= 39)) ? 1U : 0U);
}
constexpr void fill(unsigned (&values)[16], ZrGatePosition p, bool b) {
    for (unsigned i = 0; i < 16; ++i) values[i] = bit(p, i, b) ? 598 : 171;
}

enum class change { none, upper_black, lower_copy, swap_sides, mixed, centre_zoom, noise };
constexpr char example(bool b, change edit) {
    ZrGateMarks m{};
    for (unsigned k = 0; k < 84; ++k) {
        const auto p = zr_gate_position(k);
        auto source = p;
        if (edit == change::lower_copy && p.row >= 39) source.row -= 3;
        if (edit == change::swap_sides) source.col = 62 - p.col;
        if (edit == change::centre_zoom && p.row == 20) source.row = 21;
        unsigned values[16]{};
        fill(values, source, (edit == change::mixed && p.row >= 39) ? !b : b);
        for (unsigned i = 0; i < 16; ++i) {
            if (edit == change::upper_black && p.row < 3) values[i] = 95;
            if (edit == change::noise) values[i] = values[i] + ((i + k) % 31) - 15;
        }
        zr_gate_marker(&m, p, values);
    }
    return zr_gate_pattern(&m);
}
constexpr bool single_errors(bool b) {
    for (unsigned k = 0; k < 84; ++k) {
        const auto p = zr_gate_position(k);
        for (unsigned i = 0; i < 16; ++i) {
            unsigned values[16]{};
            fill(values, p, b);
            values[i] = values[i] == 598 ? 171 : 598;
            ZrGateMarks m{};
            zr_gate_marker(&m, p, values);
            if (m.unclear + m.other != 1) return false;
        }
    }
    return true;
}
constexpr bool bad() {
    unsigned values[16]{};
    const auto p = zr_gate_position(0);
    ZrGateMarks m{};
    fill(values, p, false);
    values[1] = values[0] + 127;
    zr_gate_marker(&m, p, values);
    fill(values, p, false);
    values[2] = 384;
    zr_gate_marker(&m, p, values);
    values[2] = 1024;
    zr_gate_marker(&m, p, values);
    values[1] = 1024;
    zr_gate_marker(&m, p, values);
    if (m.unclear != 4 || zr_gate_pattern(&m) != '-' || zr_gate_pattern(nullptr) != '-')
        return false;
    const uint8_t tiny[] = {0};
    ZrGridPlanes v{{tiny, nullptr, nullptr}, {12096, 0, 0}, 6048, 3402};
    if (zr_gate_sample(&v, &m)) return false;
    v.w = 5376; v.h = 4032;
    if (zr_gate_sample(&v, &m)) return false;
    v.w = 6048; v.step[0] = 12094;
    if (zr_gate_sample(&v, &m)) return false;
    v.step[0] = 12097;
    if (zr_gate_sample(&v, &m)) return false;
    v.step[0] = 65538;
    if (zr_gate_sample(&v, &m)) return false;
    v.step[0] = 12096; v.p[0] = nullptr;
    return !zr_gate_sample(&v, &m) && !zr_gate_sample(nullptr, &m) && !zr_gate_sample(&v, nullptr);
}

static_assert(positions());
static_assert(example(false, change::none) == 'A');
static_assert(example(true, change::none) == 'B');
static_assert(example(false, change::noise) == 'A');
static_assert(example(true, change::noise) == 'B');
static_assert(example(false, change::upper_black) == '-');
static_assert(example(false, change::lower_copy) == '-');
static_assert(example(true, change::swap_sides) == '-');
static_assert(example(false, change::mixed) == '-');
static_assert(example(true, change::centre_zoom) == '-');
static_assert(single_errors(false));
static_assert(single_errors(true));
static_assert(bad());

#ifdef GRID14_READ_SOURCE
// Optional reading of actual assembled RAW centre samples. Input order is 48
// probed rows, then the 28 selected columns from left to right in each row.
constexpr bool actual(const uint16_t (&samples)[1344], bool b) {
    ZrGateMarks m{};
    for (unsigned k = 0; k < 84; ++k) {
        const auto p = zr_gate_position(k);
        unsigned codes[16]{};
        for (unsigned j = 0; j < 16; ++j) {
            const unsigned i = 28 * (4 * (k / 7) + j / 4) + 4 * (k % 7) + (j % 4);
            const uint16_t expected = bit(p, j, b) ? 14745 : 184;
            if (samples[i] != expected) return false;
            codes[j] = samples[i] == 14745 ? 598 : 171;
        }
        zr_gate_marker(&m, p, codes);
    }
    return zr_gate_pattern(&m) == (b ? 'B' : 'A');
}
#include "centres.inc"
static_assert(actual(raw_a, false));
static_assert(actual(raw_b, true));
#endif
} // namespace gate_marks_check
