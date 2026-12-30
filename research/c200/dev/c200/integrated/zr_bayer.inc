// Active CFA to linear RWG, before the existing S-Log3 and Main 10 stages.
// Shared by the runtime adapter and compile-only checks, without camera data.
namespace bayer {
constexpr uint8_t packed_input = 2;
constexpr bool same(zr_bayer_key a, zr_bayer_key b) {
    return a.generation == b.generation && a.frame == b.frame && a.integration == b.integration &&
           a.exposure_ns == b.exposure_ns && a.calibration == b.calibration;
}
constexpr bool valid_key(zr_bayer_key k) {
    return k.generation && k.frame && k.integration && k.exposure_ns && k.calibration;
}
constexpr bool matrix_ok(const int32_t (&m)[3][3]) {
    constexpr int bound = 8 * ZR_LINEAR_ONE;
    for (const auto &r : m) {
        for (const auto n : r)
            if (n < -bound || n > bound) return false;
        if (r[0] + r[1] + r[2] != ZR_LINEAR_ONE) return false;
    }
    // All rows preserve the neutral axis. Subtract the last row and use
    // the remaining 2x2 determinant, so the calculation fits in int64_t.
    const int64_t dr0 = m[0][0] - m[2][0], dr1 = m[1][0] - m[2][0];
    return dr0 * (m[1][2] - m[2][2]) != dr1 * (m[0][2] - m[2][2]);
}
constexpr bool ranges_ok(const zr_bayer_calibration &p) {
    for (unsigned i = 0; i < 4; ++i) {
        const auto u = p.unity_q16[i], limit = p.ceiling_q16[i];
        if (!u || !limit || limit > 64ULL * u) return false;
    }
    return matrix_ok(p.to_rwg_q20);
}
constexpr unsigned phase(zr_site first, unsigned row, unsigned col) {
    return (unsigned(first) - 1U) ^ ((row & 1U) * 2U + (col & 1U));
}
constexpr bool fits(const zr_bayer_calibration &p) {
    return even(p.raster) && unsigned{p.x} + p.raster.w <= p.storage.w &&
           unsigned{p.y} + p.raster.h <= p.storage.h &&
           p.stored_first >= ZR_SITE_R && p.stored_first <= ZR_SITE_B &&
           unsigned(p.first) == 1U + phase(p.stored_first, p.y, p.x);
}
constexpr bool source_ok(const zr_control &c, const zr_bayer_calibration &p, zr_bayer_key k) {
    const auto &o = c.initial;
    const auto &r = c.request;
    return valid_key(k) && owns(&c, ZR_RECORDING, k.generation) && c.route == ZR_LOG_APPLY_CINE &&
           r.colour == ZR_SLOG3_CINE && compatible(r, o) && p.format_id == r.format_id &&
           p.calibration == k.calibration && fits(p) &&
           p.base_iso == (r.base == ZR_BASE_KEEP ? 0U : o.iso.observed_base) &&
           equal(p.raster, o.sampled) &&
           (r.dual_readout ? (p.source == ZR_MERGED_Q16 && r.gain_output == ZR_GAIN_Q16)
                           : p.source == ZR_SINGLE_Q16);
}
constexpr bool config(const zr_control &c, const zr_bayer_calibration &p, zr_bayer_key k) {
    const auto &o = c.initial;
    return source_ok(c, p, k) && equal(p.raster, o.master);
}
constexpr bool can_start(const zr_control &c, const zr_bayer_calibration &p, zr_bayer_key k) {
    return config(c, p, k) && ranges_ok(p) && k.integration != c.progress.integration;
}
constexpr uint64_t reciprocal(uint32_t unity) {
    // Rounded Q32 multiplier from Q16 code words into Q20 light. Precompute
    // once per site and frame. The absolute scale error is below 0.5 Q20 LSB
    // for any uint32_t sample, before final rounding.
    return ((uint64_t{1} << 52U) + unity / 2U) / unity;
}
constexpr void bind(zr_bayer10_writer &w, const zr_bayer_calibration &p, zr_bayer_key k) {
    w.key = k;
    w.profile = p;
    for (unsigned i = 0; i < 4; ++i)
        w.scale[i] = reciprocal(p.unity_q16[i]);
    auto &progress = w.packed.owner->progress;
    progress.model10 = packed_input;
    if (p.source == ZR_SINGLE_Q16) {
        progress.integration = k.integration;
        progress.exposure_ns = k.exposure_ns;
        progress.first_site = p.first;
    }
}
constexpr unsigned begin(unsigned row) { return row ? row - 1U : 0U; }
constexpr unsigned end(unsigned row, unsigned h) { return row + 3U < h ? row + 3U : h; }
constexpr bool line_ok(const zr_bayer_line &l, const zr_bayer10_writer &w, unsigned row) {
    const auto &p = w.profile;
    row += p.y;
    return l.row == row && same(l.key, w.key) && l.even.data && l.odd.data &&
           l.even.count >= (p.storage.w + 1U) / 2U && l.odd.count >= p.storage.w / 2U &&
           unsigned(l.even.site) == 1U + phase(p.stored_first, row, 0) &&
           unsigned(l.odd.site) == 1U + phase(p.stored_first, row, 1);
}
constexpr zr_linear_tile tile(const zr_bayer10_writer &w, const zr_bayer_block &b) {
    return {w.rgb, 2U * b.width, b.row, b.column, b.width};
}
constexpr bool order(const zr_bayer10_writer &w, uint64_t id, uint64_t frame,
                     const zr_bayer_block &b) {
    if (b.width > ZR_BAYER_TILE_WIDTH || !model10_order(w.packed, id, frame, tile(w, b), packed_input))
        return false;
    const auto &c = *w.packed.owner;
    const auto &g = c.progress;
    if (!config(c, w.profile, w.key) || w.key.frame != frame || w.key.generation != id ||
        g.integration != w.key.integration || g.exposure_ns != w.key.exposure_ns ||
        g.first_site != w.profile.first) return false;
    const unsigned first = begin(b.row), stop = end(b.row, w.profile.raster.h);
    if (b.count != stop - first || b.count > 4 ||
        (c.request.dual_readout && g.merged_planes < 2U * stop)) return false;
    for (unsigned i = 0; i < b.count; ++i)
        if (!line_ok(b.lines[i], w, first + i)) return false;
    return true;
}
// Reflect one same-phase neighbour at each *active* edge. The window
// coordinate is shifted by one so the left/top halo maps to index zero.
constexpr unsigned mirror(unsigned pos, unsigned size) {
    if (!pos) return 1U;
    return pos > size ? size - 2U : pos - 1U;
}
constexpr int32_t scaled(const zr_bayer10_writer &w, unsigned i, uint32_t sample) {
    // sample <= 64 * unity ensures the product fits below 2^59.
    const auto product = uint64_t{sample} * w.scale[i];
    return static_cast<int32_t>((product + (uint64_t{1} << 31U)) >> 32U);
}
constexpr bool normalize(zr_bayer10_writer &w, const zr_bayer_block &b) {
    const auto &p = w.profile;
    if (!fits(p) || b.width > ZR_BAYER_TILE_WIDTH || b.count > 4 ||
        b.row + 2U > p.raster.h || b.column + unsigned{b.width} > p.raster.w) return false;
    const unsigned first = begin(b.row);
    for (unsigned r = 0; r < 4; ++r) {
        const unsigned row = mirror(b.row + r, p.raster.h);
        if (row < first || row - first >= b.count) return false;
        const auto &l = b.lines[row - first];
        for (unsigned j = 0; j < b.width + 2U; ++j) {
            const unsigned x = p.x + mirror(b.column + j, p.raster.w);
            const auto &plane = (x & 1U) ? l.odd : l.even;
            const unsigned i = unsigned(plane.site) - 1U;
            if (i >= 4 || !plane.data || x / 2U >= plane.count) return false;
            const uint32_t sample = plane.data[x / 2U];
            if (sample > p.ceiling_q16[i]) return false;
            w.window[r][j] = scaled(w, i, sample);
        }
    }
    return true;
}

constexpr int32_t half(int32_t a, int32_t b) { return (a + b + 1) / 2; }
constexpr int32_t quarter(int32_t a, int32_t b, int32_t c, int32_t d) {
    return (a + b + c + d + 2) / 4;
}
// Bilinear reference, per output pixel. The two green sites already use
// their respective calibration factors. The immediate CFA sample survives.
constexpr zr_linear_rgb interpolate(const zr_bayer10_writer &w, unsigned r, unsigned x) {
    const auto &m = w.window[r + 1U];
    const auto &u = w.window[r];
    const auto &d = w.window[r + 2U];
    const unsigned j = x + 1U;
    const int32_t v = m[j];
    // Output blocks always start on an even row and column.
    switch (phase(w.profile.first, r, x)) {
    case 1: return {half(m[x], m[x + 2U]), v, half(u[j], d[j])}; // Gr
    case 2: return {half(u[j], d[j]), v, half(m[x], m[x + 2U])}; // Gb
    default: break;
    }
    const auto g = quarter(m[x], m[x + 2U], u[j], d[j]);
    const auto diag = quarter(u[x], u[x + 2U], d[x], d[x + 2U]);
    return phase(w.profile.first, r, x) ? zr_linear_rgb{diag, g, v} : zr_linear_rgb{v, g, diag};
}

constexpr int32_t dot(const int32_t (&m)[3], zr_linear_rgb v) {
    // At most 3 * 8 * (64 + one Q20 step) linear units per channel.
    // The signed result and negative excursions pass on to the log module.
    const int64_t n = int64_t{v.r} * m[0] + int64_t{v.g} * m[1] + int64_t{v.b} * m[2];
    return static_cast<int32_t>((n + (n < 0 ? -ZR_LINEAR_ONE / 2 : ZR_LINEAR_ONE / 2)) / ZR_LINEAR_ONE);
}
constexpr void render(zr_bayer10_writer &w, unsigned width) {
    const auto &m = w.profile.to_rwg_q20;
    for (unsigned r = 0; r < 2; ++r)
        for (unsigned x = 0; x < width; ++x) {
            const auto v = interpolate(w, r, x);
            w.rgb[r * width + x] = {dot(m[0], v), dot(m[1], v), dot(m[2], v)};
        }
}
constexpr bool develop(zr_bayer10_writer &w, const zr_bayer_block &b) {
    if (!normalize(w, b)) return false;
    render(w, b.width);
    return true;
}

bool buffers(const zr_bayer10_writer &w, const zr_bayer_block &b) {
    zr_model10_sizes sizes{};
    const auto &dst = w.packed.dst;
    if (!model10_storage(w.profile.raster, dst, sizes)) return false;
    const span fixed[] = {region(w.packed.owner, 1), region(&w, 1), region(&b, 1),
                          region(dst.y, sizes.y_bytes), region(dst.uv, sizes.uv_bytes)};
    if (!disjoint(fixed)) return false;
    span used[8]{};
    unsigned n = 0;
    // Input covers two to four lines. Exclude overlap even between the
    // two split planes of the same line. Padding outside capacity is unused.
    for (unsigned i = 0; i < b.count; ++i) {
        const auto &l = b.lines[i];
        const span line[] = {region(l.even.data, (w.profile.storage.w + 1U) / 2U),
                             region(l.odd.data, w.profile.storage.w / 2U)};
        for (const auto &s : line) {
            for (const auto &f : fixed)
                if (!disjoint<2>({s, f})) return false;
            for (unsigned j = 0; j < n; ++j)
                if (!disjoint<2>({s, used[j]})) return false;
            used[n++] = s;
        }
    }
    return true;
}
} // namespace bayer
