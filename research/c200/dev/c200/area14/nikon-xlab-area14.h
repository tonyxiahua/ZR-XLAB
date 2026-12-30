/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Host only. Linear, zero-black, 14-bit RGGB in sRGB primaries.
   This path cannot identify the original sensor window or restore missing sites. */
#ifndef NIKON_XLAB_AREA14_H
#define NIKON_XLAB_AREA14_H
#include "nikon-xlab-grid14.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Exact modeled input, effective crop and requested visible output.
   Use only with a separate, explicit selection of the area experiment. */
bool zr_xlab_area14_accepts(const struct zr_grid14_view *view);

/* Full, tightly packed input. Output starts at the first of two visible
   luma rows and one CbCr row. Counts use uint16_t elements. The host owns
   the read-only input and provides disjoint, independently writable rows.
   Any failure discards the entire destination frame. */
bool zr_xlab_area14_pair(const struct zr_grid14_view *view, unsigned row,
                         const uint16_t *input, size_t count,
                         uint16_t *y, size_t y_count, uint16_t *uv, size_t uv_count);

#ifdef __cplusplus
}
#endif
#endif
