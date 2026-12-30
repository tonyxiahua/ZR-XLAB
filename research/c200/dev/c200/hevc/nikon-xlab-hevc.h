/* SPDX-License-Identifier: GPL-2.0-or-later
 * Host-only HEVC picture-size and sample-rate checks for the ZR experiment.
 * No mode or rate is requested from a camera. These are necessary conditions
 * from H.265 Annex A, not an encoder, bitrate or decoder qualification. */
#ifndef ZR_XLAB_HEVC_H
#define ZR_XLAB_HEVC_H
#include <stdint.h>

#ifdef __cplusplus
#define ZR_H265_FN static constexpr
#else
#define ZR_H265_FN static inline
#endif

typedef struct ZrH265Picture {
    unsigned width, height; /* coded dimensions, including right/bottom padding */
    unsigned numerator, denominator;
} ZrH265Picture;

typedef struct ZrH265Limit {
    uint32_t level; /* x265 notation, 61 for 6.1. SPS carries 183. */
    uint32_t pixels, per_second;
} ZrH265Limit;

ZR_H265_FN unsigned zr_h265_level(ZrH265Picture p, unsigned floor_level)
{
    /* Same upper bounds on dimensions and clock words as the host sequence.
     * No float conversion or truncation at 24000/1001 or the exact boundary. */
    if (!p.width || !p.height || ((p.width | p.height) & 1U) ||
        p.width > 8192 || p.height > 8192 ||
        !p.numerator || !p.denominator ||
        p.numerator > 1000000 || p.denominator > 1000000) {
        return 0;
    }
    const ZrH265Limit limits[] = {
        {10,    36864,     552960}, {20,   122880,    3686400},
        {21,   245760,    7372800}, {30,   552960,   16588800},
        {31,   983040,   33177600}, {40,  2228224,   66846720},
        {41,  2228224,  133693440}, {50,  8912896,  267386880},
        {51,  8912896,  534773760}, {52,  8912896, 1069547520},
        {60, 35651584, 1069547520}, {61, 35651584, 2139095040U},
        {62, 35651584, 4278190080U}
    };
    const uint64_t area = (uint64_t)p.width * p.height;
    const uint64_t wide = (uint64_t)p.width * p.width;
    const uint64_t tall = (uint64_t)p.height * p.height;
    for (unsigned i = 0; i < sizeof(limits) / sizeof(limits[0]); ++i) {
        const ZrH265Limit lim = limits[i];
        if (lim.level >= floor_level && area <= lim.pixels &&
            wide <= 8ULL * lim.pixels && tall <= 8ULL * lim.pixels &&
            area * p.numerator <= (uint64_t)lim.per_second * p.denominator) {
            return lim.level;
        }
    }
    return 0;
}

/* x265 pads to minimum CU size when there is no explicit crop.
 * An explicit right/bottom offset already includes the padding. */
ZR_H265_FN unsigned zr_h265_extent(unsigned coded, unsigned crop, unsigned cu)
{
    if (!coded || coded > 8192 || crop >= coded || ((coded | crop) & 1U) ||
        (cu != 8 && cu != 16 && cu != 32 && cu != 64) ||
        (crop && coded % cu)) {
        return 0;
    }
    return (coded + cu - 1U) / cu * cu;
}

ZR_H265_FN int zr_h265_equal(ZrH265Picture asked, ZrH265Picture accepted)
{
    return asked.width == accepted.width && asked.height == accepted.height &&
           asked.numerator && asked.denominator && accepted.numerator && accepted.denominator &&
           (uint64_t)asked.numerator * accepted.denominator ==
               (uint64_t)accepted.numerator * asked.denominator;
}

/* Exactly one single-layer, temporal-id-zero parameter set per slot.
 * Accept Annex B from x265. Digest raw escaped bytes after the prefix. */
ZR_H265_FN unsigned zr_h265_prefix(const uint8_t *nal, unsigned n, unsigned kind)
{
    if (!nal || n < 6 || n > 65539 || nal[0] || nal[1] || kind < 32 || kind > 34) {
        return 0;
    }
    const unsigned prefix = nal[2] == 1 ? 3U : (nal[2] == 0 && nal[3] == 1 ? 4U : 0U);
    if (!prefix || n < prefix + 3U || n > prefix + 65535U ||
        nal[prefix] != kind * 2U || nal[prefix + 1] != 1) {
        return 0;
    }
    return prefix;
}

#undef ZR_H265_FN
#endif
