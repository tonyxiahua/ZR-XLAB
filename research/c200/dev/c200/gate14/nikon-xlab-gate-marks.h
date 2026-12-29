/* SPDX-License-Identifier: GPL-2.0-or-later
 * Host-only observations of a known synthetic scene. Never classify an
 * unmarked photograph, the physical sensor or an updated camera. */
#ifndef NIKON_XLAB_GATE_MARKS_H
#define NIKON_XLAB_GATE_MARKS_H
#include "nikon-xlab-chart10.h"

#ifdef __cplusplus
#define ZR_MARKS_FN static constexpr
#else
#define ZR_MARKS_FN static inline
#endif

typedef struct {
    unsigned upper_a, upper_b, centre, lower_a, lower_b;
    unsigned unclear, other;
} ZrGateMarks;

typedef struct {
    unsigned col, row;
} ZrGatePosition;

ZR_MARKS_FN ZrGatePosition zr_gate_position(unsigned number)
{
    const unsigned columns[7] = {0, 1, 15, 31, 47, 61, 62};
    const unsigned rows[12] = {0, 1, 2, 3, 4, 20, 21, 37, 38, 39, 40, 41};
    ZrGatePosition p = {columns[number % 7], rows[(number / 7) % 12]};
    return p;
}

/* Two reference squares per marker avoid assuming the same brightness in
 * all scenes. Reject a dim pair and the middle half of the interval. */
ZR_MARKS_FN void zr_gate_marker(ZrGateMarks *m, ZrGatePosition p, const unsigned samples[16])
{
    unsigned low = samples[0], high = samples[1];
    if (low > 1023 || high > 1023 || high < low + 128) {
        ++m->unclear;
        return;
    }
    unsigned word = 0;
    for (unsigned i = 2; i < 16; ++i) {
        unsigned v = samples[i];
        if (v > 1023 || (4 * v > 3 * low + high && 4 * v < low + 3 * high)) {
            ++m->unclear;
            return;
        }
        if (4 * v >= low + 3 * high) word |= 1u << (i - 2);
    }
    unsigned want = p.col + p.row * 64 + 4096;
    bool a = word == want;
    bool b = word == (want ^ 16383u);
    if (p.row < 3 && a) ++m->upper_a;
    else if (p.row < 3 && b) ++m->upper_b;
    else if (p.row >= 39 && a) ++m->lower_a;
    else if (p.row >= 39 && b) ++m->lower_b;
    else if (p.row >= 3 && p.row < 39 && a) ++m->centre;
    else ++m->other;
}

ZR_MARKS_FN char zr_gate_pattern(const ZrGateMarks *m)
{
    if (!m || m->unclear || m->other || m->centre != 42) return '-';
    if (m->upper_a == 21 && m->lower_a == 21 && !m->upper_b && !m->lower_b) return 'A';
    if (m->upper_b == 21 && m->lower_b == 21 && !m->upper_a && !m->lower_a) return 'B';
    return '-';
}

ZR_MARKS_FN ZrGridPoint zr_gate_point(ZrGatePosition p, unsigned i)
{
    ZrGridPoint q = {0, 96 * p.col + 24 * (i % 4) + 12,
                     96 * p.row + 24 * (i / 4) + 12};
    return q;
}

/* Visible Y plane of x265's live I420 10-bit picture. No padding, chroma
 * or stride assumptions beyond the byte stride validated here. */
ZR_MARKS_FN bool zr_gate_sample(const ZrGridPlanes *v, ZrGateMarks *out)
{
    if (!out || !v || v->w != 6048 || v->h != 4032 || !v->p[0] ||
        v->step[0] < 2u * v->w || (v->step[0] & 1u) || v->step[0] > 65536) {
        return false;
    }
    ZrGateMarks found = {0, 0, 0, 0, 0, 0, 0};
    for (unsigned k = 0; k < 84; ++k) {
        ZrGatePosition p = zr_gate_position(k);
        unsigned values[16] = {0};
        for (unsigned i = 0; i < 16; ++i) {
            ZrGridPoint q = zr_gate_point(p, i);
            bool uniform = false;
            if (!zr_grid10_patch(v->p[0], v->step[0], v->w, v->h, q.x, q.y, &values[i], &uniform))
                return false;
        }
        zr_gate_marker(&found, p, values);
    }
    *out = found;
    return true;
}

#undef ZR_MARKS_FN
#endif
