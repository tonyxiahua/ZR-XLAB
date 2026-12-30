// Each plane is fused and normalized in the same loop. Only normalized
// active rows survive the call. No caller-supplied "merged" pixels enter
// this path. Descriptor checks deliberately precede all writes.
namespace pair10 {
constexpr bool taps_valid(const zr_pair10_profile &p) {
    for (unsigned i = 0; i < 4; ++i) {
        const auto &g = p.gain[i];
        if (unsigned(g.site) != i + 1U || !calibrated(g) ||
            (unsigned(g.clip_low - g.black_low) << 16U) > p.colour.ceiling_q16[i]) return false;
    }
    return true;
}
constexpr bool profile_ok(const zr_control &c, zr_bayer_key k, const zr_pair10_profile &p,
                          uint32_t words) {
    if (c.request.dual_readout != 1 || !bayer::can_start(c, p.colour, k) ||
        (c.progress.integration && c.progress.first_site != p.colour.first) ||
        words < 4U * p.colour.raster.w) return false;
    return taps_valid(p);
}

constexpr void bind(zr_pair10_writer &w, const zr_pair10_profile &p, zr_bayer_key k,
                    int32_t *scratch, uint32_t words) {
    bayer::bind(w.sensor, p.colour, k);
    w.sensor.packed.owner->progress.model10 = paired_input;
    for (unsigned i = 0; i < 4; ++i) w.gain[i] = p.gain[i];
    w.rows = scratch;
    w.words = words;
    w.totals = {};
}

// With r input rows already consumed, all complete pairs with a real
// lower neighbour have been emitted. The final pair is handled separately.
constexpr unsigned emitted(unsigned r) { return r ? (r - 1U) & ~1U : 0U; }
constexpr bool row_ok(const zr_pair10_writer &w, const zr_pair10_line &line, zr_frame_progress next) {
    const auto &s = w.sensor;
    const auto &k = s.key;
    const auto size = s.profile.raster;
    const unsigned row = next.merged_planes / 2U;
    for (unsigned i = 0; i < 2; ++i) {
        const auto &lo = line.low[i];
        const auto &hi = line.high[i];
        const auto site = bayer::phase(s.profile.first, row, i);
        if (!in_order(next, size, lo) || lo.frame != k.frame ||
            lo.integration != k.integration || lo.exposure_ns != k.exposure_ns ||
            unsigned(lo.site) != site + 1U || !paired(lo, hi, w.gain[site].site) ||
            !lo.pixels || !hi.pixels) return false;
        accept_plane(next, lo);
    }
    return true;
}
constexpr bool accepts(const zr_pair10_writer &w, const zr_pair10_line &line) {
    const auto &s = w.sensor;
    const auto &pack = s.packed;
    const auto *c = pack.owner;
    const auto &k = s.key;
    if (!bayer::same(k, line.key) || pack.generation != k.generation || pack.frame != k.frame ||
        !current(c, k.generation, k.frame) || !w.rows ||
        c->progress.model10 != paired_input || !bayer::config(*c, s.profile, k)) return false;
    const auto size = s.profile.raster;
    auto next = c->progress;
    const unsigned row = next.merged_planes / 2U;
    if (row >= size.h || (next.merged_planes & 1U) || w.words < 4U * size.w ||
        next.colour_column || next.colour_rows != emitted(row) ||
        pack.next != (next.colour_rows / 2U) * size.w) return false;
    return row_ok(w, line, next);
}

bool buffers(const zr_pair10_writer &w, const zr_pair10_line &line) {
    const auto &dst = w.sensor.packed.dst;
    zr_model10_sizes sizes{};
    const auto size = w.sensor.profile.raster;
    const auto n = size.w / 2U;
    return model10_storage(size, dst, sizes) &&
           disjoint<10>({region(&w, 1), region(w.sensor.packed.owner, 1), region(&line, 1),
                         region(w.rows, w.words), region(dst.y, dst.y_bytes), region(dst.uv, dst.uv_bytes),
                         region(line.low[0].pixels, n), region(line.high[0].pixels, n),
                         region(line.low[1].pixels, n), region(line.high[1].pixels, n)});
}

constexpr unsigned slot(unsigned y, unsigned width) { return (y & 3U) * width; }
constexpr void ingest(zr_pair10_writer &w, const zr_pair10_line &line) {
    auto &state = w.sensor.packed.owner->progress;
    const auto width = w.sensor.profile.raster.w;
    int32_t *dst = w.rows + slot(line.low[0].row, width);
    for (unsigned parity = 0; parity < 2; ++parity) {
        const auto &lo = line.low[parity];
        const auto &hi = line.high[parity];
        const unsigned i = unsigned(lo.site) - 1U;
        const auto &cal = w.gain[i];
        // Profile validation bounds both endpoints of every blend by
        // ceiling_q16. No lower-precision intermediate or extra rounding.
        for (unsigned x = 0; x < lo.samples; ++x) {
            const auto value = fuse<true>(cal, {lo.pixels[x], hi.pixels[x]}, w.totals);
            dst[2U * x + parity] = bayer::scaled(w.sensor, i, value);
        }
        accept_plane(state, lo);
    }
}

constexpr void window(zr_pair10_writer &w, position tile) {
    const unsigned x = tile.column, y = tile.row, width = tile.width;
    const auto size = w.sensor.profile.raster;
    for (unsigned r = 0; r < 4; ++r) {
        const unsigned sample_row = bayer::mirror(y + r, size.h);
        const auto *src = w.rows + slot(sample_row, size.w);
        auto &dst = w.sensor.window[r];
        dst[0] = src[bayer::mirror(x, size.w)];
        for (unsigned j = 0; j < width; ++j) dst[j + 1] = src[x + j];
        dst[width + 1U] = src[bayer::mirror(x + width + 1U, size.w)];
    }
    bayer::render(w.sensor, width);
}

// Called only after accepts() and storage checks. At most one output pair
// becomes available on a single input row (including height two).
template <typename Encoder>
constexpr bool consume(zr_pair10_writer &w, const zr_pair10_line &line, Encoder encode_block) {
    auto &s = w.sensor;
    auto &c = *s.packed.owner;
    ingest(w, line);
    const auto size = s.profile.raster;
    const auto y = c.progress.colour_rows;
    if (c.progress.merged_planes / 2U < bayer::end(y, size.h)) return true;
    for (unsigned x = 0; x < size.w; x += ZR_BAYER_TILE_WIDTH) {
        const unsigned remaining = size.w - x;
        const unsigned width = remaining < ZR_BAYER_TILE_WIDTH ? remaining : ZR_BAYER_TILE_WIDTH;
        const zr_linear_tile tile{s.rgb, 2U * width, static_cast<uint16_t>(y),
                                  static_cast<uint16_t>(x), static_cast<uint16_t>(width)};
        if (!model10_order(s.packed, s.key.generation, s.key.frame, tile, paired_input)) {
            flush(c);
            return false;
        }
        window(w, {tile.row, tile.column, tile.width});
        if (!write_model10_pixels(s.packed, tile, encode_block)) return false;
    }
    return true;
}
} // namespace pair10
