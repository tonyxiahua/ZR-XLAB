// Scalar sizes for the buffers consumed by zr_movie_merge and zr_movie_tile.
// Do not treat these logical I/O counts as a prediction of DRAM traffic.
static_assert(sizeof(zr_linear_rgb) == 12 && sizeof(uint16_t) == 2);
constexpr bool byte_rate(uint64_t bytes, zr_frame_rate rate, uint64_t &result) {
    const uint64_t n = rate.numerator, d = rate.denominator;
    if (!n || !d) return false;
    // Divide first. (d-1)*n fits because both inputs are 32-bit.
    const uint64_t whole = bytes / d;
    const uint64_t product = (bytes % d) * n;
    const uint64_t tail = product / d + (product % d != 0 ? 1U : 0U);
    if (whole > (UINT64_MAX - tail) / n) return false;
    result = whole * n + tail;
    return true;
}
constexpr bool footprint(const zr_video_request &r, const zr_observed &o,
                         zr_frame_rate rate, uint16_t width, zr_movie_footprint &out) {
    if (!compatible(r, o)) return false;
    const bool cine = r.colour == ZR_SLOG3_CINE;
    if (cine ? (!width || (width & 1U) || width > o.master.w) : width != 0) return false;
    zr_movie_footprint v{};
    if (r.dual_readout) {
        const uint64_t raw = uint64_t{o.sampled.w} * o.sampled.h;
        v.tap_bytes = raw * 4;
        const unsigned word = r.gain_output == ZR_GAIN_Q16 ? 4U : 2U;
        v.merged_bytes = raw * word;
        // A split plane is half a row. Two uint16_t inputs and one output.
        v.gain_plane_bytes = (4U + word) * (o.sampled.w / 2U);
    }
    if (cine) {
        const uint64_t master = uint64_t{o.master.w} * o.master.h;
        v.linear_bytes = master * sizeof(zr_linear_rgb);
        v.planar_bytes = master * 3;
        // 2 RGB Q20 rows + 2 Y rows + one half-width row of Cb and Cr.
        v.colour_tile_bytes = 30U * width;
    }
    v.bytes_per_frame = v.tap_bytes + v.merged_bytes + v.linear_bytes + v.planar_bytes;
    if (!byte_rate(v.bytes_per_frame, rate, v.bytes_per_second)) return false;
    out = v;
    return true;
}

struct position {
    uint32_t row;
    uint16_t column, width;
};
constexpr bool next_tile(const zr_control &c, position t) {
    const auto &p = c.progress;
    const auto size = c.initial.master;
    if (!even(size) || !t.width || ((t.width | t.row | t.column) & 1U) ||
        t.row != p.colour_rows || t.row >= size.h || t.column != p.colour_column ||
        uint32_t{t.column} + t.width > size.w)
        return false;
    if (!c.request.dual_readout) return true;
    if (!equal(c.initial.sampled, size)) {
        // Only the integrated reducer can prove an early output pair.
        // Wait for every contributing input pair and its lower neighbour.
        if (p.model10 != scaled_input) return merged(c);
        const unsigned h = c.initial.sampled.h;
        const unsigned stop = ((t.row + 2U) * h + size.h - 1U) / size.h;
        const unsigned pair_end = (stop + 1U) & ~1U;
        const unsigned needed = pair_end < h ? pair_end + 1U : h;
        return !(p.merged_planes & 1U) && p.merged_planes >= needed * 2U &&
               p.merged_planes <= h * 2U;
    }
    // Consume no row before both Bayer phases of both rows are complete.
    return p.merged_planes >= (t.row + 2U) * 2U && p.merged_planes <= 2U * size.h;
}
constexpr void advance(zr_control &c, uint16_t width) {
    auto &p = c.progress;
    const unsigned end = unsigned(p.colour_column) + width;
    if (end == c.initial.master.w) {
        p.colour_column = 0;
        p.colour_rows += 2;
    } else {
        p.colour_column = static_cast<uint16_t>(end);
    }
}
zr_log_route emit_tile(zr_control &c, const zr_rows &data, position t) {
    if (c.progress.model10 || c.route != ZR_LOG_APPLY_CINE || !next_tile(c, t) ||
        !encode(c.initial, data, t.width))
        return ZR_LOG_REJECT;
    advance(c, t.width);
    return ZR_LOG_APPLY_CINE;
}
