// Compile-only neutral patches. Nothing in this example calibrates a sensor.
// Each 2x2 patch has identical linear light at all four colour-filter sites.
// Assume its per-site black has already been subtracted by the fusion stage,
// unit white balance, and a neutral axis in linear RWG. Use two arbitrary
// normalization denominators to expose the effect of final 10-bit rounding.
namespace {
struct shadow_result {
    unsigned levels, sum, mismatches, last;
};
template <typename Word>
constexpr bool gain_to_master(uint16_t one, shadow_result wanted) {
    constexpr zr_size size{1024, 2};
    constexpr unsigned n = size.w / 2;
    constexpr zr_gain_output mode = sizeof(Word) == 4 ? ZR_GAIN_Q16 : ZR_GAIN_CODES;
    const unsigned unit = mode == ZR_GAIN_Q16 ? 65536U : 1U;
    zr_control c{};
    c.activity = ZR_RECORDING;
    c.generation = 11;
    c.frame = 42;
    c.progress.open = c.progress.model10 = 1;
    c.initial.master = c.initial.sampled = size;
    c.initial.path = ZR_PATH_H265_10_RECORD;
    c.initial.source = ZR_LINEAR_RWG_Q20;
    c.initial.sink = ZR_SLOG3_CINE_420_FULL_CENTER_BT709;
    c.route = ZR_LOG_APPLY_CINE;
    c.request.dual_readout = 1;
    c.request.gain_output = mode;

    uint16_t low[n]{}, high[n]{};
    Word planes[4][n]{};
    for (unsigned i = 0; i < n; ++i) {
        low[i] = static_cast<uint16_t>(64 + (i + 4) / 8);
        high[i] = static_cast<uint16_t>(96 + i);
    }
    for (unsigned p = 0; p < 4; ++p) {
        const auto site = static_cast<zr_site>(p + 1);
        const zr_gain_calibration cal{site, 64, static_cast<uint16_t>(64 + one), 96,
                                      4095, 2000, 3000, 8192};
        const zr_readout lo{42, 23, 1000000, p / 2, p % 2, n, ZR_TAP_LOW, site, low};
        zr_readout hi = lo;
        hi.tap = ZR_TAP_HIGH;
        hi.pixels = high;
        if (!calibrated(cal) || !paired(lo, hi, cal.site) || !admit_plane(&c, 11, lo, mode))
            return false;
        zr_gain_counts counts{};
        gain_plane(cal, low, high, planes[p], n, counts);
        if (counts.high != n) return false;
        accept_plane(c.progress, lo);
    }

    constexpr uint16_t pitch = 1368;
    uint8_t y[2 * pitch]{}, uv[pitch]{};
    zr_model10_writer w{&c, 11, 42, {y, uv, sizeof(y), sizeof(uv), pitch, 2}, 0, {}};
    zr_model10_sizes sizes{};
    if (!model10_storage(size, w.dst, sizes)) return false;
    const uint64_t norm = uint64_t{one} * unit;
    for (uint16_t col = 0; col < size.w; col += 64) {
        zr_linear_rgb rgb[128]{};
        for (unsigned x = 0; x < 64; x += 2) {
            const unsigned i = (col + x) / 2;
            const auto v = planes[0][i];
            if (planes[1][i] != v || planes[2][i] != v || planes[3][i] != v)
                return false;
            const auto q = static_cast<int32_t>((uint64_t{v} * ZR_LINEAR_ONE + norm / 2) / norm);
            rgb[x] = rgb[x + 1] = rgb[x + 64] = rgb[x + 65] = {q, q, q};
        }
        const zr_linear_tile t{rgb, 128, 0, col, 64};
        if (!model10_order(w, 11, 42, t) || !write_model10_pixels(w, t, encode_quad)) return false;
    }
    if (!ready(&c, 11, 42)) return false;
    shadow_result observed{};
    for (unsigned i = 0; i < n; ++i) {
        const unsigned sample = field10(y, 2 * i);
        const unsigned ideal = static_cast<unsigned>(nearest(code(double(i) / (8U * one))));
        if (sample < observed.last || sample + 1 < ideal || sample > ideal + 1) return false;
        if (sample != observed.last) ++observed.levels;
        if (sample != ideal) ++observed.mismatches;
        observed.last = sample;
        observed.sum += sample;
        for (unsigned x = 2 * i; x < 2 * i + 2; ++x) {
            if (field10(y, x) != sample || field10(y + pitch, x) != sample ||
                field10(uv, x) != 512) return false;
        }
    }
    return field10(y, 0) == 95 && observed.levels == wanted.levels &&
           observed.sum == wanted.sum && observed.last == wanted.last &&
           observed.mismatches == wanted.mismatches;
}
static_assert(gain_to_master<uint16_t>(4000, {65, 75740, 198, 194}));
static_assert(gain_to_master<uint32_t>(4000, {100, 75693, 1, 194}));
static_assert(gain_to_master<uint16_t>(16000, {28, 55580, 55, 122}));
static_assert(gain_to_master<uint32_t>(16000, {28, 55563, 0, 122}));
} // namespace
