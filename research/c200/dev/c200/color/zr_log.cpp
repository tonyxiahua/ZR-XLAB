#include "zr_log.h"

namespace {

// Only the table builder uses floating point. All data is constant-initialized.
// Compose the two ACES conversions before quantization. Direct multiplication
// of the two D65 primary bases gives a different blue column. These numerical
// coefficients are from the ACES Studio 5.0.0 reference transforms (see docs).
constexpr double rwg_to_ap0[3][3] = {{0.785058804068092, 0.0838587565440846, 0.131082439387823},
                                     {0.0231738348454756, 1.08789754919233, -0.111071384037806},
                                     {-0.0737604353682082, -0.314590072290208, 1.38835050765842}};
constexpr double ap0_to_cine[3][3] = {
    {1.55545910711161, -0.393280798436616, -0.162178308674992},
    {0.00902161439430795, 0.918556956657136, 0.0724214289485557},
    {0.0442640665915563, 0.0118502607224559, 0.943885672685988}};

constexpr int32_t nearest(double x) {
    return static_cast<int32_t>(x + (x < 0.0 ? -0.5 : 0.5));
}

// Range reduction keeps |t| <= 1/3. The omitted tail of the log series
// is below 1e-14 on this interval. No target libm dependency.
constexpr double log10_positive(double x) {
    int power = 0;
    while (x >= 2.0) {
        x *= 0.5;
        ++power;
    }
    while (x < 1.0) {
        x *= 2.0;
        --power;
    }
    const double t = (x - 1.0) / (x + 1.0);
    double term = t;
    double sum = 0.0;
    for (int i = 1; i <= 27; i += 2) {
        sum += term / i;
        term *= t * t;
    }
    return (power * 0.69314718055994530942 + 2.0 * sum) / 2.30258509299404568402;
}

constexpr double toe = 0.01125;
constexpr double slope = (171.2102946929 - 95.0) / toe;
constexpr double code(double x) {
    return x < toe ? 95.0 + slope * x : 420.0 + 261.5 * log10_positive((x + 0.01) / 0.19);
}

constexpr void make_matrix(int32_t (&matrix)[3][3], const double (&to_ap0)[3][3]) {
    for (int i = 0; i < 3; ++i) {
        auto &row = matrix[i];
        for (int j = 0; j < 3; ++j) {
            double element = 0;
            for (int k = 0; k < 3; ++k)
                element += ap0_to_cine[i][k] * to_ap0[k][j];
            row[j] = nearest(element * ZR_LINEAR_ONE);
        }
        // Absorb the rounding residue in green to preserve neutrals exactly.
        row[1] = ZR_LINEAR_ONE - row[0] - row[2];
    }
}

constexpr zr_log_tables make_tables() {
    zr_log_tables out{};
    make_matrix(out.rwg_to_cine, rwg_to_ap0);
    out.toe_end_q20 = static_cast<int32_t>(toe * ZR_LINEAR_ONE);
    out.toe_slope_q16 = nearest(slope * 65536.0);
    for (unsigned i = 0; i <= ZR_OCTAVES * ZR_STEPS; ++i) {
        const double start = static_cast<double>(1U << (i / ZR_STEPS)) / 128.0;
        const double x = start * (1.0 + static_cast<double>(i % ZR_STEPS) / ZR_STEPS);
        out.curve_q16[i] = static_cast<uint32_t>(nearest(code(x) * 65536.0));
    }
    return out;
}

constexpr auto tables = make_tables();
static_assert(ZR_STEPS == 64 && ZR_OCTAVES == 13 && ZR_LINEAR_ONE == (1U << 20U));

constexpr uint16_t encode(int64_t x) {
    if (x <= -ZR_LINEAR_ONE)
        return 0;
    if (x >= 64LL * ZR_LINEAR_ONE)
        return 1023;
    int64_t q16 = 0;
    if (x <= tables.toe_end_q20) {
        q16 = 95LL * 65536 + x * tables.toe_slope_q16 / ZR_LINEAR_ONE;
    } else {
        // x is now strictly positive and less than 2^26. The first octave
        // starts at 2^-7, i.e. bit 13 of a Q20 sample.
        const uint32_t u = static_cast<uint32_t>(x);
        const unsigned bit = 31U - static_cast<unsigned>(__builtin_clz(u));
        const unsigned shift = bit - 6U;
        const unsigned i = (bit - 13U) * ZR_STEPS + ((u >> shift) - ZR_STEPS);
        const uint32_t rem = u & ((1U << shift) - 1U);
        const uint32_t low = tables.curve_q16[i];
        const uint64_t diff = tables.curve_q16[i + 1] - low;
        const uint64_t rounded = diff * rem + (uint64_t{1} << (shift - 1U));
        q16 = static_cast<int64_t>(low + (rounded >> shift));
    }
    if (q16 <= 0)
        return 0;
    if (q16 >= 1023LL * 65536)
        return 1023;
    return static_cast<uint16_t>((static_cast<uint64_t>(q16) + 32768U) >> 16U);
}

constexpr uint16_t channel(const int32_t (&m)[3], zr_linear_rgb v) {
    const int64_t s = int64_t{m[0]} * v.r + int64_t{m[1]} * v.g + int64_t{m[2]} * v.b;
    return encode((s + (s < 0 ? -ZR_LINEAR_ONE / 2 : ZR_LINEAR_ONE / 2)) / ZR_LINEAR_ONE);
}

constexpr zr_rgb10 convert(zr_linear_rgb v, const int32_t (&m)[3][3] = tables.rwg_to_cine) {
    return {channel(m[0], v), channel(m[1], v), channel(m[2], v)};
}

constexpr zr_log_route select_route(zr_log_choice choice, zr_log_path path, zr_log_signal source,
                                    zr_log_signal sink) {
    if (choice == ZR_KEEP_STOCK)
        return ZR_LOG_STOCK;
    if (choice == ZR_SLOG3_CINE && path == ZR_PATH_H265_10_RECORD &&
        source == ZR_LINEAR_RWG_Q20 &&
        (sink == ZR_SLOG3_CINE_RGB10_FULL || sink == ZR_SLOG3_CINE_420_FULL_CENTER_BT709)) {
        return ZR_LOG_APPLY_CINE;
    }
    return ZR_LOG_REJECT;
}

// Compute chroma from unrounded luma, then filter a full 2x2 block before
// quantizing. The maximum intermediate magnitude is less than 2^27.
constexpr uint16_t chroma(int32_t numerator, int32_t denominator) {
    const int32_t shifted = numerator + 512 * denominator;
    const int32_t rounded = (shifted + denominator / 2) / denominator;
    return rounded > 1023 ? 1023 : static_cast<uint16_t>(rounded);
}

constexpr zr_log_420 subsample(const zr_rgb10 (&rgb)[4]) {
    zr_log_420 block{};
    int32_t blue = 0;
    int32_t red = 0;
    for (int i = 0; i < 4; ++i) {
        const auto p = rgb[i];
        const int32_t y = 2126 * p.r + 7152 * p.g + 722 * p.b;
        block.y[i] = static_cast<uint16_t>((y + 5000) / 10000);
        blue += 10000 * p.b - y;
        red += 10000 * p.r - y;
    }
    block.cb = chroma(blue, 4 * 18556);
    block.cr = chroma(red, 4 * 15748);
    return block;
}

constexpr zr_log_route encode_quad(zr_log_choice choice, zr_log_path path, zr_log_signal source,
                                   zr_log_signal sink, const zr_linear_quad *input,
                                   zr_log_420 *output) {
    const auto route = select_route(choice, path, source, sink);
    if (route != ZR_LOG_APPLY_CINE)
        return route;
    if (!input || !output || sink != ZR_SLOG3_CINE_420_FULL_CENTER_BT709)
        return ZR_LOG_REJECT;
    zr_rgb10 rgb[4]{};
    for (int i = 0; i < 4; ++i)
        rgb[i] = convert(input->pixel[i]);
    *output = subsample(rgb);
    return route;
}

constexpr bool blocks_ok() {
    constexpr zr_rgb10 red{1023, 0, 0}, green{0, 1023, 0}, blue{0, 0, 1023};
    const auto r = subsample({red, red, red, red});
    const auto g = subsample({green, green, green, green});
    const auto b = subsample({blue, blue, blue, blue});
    const auto mixed = subsample({red, green, blue, {420, 420, 420}});
    if (r.y[0] != 217 || r.cb != 395 || r.cr != 1023 || g.y[0] != 732 || g.cb != 118 ||
        g.cr != 47 || b.y[0] != 74 || b.cb != 1023 || b.cr != 465 || mixed.y[0] != 217 ||
        mixed.y[1] != 732 || mixed.y[2] != 74 || mixed.y[3] != 420 || mixed.cb != 512 ||
        mixed.cr != 512)
        return false;

    constexpr auto sink = ZR_SLOG3_CINE_420_FULL_CENTER_BT709;
    constexpr int grey = nearest(.18 * ZR_LINEAR_ONE);
    constexpr int white90 = nearest(.90 * ZR_LINEAR_ONE);
    constexpr zr_linear_quad input{
        {{0, 0, 0}, {grey, grey, grey}, {white90, white90, white90}, {0, 0, 0}}};
    zr_log_420 out{};
    out.cr = 123;
    if (encode_quad(ZR_KEEP_STOCK, ZR_PATH_H265_10_RECORD, ZR_LINEAR_RWG_Q20, sink, &input,
                    &out) != ZR_LOG_STOCK ||
        out.cr != 123)
        return false;
    if (encode_quad(ZR_SLOG3_CINE, ZR_PATH_HDMI, ZR_LINEAR_RWG_Q20, sink, &input, &out) !=
            ZR_LOG_REJECT ||
        out.cr != 123)
        return false;
    if (encode_quad(ZR_SLOG3_CINE, ZR_PATH_H265_10_RECORD, ZR_LINEAR_RWG_Q20, sink, nullptr,
                    &out) != ZR_LOG_REJECT ||
        out.cr != 123)
        return false;
    return encode_quad(ZR_SLOG3_CINE, ZR_PATH_H265_10_RECORD, ZR_LINEAR_RWG_Q20, sink, &input,
                       &out) == ZR_LOG_APPLY_CINE &&
           out.y[0] == 95 && out.y[1] == 420 && out.y[2] == 598 && out.y[3] == 95 &&
           out.cb == 512 && out.cr == 512;
}

static_assert(blocks_ok());

// Compile-time invariants and independent colour vectors. These do not
// exercise hardware or claim that an input signal exists on the camera.
constexpr bool tables_ok() {
    for (auto &row : tables.rwg_to_cine) {
        if (row[0] + row[1] + row[2] != ZR_LINEAR_ONE)
            return false;
        for (auto c : row) {
            if (c < -2 * ZR_LINEAR_ONE || c > 2 * ZR_LINEAR_ONE)
                return false;
        }
    }
    for (int i = 1; i <= ZR_OCTAVES * ZR_STEPS; ++i) {
        if (tables.curve_q16[i] <= tables.curve_q16[i - 1])
            return false;
    }
    return true;
}

constexpr bool matches(double r, double g, double b, zr_rgb10 expected) {
    const auto got = convert(
        {nearest(r * ZR_LINEAR_ONE), nearest(g * ZR_LINEAR_ONE), nearest(b * ZR_LINEAR_ONE)});
    return got.r == expected.r && got.g == expected.g && got.b == expected.b;
}

static_assert(sizeof(unsigned) == 4);
static_assert(tables_ok());

// Compare both ends and the midpoint of every interpolation interval with
// the direct transfer function. Rounded values may differ by at most one.
constexpr bool curve_ok() {
    uint16_t previous = 0;
    for (unsigned k = 0; k < ZR_OCTAVES; ++k) {
        const int32_t step = static_cast<int32_t>(1U << (7U + k));
        for (int i = ZR_STEPS; i < 2 * ZR_STEPS; ++i) {
            for (int j = 0; j < 3; ++j) {
                const auto x = i * step + j * step / 2;
                const auto actual = encode(x);
                const auto ideal = nearest(code(static_cast<double>(x) / ZR_LINEAR_ONE));
                const auto expected = ideal > 1023 ? 1023 : ideal;
                if (actual < previous || actual > expected + 1 || actual < expected - 1)
                    return false;
                previous = actual;
            }
        }
    }
    return true;
}
static_assert(curve_ok());
static_assert(matches(0, 0, 0, {95, 95, 95}));
static_assert(matches(.01125, .01125, .01125, {171, 171, 171}));
static_assert(matches(.18, .18, .18, {420, 420, 420}));
static_assert(matches(.90, .90, .90, {598, 598, 598}));
static_assert(matches(.36, .36, .36, {496, 496, 496}));
static_assert(matches(20, 20, 20, {949, 949, 949}));
static_assert(matches(39, 39, 39, {1023, 1023, 1023}));
static_assert(matches(.40, .20, .09, {519, 434, 286}));
static_assert(matches(.07, .25, .20, {239, 454, 426}));
static_assert(matches(.15, .16, .35, {402, 407, 510}));
static_assert(matches(.65, .50, .30, {566, 533, 447}));
static_assert(matches(-.01, .05, .04, {0, 286, 266}));
static_assert(matches(1, 0, 0, {632, 221, 0}));
static_assert(matches(0, 0, 1, {219, 93, 641}));
static_assert(matches(0, 1, 0, {0, 607, 0}));
static_assert(encode(INT32_MIN) == 0 && encode(INT32_MAX) == 1023);
static_assert(encode(tables.toe_end_q20) <= encode(tables.toe_end_q20 + 1));
static_assert(select_route(ZR_KEEP_STOCK, ZR_PATH_RAW, ZR_SIGNAL_UNKNOWN, ZR_SIGNAL_UNKNOWN) ==
              ZR_LOG_STOCK);
static_assert(select_route(ZR_SLOG3_CINE, ZR_PATH_H265_10_RECORD, ZR_LINEAR_RWG_Q20,
                           ZR_SLOG3_CINE_RGB10_FULL) == ZR_LOG_APPLY_CINE);
static_assert(select_route(ZR_SLOG3_CINE, ZR_PATH_VIEWFINDER, ZR_LINEAR_RWG_Q20,
                           ZR_SLOG3_CINE_RGB10_FULL) == ZR_LOG_REJECT);
static_assert(select_route(ZR_SLOG3_CINE, ZR_PATH_H265_10_RECORD, ZR_LOG3G10_RGB,
                           ZR_SLOG3_CINE_RGB10_FULL) == ZR_LOG_REJECT);
static_assert(select_route(ZR_SLOG3_CINE, ZR_PATH_H265_10_RECORD, ZR_LINEAR_RWG_Q20,
                           ZR_SIGNAL_UNKNOWN) == ZR_LOG_REJECT);

} // namespace

extern "C" zr_log_route zr_log_select(zr_log_choice choice, zr_log_path path,
                                      zr_log_signal source, zr_log_signal sink) {
    return select_route(choice, path, source, sink);
}

extern "C" const zr_log_tables *zr_slog3_tables(void) {
    return &tables;
}

extern "C" zr_rgb10 zr_slog3_sample(zr_linear_rgb linear_rwg) {
    return convert(linear_rwg);
}

extern "C" zr_log_route zr_log_encode_quad(zr_log_choice choice, zr_log_path path,
                                           zr_log_signal source, zr_log_signal sink,
                                           const zr_linear_quad *input, zr_log_420 *output) {
    return encode_quad(choice, path, source, sink, input, output);
}

// Keep the emulator's declared linear sRGB input out of the device-facing API.
#ifdef ZR_XLAB_MAIN10
#include "zr_main10.inc"
#endif
