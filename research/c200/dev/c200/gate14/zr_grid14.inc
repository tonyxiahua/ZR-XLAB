// SPDX-License-Identifier: GPL-2.0-or-later
// Built after zr_main10.inc. This is a host scene model, not a camera ISP.
#include "nikon-xlab-grid14.h"

namespace grid14 {
constexpr zr_grid14_route choose(const zr_grid14_view *v) {
    if (!v || !v->visible_w || !v->visible_h || v->visible_w > 8192 ||
        v->visible_h > 4320 || !v->width || !v->height || v->input_w > 16384 ||
        v->input_h > 16384 || v->left > v->input_w || v->width > v->input_w - v->left ||
        v->top > v->input_h || v->height > v->input_h - v->top ||
        ((v->input_w | v->input_h | v->left | v->top | v->width | v->height |
          v->visible_w | v->visible_h) & 1U))
        return ZR_GRID14_REJECT;
    if (v->visible_w != 6048 || v->visible_h != 4032)
        return ZR_GRID14_CELLS;
    // A failed full-size candidate must never silently take the cell path.
    if ((v->feed != ZR_GRID14_SECONDARY && v->feed != ZR_GRID14_DECODED) ||
        v->scene_w != v->visible_w || v->scene_h != v->visible_h ||
        v->input_w != v->visible_w || v->input_h != v->visible_h ||
        v->left || v->top || v->width != v->visible_w || v->height != v->visible_h)
        return ZR_GRID14_REJECT;
    return ZR_GRID14_SITES;
}

// Mirror about the first and last measured sites to keep the Bayer phase.
// A 2x2 output block needs just one neighbour on every side. Cache a 4x4
// stencil on the stack, not a full intermediate RGB image.
struct stencil {
    unsigned d[4][4];
};
constexpr bool read_block(const uint16_t *raw, unsigned w, unsigned h,
                          unsigned x, unsigned y, stencil &s) {
    const unsigned col[4] = {x ? x - 1 : 1, x, x + 1, x + 2 < w ? x + 2 : x};
    const unsigned row[4] = {y ? y - 1 : 1, y, y + 1, y + 2 < h ? y + 2 : y};
    unsigned bits = 0;
    for (unsigned j = 0; j != 4; ++j) {
        const auto *p = raw + row[j] * w;
        for (unsigned i = 0; i != 4; ++i) {
            s.d[j][i] = p[col[i]];
            bits |= s.d[j][i];
        }
    }
    return bits <= white14;
}

constexpr zr_linear_rgb interpolate(const stencil &s, unsigned site) {
    const auto &a = s.d[0], &b = s.d[1], &c = s.d[2], &d = s.d[3];
    // Preserve each measured channel at its own position. Only interpolate
    // missing channels, in linear light. Convert each sum to Q20 once.
    switch (site) {
    case 0: // R
        return {linear14(b[1], 1), linear14(a[1] + b[0] + b[2] + c[1], 4),
                linear14(a[0] + a[2] + c[0] + c[2], 4)};
    case 1: // G on the R row
        return {linear14(b[1] + b[3], 2), linear14(b[2], 1), linear14(a[2] + c[2], 2)};
    case 2: // G on the B row
        return {linear14(b[1] + d[1], 2), linear14(c[1], 1), linear14(c[0] + c[2], 2)};
    default: // B
        return {linear14(b[1] + b[3] + d[1] + d[3], 4),
                linear14(b[2] + c[1] + c[3] + d[2], 4), linear14(c[2], 1)};
    }
}

constexpr bool pair(const uint16_t *raw, size_t count, unsigned w, unsigned h, unsigned row,
                    uint16_t *y, size_t ny, uint16_t *uv, size_t nuv) {
    if (!raw || !y || !uv || w < 2 || h < 2 || w > 8192 || h > 4320 ||
        ((w | h | row) & 1U) || row >= h || count < w * h || ny < 2 * w || nuv < w)
        return false;
    for (unsigned x = 0; x < w; x += 2) {
        stencil s{};
        if (!read_block(raw, w, h, x, row, s))
            return false;
        zr_rgb10 rgb[4]{};
        for (unsigned k = 0; k < 4; ++k)
            rgb[k] = convert(interpolate(s, k), scene.rows);
        const auto q = subsample(rgb);
        y[x] = q.y[0];
        y[x + 1] = q.y[1];
        y[w + x] = q.y[2];
        y[w + x + 1] = q.y[3];
        uv[x] = q.cb;
        uv[x + 1] = q.cr;
    }
    return true;
}
} // namespace grid14

extern "C" zr_grid14_route zr_xlab_grid14_choose(const zr_grid14_view *view) {
    return grid14::choose(view);
}

extern "C" bool zr_xlab_grid14_pair(const uint16_t *raw, size_t raw_count, unsigned w,
                                    unsigned h, unsigned row, uint16_t *y, size_t y_count,
                                    uint16_t *uv, size_t uv_count) {
    return grid14::pair(raw, raw_count, w, h, row, y, y_count, uv, uv_count);
}
