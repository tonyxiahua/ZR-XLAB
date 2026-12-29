/* SPDX-License-Identifier: GPL-2.0-or-later
 * Host-only observations on the linear RGGB14 calibration scene.
 * Samples are native little-endian I420 with ten significant bits per word.
 * No display transform, assumed camera calibration or device interaction.
 */
#ifndef ZR_XLAB_CHART10_H
#define ZR_XLAB_CHART10_H
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define ZR_GRID10_SCENE "667fca86f9939918a7356fd0baf649da9eb44a031e1a9644485b4d987a026fb3"
#define ZR_GRID10_CAP 288

#ifdef __cplusplus
#define ZR_GRID10_FN static constexpr
#else
#define ZR_GRID10_FN static inline
#endif

typedef struct {
    const uint8_t *p[3];
    size_t step[3];
    unsigned w, h;
} ZrGridPlanes;

typedef struct {
    /* Ramp then eight grey and eight colour patches in Y, Cb, Cr order. */
    uint8_t le[1120];
    unsigned distinct, exact, uniform;
} ZrGridObservation;

typedef struct {
    unsigned same, sum, maximum;
} ZrGridDelta;

ZR_GRID10_FN bool zr_grid10_layout(const ZrGridPlanes *v)
{
    if (!v || v->w < 1024 || v->w > 8192 || v->h < 576 || v->h > 4320 ||
        (v->w | v->h) & 1u || v->w * 9 != v->h * 16) {
        return false;
    }
    for (unsigned k = 0; k < 3; ++k) {
        if (!v->p[k] || (v->step[k] & 1u) || v->step[k] > 65536 ||
            v->step[k] < (k ? v->w : 2u * v->w)) {
            return false;
        }
    }
    return true;
}

ZR_GRID10_FN unsigned zr_grid10_read(const uint8_t *p)
{
    return p[0] | ((unsigned)p[1] << 8);
}

/* The caller supplies the live plane and its visible extent. Reject invalid
 * ten-bit words rather than masking them into plausible observations. */
ZR_GRID10_FN bool zr_grid10_patch(const uint8_t *p, size_t stride,
                                unsigned w, unsigned h, unsigned x, unsigned y,
                                unsigned *middle, bool *uniform)
{
    if (!p || !middle || !uniform || x < 2 || y < 2 || w < 5 || h < 5 ||
        w > 8192 || h > 4320 || x >= w - 2 || y >= h - 2 ||
        stride < 2u * w || stride > 65536 || (stride & 1u)) {
        return false;
    }
    unsigned values[25] = {0};
    unsigned count = 0;
    for (unsigned j = y - 2; j <= y + 2; ++j) {
        for (unsigned i = x - 2; i <= x + 2; ++i) {
            unsigned value = zr_grid10_read(p + j * stride + 2u * i);
            if (value > 1023) {
                return false;
            }
            unsigned pos = count++;
            while (pos && value < values[pos - 1]) {
                values[pos] = values[pos - 1];
                --pos;
            }
            values[pos] = value;
        }
    }
    *middle = values[12];
    *uniform = values[0] == values[24];
    return true;
}

typedef struct {
    unsigned plane, x, y;
} ZrGridPoint;

ZR_GRID10_FN ZrGridPoint zr_grid10_point(unsigned slot, unsigned width, unsigned height)
{
    const unsigned tile = slot < 512 ? slot : (slot - 512) / 3;
    const unsigned plane = slot < 512 ? 0 : (slot - 512) % 3;
    const unsigned x = slot < 512 ? 32 + 64 * (tile % 32) : 128 + 256 * (tile % 8);
    const unsigned y = slot < 512 ? 24 + 48 * (tile / 32) : 864 + 192 * (tile / 8);
    ZrGridPoint pt = {plane, x * (width >> (plane != 0)) / 2048u,
                             y * (height >> (plane != 0)) / 1152u};
    return pt;
}

ZR_GRID10_FN bool zr_grid10_sample(const ZrGridPlanes *v, ZrGridObservation *out)
{
    if (!out || !zr_grid10_layout(v)) {
        return false;
    }
    unsigned char seen[128] = {0};
    out->distinct = out->exact = out->uniform = 0;
    for (unsigned i = 0; i < 560; ++i) {
        ZrGridPoint pt = zr_grid10_point(i, v->w, v->h);
        unsigned k = pt.plane;
        unsigned value = 0;
        bool flat = false;
        if (!zr_grid10_patch(v->p[k], v->step[k], v->w >> (k != 0), v->h >> (k != 0),
                             pt.x, pt.y, &value, &flat)) {
            return false;
        }
        out->le[2 * i] = (uint8_t)value;
        out->le[2 * i + 1] = (uint8_t)(value >> 8);
        out->uniform += flat;
        if (i < 512) {
            const unsigned mask = 1u << (value & 7u);
            out->distinct += !(seen[value >> 3] & mask);
            seen[value >> 3] |= (unsigned char)mask;
            out->exact += value == 96u + i;
        }
    }
    return true;
}

ZR_GRID10_FN ZrGridDelta zr_grid10_delta(const ZrGridObservation *a,
                                        const ZrGridObservation *b)
{
    ZrGridDelta d = {0, 0, 0};
    for (unsigned i = 0; i < 512; ++i) {
        const unsigned x = zr_grid10_read(a->le + 2 * i);
        const unsigned y = zr_grid10_read(b->le + 2 * i);
        const unsigned e = x > y ? x - y : y - x;
        d.same += e == 0;
        d.sum += e;
        if (e > d.maximum) {
            d.maximum = e;
        }
    }
    return d;
}
#undef ZR_GRID10_FN
#endif
