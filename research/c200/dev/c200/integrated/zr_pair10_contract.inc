// Compile-only data. Active coordinates begin at the first selected site,
// even when the sensor storage has nonzero margins.
namespace pair_checks {
using bayer_checks::control;
using bayer_checks::key;

constexpr zr_pair10_profile settings(zr_size size, unsigned origin) {
    zr_pair10_profile p{};
    auto &s = p.colour;
    s = bayer_checks::profile(size, true);
    s.storage = {static_cast<uint16_t>(size.w + 4), static_cast<uint16_t>(size.h + 4)};
    s.x = static_cast<uint16_t>(2U + origin % 2U);
    s.y = static_cast<uint16_t>(2U + origin / 2U);
    s.first = static_cast<zr_site>(1U + origin);
    for (unsigned i = 0; i < 4; ++i) {
        // Different gains, thresholds and black levels at each site.
        auto &g = p.gain[i];
        g = {static_cast<zr_site>(i + 1U), static_cast<uint16_t>(40 + i * 17), 1940,
             static_cast<uint16_t>(90 + i * 33), 4000, static_cast<uint16_t>(640 + i * 51),
             static_cast<uint16_t>(2300 + 17 * i), 12345U + i * 2222U};
        s.unity_q16[i] = (2000U + 33U * i) << 16U;
        s.ceiling_q16[i] = unsigned(g.clip_low - g.black_low) << 16U;
    }
    return p;
}
constexpr bool prerequisites() {
    constexpr zr_size size{6048, 4032};
    constexpr unsigned n = 24192;
    auto c = control(size, true);
    c.request.full_height = 1;
    auto p = settings(size, 3);
    if (!pair10::profile_ok(c, key, p, n) || pair10::profile_ok(c, key, p, n - 1U)) return false;
    c.progress.integration = 8;
    c.progress.first_site = ZR_SITE_GR;
    if (pair10::profile_ok(c, key, p, n)) return false;
    c.progress.first_site = ZR_SITE_B;
    if (!pair10::profile_ok(c, key, p, n)) return false;
    c.progress.integration = key.integration;
    if (pair10::profile_ok(c, key, p, n)) return false;
    c.progress.integration = 0;
    auto single = control(size, false);
    auto single_settings = p;
    single_settings.colour.source = ZR_SINGLE_Q16;
    if (pair10::profile_ok(single, key, single_settings, n)) return false;
    c.initial.simultaneous_taps = 0;
    if (pair10::profile_ok(c, key, p, n)) return false;
    c.initial.simultaneous_taps = 1;
    c.initial.isp_accepts_gain_q16 = 0;
    if (pair10::profile_ok(c, key, p, n)) return false;
    c.initial.isp_accepts_gain_q16 = 1;
    ++p.colour.calibration;
    if (pair10::profile_ok(c, key, p, n)) return false;
    --p.colour.calibration;
    for (unsigned i = 0; i < 4; ++i) {
        auto bad = p;
        bad.gain[i].site = p.gain[(i + 1U) % 4].site;
        if (pair10::profile_ok(c, key, bad, n)) return false;
        bad = p;
        bad.gain[i].high_to_low_q16 = 65536;
        if (pair10::profile_ok(c, key, bad, n)) return false;
        bad = p;
        --bad.colour.ceiling_q16[i];
        if (pair10::profile_ok(c, key, bad, n)) return false;
    }
    // This is an illustrative mode. It does not assert a base ISO on HEVC.
    c.request.base = ZR_BASE_HIGH;
    c.initial.iso.observed_base = 5000;
    p.colour.base_iso = 800;
    if (pair10::profile_ok(c, key, p, n)) return false;
    p.colour.base_iso = 5000;
    return pair10::profile_ok(c, key, p, n);
}

template <unsigned Half>
struct both_taps {
    uint16_t low[2][Half], high[2][Half];
    constexpr zr_pair10_line describe(unsigned row, unsigned origin) const {
        const auto plane = [=](unsigned i, zr_tap tap) {
            const auto site = static_cast<zr_site>(1U + (origin ^ (2U * (row % 2U) + i)));
            const auto *v = tap == ZR_TAP_LOW ? low[i] : high[i];
            return zr_readout{key.frame, key.integration, key.exposure_ns, row, i, Half, tap, site, v};
        };
        return {key, {plane(0, ZR_TAP_LOW), plane(1, ZR_TAP_LOW)},
                     {plane(0, ZR_TAP_HIGH), plane(1, ZR_TAP_HIGH)}};
    }
};
constexpr void start(zr_control &c, zr_pair10_writer &w, const zr_pair10_profile &p, int32_t *scratch) {
    bayer_checks::open_frame(c, w.sensor, p.colour);
    pair10::bind(w, p, key, scratch, 4U * p.colour.raster.w);
}
constexpr bool line_checks() {
    constexpr zr_size size{4, 6};
    auto c = control(size, true);
    const auto p = settings(size, 1);
    int32_t rows[16]{};
    zr_pair10_writer w{};
    start(c, w, p, rows);
    both_taps<2> samples{};
    const auto good = samples.describe(0, 1);
    if (!pair10::accepts(w, good) || pair10::accepts(w, samples.describe(1, 1)) ||
        pair10::accepts(w, samples.describe(0, 0)) ||
        admit_plane(&c, key.generation, good.low[0], ZR_GAIN_Q16)) return false;
    for (unsigned i = 0; i < 2; ++i) {
        auto bad = good;
        ++bad.high[i].integration;
        if (pair10::accepts(w, bad)) return false;
        bad = good;
        ++bad.low[i].exposure_ns;
        ++bad.high[i].exposure_ns;
        if (pair10::accepts(w, bad)) return false;
        bad = good;
        ++bad.low[i].frame;
        ++bad.high[i].frame;
        if (pair10::accepts(w, bad)) return false;
        bad = good;
        ++bad.low[i].integration;
        ++bad.high[i].integration;
        if (pair10::accepts(w, bad)) return false;
        bad = good;
        bad.low[i].pixels = nullptr;
        if (pair10::accepts(w, bad)) return false;
        bad = good;
        bad.high[i].pixels = nullptr;
        if (pair10::accepts(w, bad)) return false;
        bad = good;
        --bad.low[i].samples;
        --bad.high[i].samples;
        if (pair10::accepts(w, bad)) return false;
        bad = good;
        bad.high[i].tap = ZR_TAP_LOW;
        if (pair10::accepts(w, bad)) return false;
        bad = good;
        bad.low[i].column = 1U - i;
        bad.high[i].column = 1U - i;
        if (pair10::accepts(w, bad)) return false;
    }
    // Both taps can agree with each other yet belong to another exposure.
    // Change the entire first row, before the per-row progress is established.
    auto bad = good;
    for (unsigned i = 0; i < 2; ++i) {
        ++bad.low[i].integration;
        ++bad.high[i].integration;
    }
    if (pair10::accepts(w, bad)) return false;
    bad = good;
    for (unsigned i = 0; i < 2; ++i) {
        ++bad.low[i].exposure_ns;
        ++bad.high[i].exposure_ns;
    }
    if (pair10::accepts(w, bad)) return false;
    bad = good;
    ++bad.key.calibration;
    if (pair10::accepts(w, bad)) return false;
    bad = good;
    ++bad.key.generation;
    if (pair10::accepts(w, bad)) return false;
    --w.words;
    if (pair10::accepts(w, good)) return false;
    ++w.words;
    ++w.sensor.packed.next;
    if (pair10::accepts(w, good)) return false;
    --w.sensor.packed.next;
    ++c.progress.colour_column;
    if (pair10::accepts(w, good)) return false;
    --c.progress.colour_column;
    c.progress.model10 = bayer::packed_input;
    if (pair10::accepts(w, good) ||
        !admit_plane(&c, key.generation, good.low[0], ZR_GAIN_Q16)) return false;
    c.progress.model10 = paired_input;
    if (c.progress.merged_planes || c.progress.integration || !pair10::accepts(w, good)) return false;
    pair10::ingest(w, good);
    if (pair10::accepts(w, good) || !pair10::accepts(w, samples.describe(1, 1))) return false;
    flush(c);
    return !pair10::accepts(w, samples.describe(1, 1));
}

constexpr bool discard_on_rejection() {
    constexpr zr_size size{2, 2};
    auto c = control(size, true);
    const auto p = settings(size, 0);
    int32_t rows[8]{};
    uint8_t y[8]{}, uv[4]{};
    zr_pair10_writer w{};
    start(c, w, p, rows);
    w.sensor.packed.dst = {y, uv, sizeof(y), sizeof(uv), 4, 2};
    both_taps<1> samples{};
    auto reject = [](auto...) { return ZR_LOG_REJECT; };
    const auto a = samples.describe(0, 0), b = samples.describe(1, 0);
    return pair10::accepts(w, a) && pair10::consume(w, a, reject) &&
           !ready(&c, key.generation, key.frame) &&
           pair10::accepts(w, b) && !pair10::consume(w, b, reject) &&
           c.activity == ZR_FLUSHING && !c.progress.open &&
           !ready(&c, key.generation, key.frame);
}
static_assert(prerequisites());
static_assert(line_checks());
static_assert(discard_on_rejection());
} // namespace pair_checks
