// Included in the controller's anonymous namespace. The curve bank is shared
// with the standard transform. Matrix and rounding are specific to this trial.
namespace cine {
constexpr bool eligible(const zr_video_request *r, const zr_observed *o, zr_cine_input in) {
    return r && o && in.origin == ZR_CINE_LINEAR_BEFORE_F && in.format_id &&
           in.format_id == r->format_id && in.format_id == o->format_id &&
           r->colour == ZR_SLOG3_CINE && o->path == ZR_PATH_H265_10_RECORD &&
           o->source == ZR_LINEAR_RWG_Q20 && o->sink == ZR_SLOG3_CINE_420_FULL_CENTER_BT709;
}

template <typename Begin>
constexpr uint64_t begin(zr_control *c, const zr_video_request *r, const zr_observed *o,
                         zr_cine_input in, Begin start) {
    if (!c || !eligible(r, o, in)) return 0;
    const auto id = start(c, r, o);
    if (id) c->activity = ZR_RECORDING_D65;
    return id;
}

// inv(XYZ_from_SGamut3Cine) * XYZ_from_RWG using each set of nominal xy
// primaries and D65. Set the middle column by subtraction for exact greys.
constexpr int32_t direct[3][3] = {{1283321, -255389, 20644},
                                  {23693, 1026890, -2007},
                                  {-36339, -299450, 1384365}};
static_assert(ZR_LINEAR_ONE == (1U << 20U) && ZR_STEPS == 64 && ZR_OCTAVES == 13);

constexpr uint16_t log_q5(const zr_log_tables &bank, int64_t x) {
    if (x <= 0) return 95 * 32;
    if (x >= 64LL * ZR_LINEAR_ONE) return 1023 * 32;
    int64_t value = 0;
    if (x <= bank.toe_end_q20) {
        value = 95LL * 65536 + x * bank.toe_slope_q16 / ZR_LINEAR_ONE;
    } else {
        // Bits 13 through 25 cover the 13 octaves. The last interval
        // ends at knot 832. Only the fractional position is interpolated.
        const auto u = static_cast<uint32_t>(x);
        const unsigned bit = 31U - static_cast<unsigned>(__builtin_clz(u));
        const unsigned shift = bit - 6U;
        const unsigned i = (bit - 13U) * ZR_STEPS + ((u >> shift) - ZR_STEPS);
        const uint32_t rem = u & ((1U << shift) - 1U);
        const uint32_t start = u - rem;
        if (start <= static_cast<uint32_t>(bank.toe_end_q20)) {
            // The 11776..11904 interval straddles two different slopes.
            // Use its last linear sample as the lower interpolation anchor.
            const int64_t a = bank.toe_end_q20;
            const int64_t base = 95LL * 65536 + a * bank.toe_slope_q16 / ZR_LINEAR_ONE;
            const int64_t span_q20 = start + (1U << shift) - a;
            const int64_t delta = bank.curve_q16[i + 1] - base;
            value = base + (delta * (x - a) + span_q20 / 2) / span_q20;
        } else {
            const uint32_t low = bank.curve_q16[i];
            const uint64_t step = bank.curve_q16[i + 1] - low;
            const uint64_t n = step * rem + (uint64_t{1} << (shift - 1U));
            value = static_cast<int64_t>(low + (n >> shift));
        }
    }
    if (value >= 1023LL * 65536) return 1023 * 32;
    return static_cast<uint16_t>((static_cast<uint64_t>(value) + 1024U) >> 11U);
}
constexpr uint16_t component(const zr_log_tables &bank, const int32_t (&k)[3], zr_linear_rgb p) {
    // Row L1 norms below 2^21 and signed input allow even INT32_MIN.
    // Clip negatives only AFTER transforming all three signed components.
    const int64_t v = int64_t{k[0]} * p.r + int64_t{k[1]} * p.g + int64_t{k[2]} * p.b;
    return v <= 0 ? 95 * 32 : log_q5(bank, (v + ZR_LINEAR_ONE / 2) / ZR_LINEAR_ONE);
}
constexpr uint16_t round_code(int64_t n, int64_t d) {
    return static_cast<uint16_t>((n + d / 2) / d);
}

constexpr zr_log_420 convert_block(const zr_log_tables &bank, const zr_linear_quad &input) {
    zr_log_420 result{};
    int64_t blue = 0, red = 0;
    for (unsigned i = 0; i < 4; ++i) {
        const auto p = input.pixel[i];
        const int64_t r = component(bank, direct[0], p);
        const int64_t g = component(bank, direct[1], p);
        const int64_t b = component(bank, direct[2], p);
        const int64_t y = 2126 * r + 7152 * g + 722 * b;
        result.y[i] = round_code(y, int64_t{32} * 10000);
        blue += 10000 * b - y;
        red += 10000 * r - y;
    }
    // Y is in [95,1023]. Chroma is in [48,976] after adding the centre
    // offset. Each colour difference uses unrounded luma from all four sites.
    constexpr int64_t db = int64_t{4} * 32 * 18556;
    constexpr int64_t dr = int64_t{4} * 32 * 15748;
    result.cb = round_code(512 * db + blue, db);
    result.cr = round_code(512 * dr + red, dr);
    return result;
}

template <auto Standard>
struct block_encoder {
    const zr_log_tables *bank;
    zr_activity activity;

    constexpr zr_log_route operator()(zr_log_choice choice, zr_log_path path, zr_log_signal source,
                                      zr_log_signal sink, const zr_linear_quad *in,
                                      zr_log_420 *out) const {
        if (activity == ZR_RECORDING) return Standard(choice, path, source, sink, in, out);
        if (activity != ZR_RECORDING_D65 || !bank || !in || !out || choice != ZR_SLOG3_CINE ||
            path != ZR_PATH_H265_10_RECORD || source != ZR_LINEAR_RWG_Q20 ||
            sink != ZR_SLOG3_CINE_420_FULL_CENTER_BT709) return ZR_LOG_REJECT;
        *out = convert_block(*bank, *in);
        return ZR_LOG_APPLY_CINE;
    }
};
template <auto Standard>
constexpr auto choose(const zr_control &c, const zr_log_tables *bank) {
    return block_encoder<Standard>{bank, c.activity};
}
auto recorder(const zr_control &c) {
    return choose<zr_log_encode_quad>(c, c.activity == ZR_RECORDING_D65 ? zr_slog3_tables() : nullptr);
}
} // namespace cine
