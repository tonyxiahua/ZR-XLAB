// SPDX-License-Identifier: GPL-2.0-or-later
// Include after zr_main10.inc and zr_grid14.inc in the host colour unit.
#include "nikon-xlab-area14.h"

namespace area14 {
constexpr unsigned tile = 32;
constexpr unsigned max_step = 63;
static_assert(uint64_t{ZR_LINEAR_ONE} * max_step * max_step + max_step * max_step / 2
              <= UINT32_MAX);
static_assert(tile && !(tile & 1U));

struct ratio { unsigned source, output; };
constexpr ratio reduced(unsigned in, unsigned out) {
    unsigned a = in, b = out;
    while (b) {
        const auto rem = a % b;
        a = b;
        b = rem;
    }
    return a ? ratio{in / a, out / a} : ratio{};
}
constexpr bool allowed(ratio r) {
    return r.output && r.source <= max_step && r.source >= r.output;
}
constexpr bool ordinary(unsigned w, unsigned h) {
    return (w == 5376 && h == 3024) || (w == 3840 && h == 2160) ||
           (w == 1920 && h == 1080);
}
constexpr bool accepts(const zr_grid14_view *v) {
    if (!v || grid14::choose(v) != ZR_GRID14_CELLS || v->feed != ZR_GRID14_SECONDARY ||
        v->scene_w < v->input_w || v->scene_h < v->input_h ||
        v->scene_w > 16384 || v->scene_h > 16384 || ((v->scene_w | v->scene_h) & 1U) ||
        (v->scene_w == 2048 && v->scene_h == 1152)) return false;
    return ordinary(v->visible_w, v->visible_h) &&
           (ordinary(v->width, v->height) || (v->width == 6048 && v->height == 3402)) &&
           v->width >= v->visible_w && v->height >= v->visible_h;
}

// Coordinates below are local to this crop. Outside sites never take part
// in the interpolation, including at the first or last row of a worker.
struct plane {
    const uint16_t *origin;
    unsigned pitch, w, h;
};
struct point { unsigned x, y; };
constexpr bool fetch(plane p, point site, grid14::stencil &s) {
    const auto x = site.x, y = site.y;
    const unsigned col[] = {x ? x - 1 : 1, x, x + 1, x + 2 < p.w ? x + 2 : x};
    const unsigned row[] = {y ? y - 1 : 1, y, y + 1, y + 2 < p.h ? y + 2 : y};
    unsigned bits = 0;
    for (unsigned j = 0; j < 4; ++j) {
        const auto *line = p.origin + size_t{row[j]} * p.pitch;
        for (unsigned i = 0; i < 4; ++i) {
            s.d[j][i] = line[col[i]];
            bits |= s.d[j][i];
        }
    }
    return bits <= white14;
}

// One input site covers r.output units and an output site covers r.source.
// Since enlargement is excluded, it contributes to at most two bins per axis.
struct weights { unsigned index, first, second; };
constexpr weights split(unsigned i, ratio r) {
    const unsigned start = i * r.output;
    const unsigned room = r.source - start % r.source;
    const unsigned first = room < r.output ? room : r.output;
    return {start / r.source, first, r.output - first};
}
struct bounds { unsigned begin, end; };
constexpr bounds needed(unsigned start, unsigned extent, ratio r) {
    // Round down to an even Bayer cell. Edges outside the tile are masked.
    return {(start * r.source / r.output) & ~1U,
            ((start + extent) * r.source + r.output - 1U) / r.output};
}
struct sum {
    uint32_t r, g, b;
    constexpr void add(zr_linear_rgb value, unsigned weight) {
        r += static_cast<uint32_t>(value.r) * weight;
        g += static_cast<uint32_t>(value.g) * weight;
        b += static_cast<uint32_t>(value.b) * weight;
    }
    constexpr zr_linear_rgb pixel(unsigned area) const {
        return {static_cast<int32_t>((r + area / 2U) / area),
                static_cast<int32_t>((g + area / 2U) / area),
                static_cast<int32_t>((b + area / 2U) / area)};
    }
};
struct block {
    sum cells[2][tile];
    unsigned left, top, width;
    constexpr void row(zr_linear_rgb value, weights x, unsigned y, unsigned dy) {
        if (!dy || y < top || y - top >= 2) return;
        auto *line = cells[y - top];
        if (x.index >= left && x.index - left < width)
            line[x.index - left].add(value, dy * x.first);
        if (x.second && x.index + 1 >= left && x.index + 1 - left < width)
            line[x.index + 1 - left].add(value, dy * x.second);
    }
};
constexpr bool accumulate(plane p, ratio rx, ratio ry, block &b) {
    const auto rows = needed(b.top, 2, ry);
    const auto cols = needed(b.left, b.width, rx);
    for (unsigned y = rows.begin; y < rows.end; y += 2) {
        const weights wy[] = {split(y, ry), split(y + 1, ry)};
        for (unsigned x = cols.begin; x < cols.end; x += 2) {
            grid14::stencil s{};
            if (!fetch(p, {x, y}, s)) return false;
            const weights wx[] = {split(x, rx), split(x + 1, rx)};
            for (unsigned k = 0; k < 4; ++k) {
                const auto value = grid14::interpolate(s, k);
                const auto dx = wx[k & 1U], dy = wy[k / 2U];
                b.row(value, dx, dy.index, dy.first);
                b.row(value, dx, dy.index + 1, dy.second);
            }
        }
    }
    return true;
}

constexpr bool render(plane p, unsigned w, unsigned h, unsigned row,
                      uint16_t *y, size_t ny, uint16_t *uv, size_t nuv) {
    if (!p.origin || !y || !uv || !p.w || !p.h || !w || !h || row >= h ||
        p.pitch < p.w || p.pitch > 16384 || p.h > 16384 ||
        ((p.w | p.h | w | h | row) & 1U) || w > p.w || h > p.h || ny < 2 * size_t{w} || nuv < w)
        return false;
    const auto rx = reduced(p.w, w), ry = reduced(p.h, h);
    if (!allowed(rx) || !allowed(ry) || rx.source != ry.source || rx.output != ry.output)
        return false;
    const unsigned area = rx.source * ry.source;
    for (unsigned left = 0; left < w; left += tile) {
        block b{{}, left, row, w - left < tile ? w - left : tile};
        if (!accumulate(p, rx, ry, b)) return false;
        for (unsigned x = 0; x < b.width; x += 2) {
            zr_rgb10 rgb[4]{};
            for (unsigned k = 0; k < 4; ++k)
                rgb[k] = convert(b.cells[k / 2][x + (k & 1U)].pixel(area), scene.rows);
            const auto q = subsample(rgb);
            const unsigned i = left + x;
            y[i] = q.y[0];
            y[i + 1] = q.y[1];
            y[w + i] = q.y[2];
            y[w + i + 1] = q.y[3];
            uv[i] = q.cb;
            uv[i + 1] = q.cr;
        }
    }
    return true;
}
constexpr bool pair(const zr_grid14_view *v, unsigned row, const uint16_t *input, size_t count,
                    uint16_t *y, size_t ny, uint16_t *uv, size_t nuv) {
    if (!accepts(v) || !input || count < size_t{v->input_w} * v->input_h) return false;
    const plane p{input + size_t{v->top} * v->input_w + v->left, v->input_w, v->width, v->height};
    return render(p, v->visible_w, v->visible_h, row, y, ny, uv, nuv);
}
} // namespace area14

extern "C" bool zr_xlab_area14_accepts(const zr_grid14_view *view) {
    return area14::accepts(view);
}
extern "C" bool zr_xlab_area14_pair(const zr_grid14_view *view, unsigned row,
                                    const uint16_t *input, size_t count,
                                    uint16_t *y, size_t ny, uint16_t *uv, size_t nuv) {
    return area14::pair(view, row, input, count, y, ny, uv, nuv);
}
