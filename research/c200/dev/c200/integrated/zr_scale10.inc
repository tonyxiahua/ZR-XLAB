// Reduce only the measured active raster. Filenames, lenses and requested
// movie dimensions never identify the rows the camera has actually read.
namespace scale10 {
constexpr bool reduction(zr_size src, zr_size dst) {
    return even(src) && even(dst) && dst.w < src.w && dst.h < src.h &&
           unsigned{src.w} * dst.h == unsigned{src.h} * dst.w;
}
constexpr unsigned gcd(unsigned a, unsigned b) {
    while (b) {
        const auto rem = a % b;
        a = b;
        b = rem;
    }
    return a;
}
constexpr bool usable(const zr_control &c, const zr_pair10_profile &p, zr_bayer_key k,
                      zr_scale10_memory mem) {
    const auto &src = p.colour;
    return !c.request.full_height && bayer::source_ok(c, src, k) &&
           reduction(src.raster, c.initial.master) && bayer::ranges_ok(src) &&
           k.integration != c.progress.integration &&
           (!c.progress.integration || c.progress.first_site == src.first) &&
           (!c.request.dual_readout || pair10::taps_valid(p)) &&
           mem.rows && mem.words >= 4U * src.raster.w &&
           mem.columns && mem.count >= c.initial.master.w;
}
constexpr void bind(zr_scale10_writer &w, const zr_pair10_profile &p, zr_bayer_key k,
                    zr_scale10_memory mem) {
    auto &in = w.input;
    auto &c = *in.sensor.packed.owner;
    if (c.request.dual_readout) {
        pair10::bind(in, p, k, mem.rows, mem.words);
    } else {
        bayer::bind(in.sensor, p.colour, k);
        in.rows = mem.rows;
        in.words = mem.words;
        in.totals = {};
    }
    c.progress.model10 = scaled_input;
    const auto src = p.colour.raster;
    const auto dst = c.initial.master;
    const unsigned d = gcd(src.w, dst.w);
    w.numerator = static_cast<uint16_t>(src.w / d);
    w.denominator = static_cast<uint16_t>(dst.w / d);
    w.columns = mem.columns;
    w.count = mem.count;
    w.received = 0;
    for (unsigned x = 0; x < dst.w; ++x) w.columns[x] = {};
}

// For N:D reduction every input pixel spans D units per axis, and every
// output pixel spans N. Only the final integral is rounded, including for
// negative RGB excursions. Even input dimensions give N <= 32767. The
// largest possible accumulator magnitude is 2^31 * N^2, below 2^61.
struct sum {
    int64_t r, g, b;
};
constexpr void add(sum &s, zr_linear_rgb v, unsigned weight) {
    s.r += int64_t{v.r} * weight;
    s.g += int64_t{v.g} * weight;
    s.b += int64_t{v.b} * weight;
}
constexpr int32_t divide(int64_t n, int64_t area) {
    return static_cast<int32_t>((n + (n < 0 ? -area / 2 : area / 2)) / area);
}
struct band {
    unsigned output, weight, left;
    bool completes;
};
constexpr band coverage(const zr_scale10_writer &w, unsigned y) {
    const unsigned n = w.numerator, d = w.denominator;
    const unsigned pos = y * d;
    const unsigned room = n - pos % n;
    const unsigned use = room < d ? room : d;
    return {pos / n, use, d - use, use == room};
}

// Two consecutive input lines can close at most two destination rows,
// hence at most one odd row. Save its predecessor before an even successor
// can reuse the per-column slot.
struct output_pair { zr_linear_rgb &top, &bottom; };
constexpr bool accumulate(zr_scale10_column &col, sum v, band b, int64_t area, output_pair out) {
    col.r += v.r * b.weight;
    col.g += v.g * b.weight;
    col.b += v.b * b.weight;
    if (!b.completes) return false;
    const zr_linear_rgb pixel{divide(col.r, area), divide(col.g, area), divide(col.b, area)};
    col.r = v.r * b.left;
    col.g = v.g * b.left;
    col.b = v.b * b.left;
    if (!(b.output & 1U)) {
        col.top = pixel;
        return false;
    }
    out.top = col.top;
    out.bottom = pixel;
    return true;
}

template <typename Encoder>
constexpr bool reduce(zr_scale10_writer &w, unsigned y, Encoder encode_block) {
    auto &sensor = w.input.sensor;
    auto &pack = sensor.packed;
    auto &c = *pack.owner;
    const auto src = sensor.profile.raster, dst = c.initial.master;
    const unsigned n = w.numerator, d = w.denominator;
    const int64_t area = int64_t{n} * n;
    const band a = coverage(w, y), b = coverage(w, y + 1U);
    const unsigned out_y = c.progress.colour_rows;
    const bool emit = (a.completes && (a.output & 1U)) || (b.completes && (b.output & 1U));
    sum top{}, bottom{};
    unsigned filled = 0, col = 0;
    constexpr unsigned limit = ZR_BAYER_TILE_WIDTH;
    for (unsigned x = 0; x < src.w; x += limit) {
        const unsigned width = src.w - x < limit ? src.w - x : limit;
        pair10::window(w.input, {y, static_cast<uint16_t>(x), static_cast<uint16_t>(width)});
        for (unsigned j = 0; j < width; ++j) {
            const auto t = sensor.rgb[j], u = sensor.rgb[j + width];
            const unsigned used = n - filled < d ? n - filled : d;
            add(top, t, used);
            add(bottom, u, used);
            filled += used;
            if (filled < n) continue;
            if (col >= dst.w) return false;
            const unsigned start = col / limit * limit;
            const unsigned count = dst.w - start < limit ? dst.w - start : limit;
            const unsigned i = col - start;
            auto &v = w.columns[col];
            const output_pair out{w.tile[i], w.tile[i + count]};
            const bool first = accumulate(v, top, a, area, out);
            const bool second = accumulate(v, bottom, b, area, out);
            if ((first || second) != emit || (first && second)) return false;
            if (emit && i + 1U == count) {
                const zr_linear_tile tile{w.tile, 2U * count, static_cast<uint16_t>(out_y),
                                          static_cast<uint16_t>(start), static_cast<uint16_t>(count)};
                if (!model10_order(pack, sensor.key.generation, sensor.key.frame, tile, scaled_input) ||
                    !write_model10_pixels(pack, tile, encode_block)) return false;
            }
            ++col;
            top = bottom = {};
            filled = d - used;
            if (filled) {
                add(top, t, filled);
                add(bottom, u, filled);
            }
        }
    }
    return col == dst.w && !filled && !c.progress.colour_column &&
           c.progress.colour_rows == out_y + (emit ? 2U : 0U);
}

constexpr bool cursor(const zr_scale10_writer &w, zr_bayer_key key, bool dual) {
    const auto &in = w.input;
    const auto &s = in.sensor;
    const auto &p = s.packed;
    const auto *c = p.owner;
    if (!bayer::same(s.key, key) || key.generation != p.generation || key.frame != p.frame ||
        !current(c, key.generation, key.frame) || !in.rows || !w.columns ||
        c->progress.model10 != scaled_input || c->request.dual_readout != unsigned(dual) ||
        !bayer::source_ok(*c, s.profile, key)) return false;
    const auto src = s.profile.raster, dst = c->initial.master;
    const unsigned n = w.numerator, d = w.denominator;
    if (!reduction(src, dst) || !d || d >= n || gcd(n, d) != 1U ||
        n > src.w / 2U || src.w * d != dst.w * n ||
        w.received >= src.h || in.words < 4U * src.w || w.count < dst.w) return false;
    const auto &g = c->progress;
    const unsigned finished = (pair10::emitted(w.received) * d / n) & ~1U;
    if (g.merged_planes != (dual ? w.received * 2U : 0U) || g.colour_column ||
        g.colour_rows != finished || p.next != (finished / 2U) * dst.w) return false;
    return (dual && !w.received) ||
           (g.integration == key.integration && g.exposure_ns == key.exposure_ns &&
            g.first_site == s.profile.first);
}

constexpr bool accepts(const zr_scale10_writer &w, const zr_bayer_line &l) {
    return cursor(w, l.key, false) && bayer::line_ok(l, w.input.sensor, w.received);
}
constexpr bool accepts(const zr_scale10_writer &w, const zr_pair10_line &l) {
    return cursor(w, l.key, true) && pair10::row_ok(w.input, l, w.input.sensor.packed.owner->progress);
}

template <unsigned N>
bool buffers(const zr_scale10_writer &w, const span (&input)[N]) {
    const auto &p = w.input.sensor.packed;
    const auto &d = p.dst;
    zr_model10_sizes n{};
    if (!model10_storage(p.owner->initial.master, d, n)) return false;
    const span fixed[] = {region(&w, 1), region(p.owner, 1), region(w.input.rows, w.input.words),
                          region(w.columns, w.count), region(d.y, d.y_bytes), region(d.uv, d.uv_bytes)};
    if (!disjoint(fixed) || !disjoint(input)) return false;
    for (unsigned i = 0; i < N; ++i) {
        for (const auto &s : fixed)
            if (!disjoint<2>({s, input[i]})) return false;
    }
    return true;
}

constexpr bool ingest(zr_scale10_writer &w, const zr_bayer_line &line) {
    auto &in = w.input;
    const auto &s = in.sensor;
    const auto &p = s.profile;
    int32_t *dst = in.rows + pair10::slot(w.received, p.raster.w);
    for (unsigned x = 0; x < p.raster.w; ++x) {
        const unsigned j = x + p.x;
        const auto &plane = (j & 1U) ? line.odd : line.even;
        const auto i = unsigned(plane.site) - 1U;
        const auto value = plane.data[j / 2U];
        if (value > p.ceiling_q16[i]) return false;
        dst[x] = bayer::scaled(s, i, value);
    }
    return true;
}
constexpr bool ingest(zr_scale10_writer &w, const zr_pair10_line &line) {
    pair10::ingest(w.input, line);
    return true;
}

// After descriptor and alias checks. A failed single-input row may have
// overwritten unused scratch only. Its slot is outside the still-live halo
// and will be entirely replaced before consumption on a retry.
template <typename Line, typename Encoder>
constexpr bool consume(zr_scale10_writer &w, const Line &line, Encoder encode_block) {
    if (!ingest(w, line)) return false;
    const unsigned height = w.input.sensor.profile.raster.h;
    const unsigned start = pair10::emitted(w.received);
    ++w.received;
    if (w.received < bayer::end(start, height)) return true;
    if (!reduce(w, start, encode_block)) {
        flush(*w.input.sensor.packed.owner);
        return false;
    }
    return true;
}
} // namespace scale10
