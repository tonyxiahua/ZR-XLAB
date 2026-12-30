// Compile-only oracle. The candidate walks source lines using a reduced
// fraction. The reference stores the full linear image and integrates each
// destination rectangle independently in the original coordinate system.
namespace {
namespace scale_reference {
using pair_checks::key;
struct range { unsigned start, end; };
constexpr unsigned intersection(range a, range b) {
    const unsigned first = a.start > b.start ? a.start : b.start;
    const unsigned last = a.end < b.end ? a.end : b.end;
    return first < last ? last - first : 0U;
}
constexpr int32_t nearest_signed(int64_t value, int64_t total) {
    int64_t magnitude = value < 0 ? -value : value;
    const auto count = magnitude / total + ((magnitude % total) * 2 >= total ? 1 : 0);
    return static_cast<int32_t>(value < 0 ? -count : count);
}

template <unsigned W, unsigned H, unsigned DW, unsigned DH>
struct oracle {
    zr_linear_rgb scene[W * H];
    zr_log_420 expected[DW * DH / 4U];
    unsigned seen;
    bool negative;
    constexpr bool match(unsigned x, unsigned y, zr_linear_rgb pixel) {
        const range u{x * W, (x + 1U) * W}, v{y * H, (y + 1U) * H};
        int64_t red = 0, green = 0, blue = 0, total = 0;
        for (unsigned sy = v.start / DH; sy * DH < v.end; ++sy) {
            const auto height = intersection(v, {sy * DH, (sy + 1U) * DH});
            for (unsigned sx = u.start / DW; sx * DW < u.end; ++sx) {
                const auto width = intersection(u, {sx * DW, (sx + 1U) * DW});
                const int64_t weight = height * width;
                const auto p = scene[sy * W + sx];
                red += weight * p.r;
                green += weight * p.g;
                blue += weight * p.b;
                total += weight;
            }
        }
        if (pixel.r < 0 || pixel.g < 0 || pixel.b < 0) negative = true;
        return total == W * H && nearest_signed(red, total) == pixel.r &&
               nearest_signed(green, total) == pixel.g && nearest_signed(blue, total) == pixel.b;
    }
    template <typename Encoder>
    constexpr zr_log_route encode(Encoder block, zr_log_choice choice, zr_log_path path,
                                  zr_log_signal source,
                                  zr_log_signal sink, const zr_linear_quad *q, zr_log_420 *out) {
        if (seen >= DW * DH / 4U) return ZR_LOG_REJECT;
        const unsigned x = 2U * (seen % (DW / 2U)), y = 2U * (seen / (DW / 2U));
        for (unsigned j = 0; j < 4; ++j)
            if (!match(x + j % 2U, y + j / 2U, q->pixel[j])) return ZR_LOG_REJECT;
        const auto result = block(choice, path, source, sink, q, out);
        expected[seen++] = *out;
        return result;
    }
    constexpr bool packed(const zr_model10_surface &d) const {
        if (seen != DW * DH / 4U) return false;
        for (unsigned i = 0; i < seen; ++i) {
            const unsigned x = 2U * (i % (DW / 2U)), y = 2U * (i / (DW / 2U));
            const auto *uv = d.uv + (y / 2U) * d.stride;
            if (field10(uv, x) != expected[i].cb || field10(uv, x + 1U) != expected[i].cr)
                return false;
            for (unsigned j = 0; j < 4; ++j) {
                const auto *row = d.y + (y + j / 2U) * d.stride;
                if (field10(row, x + j % 2U) != expected[i].y[j]) return false;
            }
        }
        return true;
    }
};

// A strongly coloured edge and a nonuniform texture, including saturated
// samples. Each of the two green phases has its own gain calibration.
template <unsigned W>
constexpr pair_checks::both_taps<W / 2> pattern(unsigned y, const zr_pair10_profile &p) {
    pair_checks::both_taps<W / 2> data{};
    for (unsigned x = 0; x < W; ++x) {
        const unsigned idx = (unsigned(p.colour.first) - 1U) ^ ((y % 2U) * 2U + x % 2U);
        const unsigned ramp = (x * 311U + 269U * y + 115U * x * y + idx * 103U) % 2329U;
        const unsigned v = x < 5 ? (idx == 0 ? 0U : 1200U) : ramp;
        data.low[x % 2U][x / 2U] = static_cast<uint16_t>(p.gain[idx].black_low + v);
        data.high[x % 2U][x / 2U] = static_cast<uint16_t>(p.gain[idx].black_high + v * 4U + 3U);
    }
    return data;
}

template <unsigned W, unsigned H, unsigned DW, unsigned DH, bool Dual, bool Trial = false>
constexpr bool check(unsigned origin) {
    static_assert(W * DH == H * DW && W > DW);
    constexpr zr_size size{W, H};
    auto p = pair_checks::settings(size, origin);
    auto &colour = p.colour;
    if (!Dual) colour.source = ZR_SINGLE_Q16;
    colour.to_rwg_q20[0][0] = 3 * ZR_LINEAR_ONE / 2;
    colour.to_rwg_q20[0][1] = -ZR_LINEAR_ONE / 2;
    constexpr unsigned half = (W + 4U) / 2U;
    bayer_checks::mosaic<H + 4U, half> full{};
    for (unsigned y = 0; y < H; ++y) {
        const auto data = pattern<W>(y, p);
        for (unsigned x = 0; x < W; ++x) {
            const unsigned sx = colour.x + x, sy = colour.y + y;
            const unsigned i = 2U * (sy % 2U) + sx % 2U;
            const auto lo = data.low[x % 2U][x / 2U];
            const auto hi = data.high[x % 2U][x / 2U];
            zr_gain_counts counts{};
            const auto &g = p.gain[i];
            auto &v = full.pixels[sy][sx % 2U][sx / 2U];
            if (Dual) v = fuse<true>(g, {lo, hi}, counts);
            else v = lo >= g.clip_low ? colour.ceiling_q16[i] :
                     (unsigned(lo - g.black_low) << 16U) + 31217U;
        }
    }
    oracle<W, H, DW, DH> ref{};
    zr_bayer10_writer stage{};
    auto unscaled = pair_checks::control(size, Dual);
    bayer_checks::open_frame(unscaled, stage, colour);
    for (uint16_t row = 0; row < H; row += 2)
        for (uint16_t x = 0; x < W; x += 48) {
            const auto n = static_cast<uint16_t>(W - x < 48U ? W - x : 48U);
            const auto block = full.block(colour, {row, x, n});
            if (!bayer::develop(stage, block)) return false;
            for (unsigned i = 0; i < 2; ++i)
                for (unsigned j = 0; j < n; ++j)
                    ref.scene[(row + i) * W + x + j] = stage.rgb[i * n + j];
        }

    auto c = pair_checks::control(size, Dual);
    if (Trial) c.activity = ZR_RECORDING_D65;
    c.initial.master = {DW, DH};
    zr_scale10_writer w{};
    int32_t scratch[4 * W + 1]{};
    zr_scale10_column columns[DW + 1]{};
    scratch[4 * W] = -412;
    for (auto &col : columns) col = {-142, 38, 19, {11, 22, 33}};
    zr_scale10_memory mem{scratch, 4U * W, columns, DW};
    paired_colour::destination<DW, DH> output{};
    const auto dst = output.reset(0x9e);
    if (!scale10::usable(c, p, key, mem)) return false;
    reduction_checks::prepare(c, w, p, mem, dst);
    const auto block = cine::choose<encode_quad>(c, &tables);
    auto encode = [&ref, block](auto... args) { return ref.encode(block, args...); };
    for (unsigned y = 0; y < H; ++y) {
        if constexpr (Dual) {
            const auto data = pattern<W>(y, p);
            const auto line = data.describe(y, origin);
            if (!scale10::accepts(w, line) || !scale10::consume(w, line, encode) ||
                scale10::accepts(w, line)) return false;
        } else {
            const auto sy = static_cast<uint16_t>(colour.y + y);
            const bool lower = sy % 2U;
            const zr_bayer_line line{key, sy, {full.pixels[sy][0], half, lower ? ZR_SITE_GB : ZR_SITE_R},
                                     {full.pixels[sy][1], half, lower ? ZR_SITE_B : ZR_SITE_GR}};
            if (!scale10::accepts(w, line) || !scale10::consume(w, line, encode) ||
                scale10::accepts(w, line)) return false;
        }
        if (ready(&c, key.generation, key.frame) != (y + 1U == H)) return false;
    }
    for (unsigned j = 0; j < DW; ++j)
        if (columns[j].r || columns[j].g || columns[j].b) return false;
    return ref.packed(dst) && ref.negative && w.received == H &&
           scratch[4 * W] == -412 && columns[DW].r == -142 && columns[DW].top.b == 33 &&
           output.y[dst.y_bytes] == 47 && output.uv[dst.uv_bytes] == 53;
}
static_assert(check<4, 4, 2, 2, false>(0));
static_assert(check<6, 6, 4, 4, true>(1));
static_assert(check<12, 8, 6, 4, true>(2));
static_assert(check<18, 18, 16, 16, false>(3));
static_assert(check<18, 18, 16, 16, true>(0));
static_assert(check<98, 14, 70, 10, false>(1));
static_assert(check<98, 14, 70, 10, true>(2));
static_assert(check<132, 8, 66, 4, true>(3));
// Exact reduced ratios of interest. Square cases retain a 63-unit
// output footprint without requiring a full 6K image during constant evaluation.
#ifdef ZR_SCALE_EXTENDED_CHECKS
static_assert(check<126, 126, 80, 80, false>(0));
static_assert(check<126, 126, 80, 80, true>(3));
static_assert(check<126, 126, 40, 40, true>(1));
static_assert(check<42, 42, 40, 40, false>(2));
static_assert(check<56, 28, 20, 10, true>(2));
static_assert(check<64, 36, 32, 18, false>(3));
#endif
} // namespace scale_reference
} // namespace
