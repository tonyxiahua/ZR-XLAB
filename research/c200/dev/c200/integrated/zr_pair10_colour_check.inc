// Compile-time cross-checks. No linked test harness, file or camera input.
// Compare every output byte against the existing plane-at-a-time pipeline,
// then check twelve small fields against an independent colour reference.
namespace {
namespace paired_colour {
using pair_checks::key;
using pair_checks::control;
using pair_checks::both_taps;

template <unsigned N>
constexpr bool identical(const uint8_t (&a)[N], const uint8_t (&b)[N]) {
    for (unsigned i = 0; i < N; ++i)
        if (a[i] != b[i]) return false;
    return true;
}

template <unsigned W, unsigned H>
struct destination {
    static constexpr unsigned pitch = (W + 2U) / 3U * 4U + 4U;
    static constexpr unsigned space = pitch * (H + 2U);
    uint8_t y[space + 1], uv[space / 2U + 1];
    constexpr zr_model10_surface reset(uint8_t fill) {
        for (auto &v : y) v = fill;
        for (auto &v : uv) v = fill;
        zr_model10_surface d{y, uv, space, space / 2U, pitch, H + 2U};
        zr_model10_sizes n{};
        if (model10_storage({W, H}, d, n)) clear_padding(d, {W, H}, n);
        y[space] = 47;
        uv[space / 2U] = 53;
        return d;
    }
    constexpr bool equal_to(const destination &d) const {
        return y[space] == 47 && uv[space / 2U] == 53 && identical(y, d.y) && identical(uv, d.uv);
    }
};

template <unsigned W, unsigned H, bool Trial = false>
constexpr bool compare(unsigned origin) {
    static_assert(W >= 2 && H >= 2 && W % 2 == 0 && H % 2 == 0);
    constexpr zr_size size{W, H};
    auto p = pair_checks::settings(size, origin);
    auto ref = control(size, true), c = control(size, true);
    if (Trial) c.activity = ref.activity = ZR_RECORDING_D65;
    const auto streamed = cine::choose<encode_quad>(c, &tables);
    const auto stored = cine::choose<encode_quad>(ref, &tables);
    zr_pair10_writer w{};
    int32_t scratch[4 * W + 2]{};
    scratch[0] = -871;
    scratch[4 * W + 1] = -991;
    if (!pair10::profile_ok(c, key, p, 4U * W)) return false;
    pair_checks::start(c, w, p, scratch + 1);
    destination<W, H> out{}, baseline{};
    w.sensor.packed.dst = out.reset(0x43);
    // The reference uses a stored, cropped mosaic. Only input metadata
    // changes between the two paths. Active pixels have the same phase.
    auto pp = p.colour;
    pp.storage = size;
    pp.x = pp.y = 0;
    pp.stored_first = pp.first;
    zr_bayer10_writer reference{};
    bayer_checks::open_frame(ref, reference, pp);
    reference.packed.dst = baseline.reset(0xb7);
    bayer_checks::mosaic<H, W / 2> full{};
    zr_gain_counts counts{};
    for (unsigned row = 0; row < H; ++row) {
        both_taps<W / 2> samples{};
        const auto line = samples.describe(row, origin);
        for (unsigned parity = 0; parity < 2; ++parity) {
            const auto &l = line.low[parity], &h = line.high[parity];
            const auto &g = p.gain[unsigned(l.site) - 1U];
            for (unsigned j = 0; j < W / 2; ++j) {
                const unsigned x = j * 2 + parity;
                const unsigned signal = (x * 221U + 367U * row + 41U * row * x) % 2333U;
                samples.low[parity][j] = static_cast<uint16_t>(signal + g.black_low);
                samples.high[parity][j] = static_cast<uint16_t>(signal * 4U + g.black_high + 3U);
            }
            if (!admit_plane(&ref, key.generation, l, ZR_GAIN_Q16) ||
                !paired(l, h, g.site)) return false;
            zr_gain_counts n{};
            gain_plane(g, l.pixels, h.pixels, full.pixels[row][parity], W / 2, n);
            counts.high += n.high;
            counts.mixed += n.mixed;
            counts.low += n.low;
            counts.clipped += n.clipped;
            accept_plane(ref.progress, l);
        }
        if (!pair10::accepts(w, line) || !pair10::consume(w, line, streamed) ||
            pair10::accepts(w, line)) return false;
        const bool last = row + 1U == H;
        const unsigned expected_rows = last ? H : 2U * (row / 2U);
        if (c.progress.colour_rows != expected_rows || c.progress.colour_column ||
            ready(&c, key.generation, key.frame) != last ||
            c.progress.merged_planes != 2U * (row + 1U) ||
            w.sensor.packed.next != W * expected_rows / 2U) return false;
    }
    if (scratch[0] != -871 || scratch[4 * W + 1] != -991 ||
        counts.high != w.totals.high || counts.mixed != w.totals.mixed ||
        counts.low != w.totals.low || counts.clipped != w.totals.clipped ||
        counts.high + counts.mixed + counts.low + counts.clipped != W * H) return false;
    if (W >= 64 && (!counts.high || !counts.mixed || !counts.low || !counts.clipped)) return false;
    // Use a different tile boundary (38 rather than 64), forcing different
    // carry positions while retaining exactly the same continuous raster.
    for (uint16_t row = 0; row < H; row += 2)
        for (uint16_t x = 0; x < W; x += 38) {
            const auto n = static_cast<uint16_t>(W - x < 38 ? W - x : 38);
            auto b = full.block(pp, {row, x, n});
            for (unsigned i = 0; i < b.count; ++i) {
                auto &l = b.lines[i];
                const unsigned phase = (l.row % 2U) * 2U;
                l.even.site = static_cast<zr_site>((phase ^ origin) + 1U);
                l.odd.site = static_cast<zr_site>(((phase + 1U) ^ origin) + 1U);
            }
            if (!bayer_checks::valid_block(reference, b) || !bayer::develop(reference, b) ||
                !write_model10_pixels(reference.packed, bayer::tile(reference, b), stored))
                return false;
        }
    return ready(&ref, key.generation, key.frame) && out.equal_to(baseline);
}

constexpr bool chart() {
    using namespace bayer_reference;
    constexpr zr_size size{2, 2};
    auto p = pair_checks::settings(size, 0);
    p.colour = example(size, true);
    for (unsigned i = 0; i < 4; ++i)
        p.gain[i] = {static_cast<zr_site>(i + 1), black, clip, black, clip, 2000, 3500, 16384};
    unsigned mismatches = 0;
    for (const auto colour : patches) {
        auto c = control(size, true);
        zr_pair10_writer w{};
        int32_t scratch[8]{};
        if (!pair10::profile_ok(c, key, p, 8)) return false;
        pair_checks::start(c, w, p, scratch);
        uint8_t y[8]{}, uv[4]{};
        w.sensor.packed.dst = {y, uv, sizeof(y), sizeof(uv), 4, 2};
        for (unsigned row = 0; row < 2; ++row) {
            both_taps<1> samples{};
            for (unsigned i = 0; i < 2; ++i) {
                const double v = scalar(colour, 2 * row + i);
                samples.low[i][0] = quantize(v);
                samples.high[i][0] = quantize(4. * v);
            }
            const auto line = samples.describe(row, 0);
            if (!pair10::accepts(w, line) || !pair10::consume(w, line, encode_quad)) return false;
        }
        const auto q = analytic(colour, true);
        if (!ready(&c, key.generation, key.frame) || field10(uv, 0) != q.cb || q.cb != colour.cb ||
            field10(uv, 1) != q.cr || q.cr != colour.cr) return false;
        for (unsigned j = 0; j < 4; ++j) {
            const auto sample = field10(y + 4U * (j / 2U), j % 2U);
            if (sample != q.y[j]) return false;
            if (sample != colour.y) {
                if (colour.y != 384 || sample != 385) return false;
                ++mismatches;
            }
        }
    }
    return mismatches == 1;
}
static_assert(chart());
static_assert(compare<2, 2>(0) && compare<4, 4>(2));
static_assert(compare<10, 6>(3) && compare<12, 8>(1));
static_assert(compare<70, 10>(0));
static_assert(compare<70, 10>(1));
static_assert(compare<70, 10>(2));
static_assert(compare<70, 10>(3));
static_assert(compare<130, 6>(2));
} // namespace paired_colour
} // namespace
