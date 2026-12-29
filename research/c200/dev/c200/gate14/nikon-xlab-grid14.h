/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Private to the host's declared, zero-black linear sRGB RGGB14 path.
   Dimensions describe host buffers and cannot establish a sensor readout. */
#ifndef NIKON_XLAB_GRID14_H
#define NIKON_XLAB_GRID14_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum zr_grid14_feed {
    ZR_GRID14_UNKNOWN,
    ZR_GRID14_SECONDARY, /* model input frame and scene generation agree */
    ZR_GRID14_DECODED   /* no matching upstream window history is implied */
};
struct zr_grid14_view {
    uint32_t scene_w, scene_h;
    uint32_t input_w, input_h;
    uint32_t left, top, width, height; /* selected input rectangle */
    uint32_t visible_w, visible_h;     /* excludes encoder padding */
    enum zr_grid14_feed feed;
};
enum zr_grid14_route { ZR_GRID14_REJECT, ZR_GRID14_CELLS, ZR_GRID14_SITES };

/* Only the explicitly selected S-Log3 host experiment calls this function.
   Non-candidate outputs retain the measured cell path. */
enum zr_grid14_route zr_xlab_grid14_choose(const struct zr_grid14_view *view);

/* Process two even-aligned rows of a tightly packed, already matched input.
   Read the full source using frame coordinates so boundaries between jobs
   are not image borders. Output arrays begin at this pair, not at frame 0.
   All counts are in uint16_t elements. Arrays must be disjoint. On failure
   discard the whole scratch frame, including any previous output pairs. */
bool zr_xlab_grid14_pair(const uint16_t *raw, size_t raw_count, unsigned w, unsigned h,
                         unsigned row, uint16_t *y, size_t y_count,
                         uint16_t *uv, size_t uv_count);

#ifdef __cplusplus
}
#endif
#endif
