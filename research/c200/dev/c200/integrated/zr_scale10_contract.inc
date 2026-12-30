// Constant evaluation only. Geometry does not identify a capture mode.
namespace reduction_checks {
using pair_checks::key;
using pair_checks::both_taps;
using pair_checks::control;
using pair_checks::settings;

constexpr bool sweep(unsigned src, unsigned dst) {
    const unsigned g = scale10::gcd(src, dst);
    zr_scale10_writer w{};
    w.numerator = static_cast<uint16_t>(src / g);
    w.denominator = static_cast<uint16_t>(dst / g);
    // Reconstruct intervals in the original, unreduced integer grid.
    unsigned col = 0, covered = 0, boundaries = 0;
    for (unsigned i = 0; i < src; ++i) {
        const auto p = scale10::coverage(w, i);
        if (p.output != col || (p.weight + p.left) * g != dst ||
            covered + p.weight * g > src || !p.weight) return false;
        covered += p.weight * g;
        if (p.completes != (covered == src)) return false;
        if (p.completes) {
            ++col;
            covered = p.left * g;
            if (p.left) ++boundaries;
        } else if (p.left) return false;
        if (col * src + covered != (i + 1U) * dst) return false;
    }
    return col == dst && !covered && boundaries == dst - g;
}
constexpr bool shape(zr_size src, zr_size dst, unsigned n, unsigned d) {
    return scale10::reduction(src, dst) && scale10::gcd(src.w, dst.w) * n == src.w &&
           scale10::gcd(src.w, dst.w) * d == dst.w &&
           scale10::gcd(src.h, dst.h) * n == src.h && scale10::gcd(src.h, dst.h) * d == dst.h;
}
constexpr bool geometry() {
    using scale10::reduction;
    return !reduction({6048, 4032}, {3840, 2160}) && !reduction({6048, 3402}, {4032, 2688}) &&
           !reduction({3984, 2240}, {3840, 2160}) && !reduction({1920, 1080}, {3840, 2160}) &&
           !reduction({5376, 3024}, {5376, 3024}) && !reduction({18, 16}, {9, 8}) &&
           !reduction({0, 0}, {0, 0}) && !reduction({6, 4}, {0, 0}) &&
           shape({6048, 3402}, {5376, 3024}, 9, 8) && shape({6048, 3402}, {3840, 2160}, 63, 40) &&
           shape({6048, 3402}, {1920, 1080}, 63, 20) && shape({5376, 3024}, {3840, 2160}, 7, 5) &&
           shape({5376, 3024}, {1920, 1080}, 14, 5) && shape({4032, 2268}, {3840, 2160}, 21, 20) &&
           shape({3840, 2160}, {1920, 1080}, 2, 1) &&
           shape({6048, 4032}, {4032, 2688}, 3, 2);
}

constexpr bool rounding() {
    using scale10::divide;
    constexpr int64_t n = 32767, area = n * n;
    return divide(int64_t{INT32_MIN} * area, area) == INT32_MIN &&
           divide(int64_t{INT32_MAX} * area, area) == INT32_MAX &&
           divide(-2, 4) == -1 && divide(2, 4) == 1 && divide(1, 4) == 0 &&
           divide(-1, 4) == 0 && divide(-4, 9) == 0 && divide(5, 9) == 1 &&
           divide(4, 9) == 0 && divide(-5, 9) == -1;
}


constexpr void prepare(zr_control &c, zr_scale10_writer &w, const zr_pair10_profile &p,
                       zr_scale10_memory memory, zr_model10_surface dst) {
    c.frame = key.frame;
    c.progress.open = 1;
    w.input.sensor.packed = {&c, key.generation, key.frame, dst, 0, {}};
    scale10::bind(w, p, key, memory);
}

constexpr bool inputs() {
    constexpr zr_size src{12, 8}, dst{6, 4};
    auto c = control(src, true);
    c.initial.master = dst;
    auto p = settings(src, 1);
    zr_scale10_writer w{};
    int32_t rows[48]{};
    zr_scale10_column cols[6]{};
    zr_scale10_memory m{rows, 48, cols, 6};
    if (!scale10::usable(c, p, key, m) || pair10::profile_ok(c, key, p, 48)) return false;
    c.request.full_height = 1;
    if (scale10::usable(c, p, key, m)) return false;
    c.request.full_height = 0;
    --m.words;
    if (scale10::usable(c, p, key, m)) return false;
    ++m.words;
    --m.count;
    if (scale10::usable(c, p, key, m)) return false;
    ++m.count;
    auto bad = p;
    ++bad.colour.format_id;
    if (scale10::usable(c, bad, key, m)) return false;
    bad = p;
    bad.gain[2].high_to_low_q16 = 65536;
    if (scale10::usable(c, bad, key, m)) return false;
    bad = p;
    bad.colour.to_rwg_q20[0][0] = 0;
    if (scale10::usable(c, bad, key, m)) return false;
    c.initial.master = {6, 6};
    if (scale10::usable(c, p, key, m)) return false;
    c.initial.master = dst;
    c.progress.integration = key.integration + 1U;
    c.progress.first_site = ZR_SITE_B;
    if (scale10::usable(c, p, key, m)) return false;
    c.progress.first_site = p.colour.first;
    if (!scale10::usable(c, p, key, m)) return false;
    c.progress.integration = key.integration;
    if (scale10::usable(c, p, key, m)) return false;
    c.progress.integration = 0;
    c.initial.simultaneous_taps = 0;
    if (scale10::usable(c, p, key, m)) return false;
    c.initial.simultaneous_taps = 1;
    c.initial.isp_accepts_gain_q16 = 0;
    if (scale10::usable(c, p, key, m)) return false;
    c.initial.isp_accepts_gain_q16 = 1;
    prepare(c, w, p, m, {});
    const both_taps<6> data{};
    const auto line = data.describe(0, 1);
    if (!scale10::accepts(w, line) || pair10::accepts(w.input, line) ||
        admit_plane(&c, key.generation, line.low[0], ZR_GAIN_Q16)) return false;
    auto wrong = line;
    ++wrong.key.calibration;
    if (scale10::accepts(w, wrong)) return false;
    wrong = line;
    ++wrong.key.integration;
    if (scale10::accepts(w, wrong)) return false;
    wrong = line;
    ++wrong.key.exposure_ns;
    if (scale10::accepts(w, wrong)) return false;
    wrong = line;
    ++wrong.high[1].exposure_ns;
    if (scale10::accepts(w, wrong)) return false;
    --w.count;
    if (scale10::accepts(w, line)) return false;
    ++w.count;
    ++w.denominator;
    if (scale10::accepts(w, line)) return false;
    --w.denominator;
    // A ratio that is numerically equivalent but expressed in different
    // units would corrupt any partly accumulated column.
    w.numerator *= 2U;
    w.denominator *= 2U;
    if (scale10::accepts(w, line)) return false;
    w.numerator /= 2U;
    w.denominator /= 2U;
    --w.input.words;
    if (scale10::accepts(w, line)) return false;
    ++w.input.words;
    ++w.received;
    if (scale10::accepts(w, line)) return false;
    --w.received;
    ++c.progress.colour_rows;
    if (scale10::accepts(w, line)) return false;
    --c.progress.colour_rows;
    ++w.input.sensor.packed.next;
    if (scale10::accepts(w, line)) return false;
    --w.input.sensor.packed.next;
    c.progress.model10 = paired_input;
    return !scale10::accepts(w, line);
}

constexpr bool lower_neighbour() {
    auto c = control({12, 8}, true);
    c.initial.master = {6, 4};
    c.progress.model10 = scaled_input;
    c.progress.merged_planes = 8;
    if (next_tile(c, {0, 0, 6})) return false;
    c.progress.merged_planes = 10;
    if (!next_tile(c, {0, 0, 6})) return false;
    c.progress.merged_planes = 11;
    if (next_tile(c, {0, 0, 6})) return false;
    c.progress.merged_planes = 10;
    c.progress.model10 = paired_input;
    if (next_tile(c, {0, 0, 6})) return false;
    c.progress.model10 = scaled_input;
    c.progress.colour_rows = 2;
    c.progress.merged_planes = 15;
    if (next_tile(c, {2, 0, 6})) return false;
    c.progress.merged_planes = 16;
    if (!next_tile(c, {2, 0, 6})) return false;
    c.progress.merged_planes = 18;
    return !next_tile(c, {2, 0, 6});
}

constexpr bool retry_and_fail(bool invalidate_cursor) {
    constexpr zr_size src{6, 4}, dst{3, 2};
    auto c = control(src, false);
    c.initial.master = dst;
    auto p = settings(src, 0);
    p.colour.source = ZR_SINGLE_Q16;
    int32_t rows[24]{};
    zr_scale10_column cols[4]{};
    const zr_scale10_memory mem{rows, 24, cols, 4};
    if (scale10::usable(c, p, key, mem)) return false;
    constexpr zr_size in{4, 4};
    c = control(in, false);
    c.initial.master = {2, 2};
    p = settings(in, 3);
    p.colour.source = ZR_SINGLE_Q16;
    if (!scale10::usable(c, p, key, mem)) return false;
    zr_scale10_writer w{};
    uint8_t y[8]{}, uv[4]{};
    prepare(c, w, p, mem, {y, uv, sizeof(y), sizeof(uv), 4, 2});
    bayer_checks::mosaic<8, 4> data{};
    const auto reject = [](auto...) { return ZR_LOG_REJECT; };
    const both_taps<2> bad{};
    if (scale10::accepts(w, bad.describe(0, 3))) return false;
    auto upper = data.block(p.colour, {0, 0, 4});
    auto &l = upper.lines[0];
    if (!scale10::accepts(w, l) || scale10::accepts(w, upper.lines[1])) return false;
    --l.odd.count;
    if (scale10::accepts(w, l)) return false;
    ++l.odd.count;
    ++l.key.exposure_ns;
    if (scale10::accepts(w, l)) return false;
    --l.key.exposure_ns;
    // The last active pixel is in the even physical plane. A bad sample
    // can dirty the unused slot but must not commit this row.
    data.pixels[3][0][3] = UINT32_MAX;
    if (scale10::consume(w, l, reject) || w.received || c.progress.colour_rows) return false;
    data.pixels[3][0][3] = 0;
    for (unsigned i = 0; i < 3; ++i) {
        const auto &src_line = upper.lines[i];
        if (!scale10::accepts(w, src_line) || !scale10::consume(w, src_line, reject) ||
            scale10::accepts(w, src_line) || ready(&c, key.generation, key.frame)) return false;
    }
    const auto lower = data.block(p.colour, {2, 0, 4});
    const auto &last = lower.lines[2];
    if (!scale10::accepts(w, last)) return false;
    // Force a failure inside the reducer before the encoder is called.
    // It has to invalidate the frame independently of the encoder.
    if (invalidate_cursor) ++w.input.sensor.packed.next;
    return !scale10::consume(w, last, reject) &&
           c.activity == ZR_FLUSHING && !c.progress.open &&
           !ready(&c, key.generation, key.frame);
}
static_assert(inputs());
static_assert(lower_neighbour());
static_assert(retry_and_fail(false));
static_assert(retry_and_fail(true));

static_assert(geometry() && rounding());
static_assert(sweep(6048, 5376) && sweep(3402, 3024));
static_assert(sweep(6048, 3840) && sweep(3402, 2160));
static_assert(sweep(6048, 1920) && sweep(3402, 1080));
static_assert(sweep(5376, 3840) && sweep(3024, 2160));
static_assert(sweep(5376, 1920) && sweep(3024, 1080));
static_assert(sweep(4032, 3840) && sweep(2268, 2160));
static_assert(sweep(3840, 1920) && sweep(2160, 1080));
static_assert(sweep(6048, 4032) && sweep(4032, 2688));
} // namespace reduction_checks
