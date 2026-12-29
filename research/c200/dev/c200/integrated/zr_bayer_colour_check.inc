// Compile only. D65 photo reference and synthetic exposure scales. Nothing
// here is compiled into the library or supplied to a camera adapter.
namespace {
namespace bayer_reference {
// Numbers cross-checked against DNG Lab ZR, LibRaw, RawSpeed (sources and
// limitations in docs/zr-bayer-main10.md). Matrix direction is XYZ to camera.
struct three { double a[3][3]; };
constexpr three d65{{{1.1206, -0.4286, -0.0941}, {-0.4879, 1.2847, 0.2251},
                     {-0.0745, 0.1654, 0.7374}}};
constexpr three rgb_to_xyz{{{0.4123907992659595, 0.3575843393838780, 0.1804807884018343},
                            {0.2126390058715104, 0.7151686787677560, 0.0721923153607337},
                            {0.0193308187155919, 0.1191947797946260, 0.9505321522496607}}};
// Linear Rec.709 to ACES2065-1, also used by the independent host chart.
constexpr three rgb_to_ap0{{{0.439632981919492, 0.382988698151553, 0.177378319928956},
                            {0.0897764429588422, 0.813439428748978, 0.0967841282921771},
                            {0.0175411703831728, 0.111546553302387, 0.870912276314442}}};

constexpr three product(const double (&a)[3][3], const double (&b)[3][3]) {
    three out{};
    for (unsigned r = 0; r < 3; ++r)
        for (unsigned c = 0; c < 3; ++c)
            for (unsigned i = 0; i < 3; ++i)
                out.a[r][c] += a[r][i] * b[i][c];
    return out;
}
constexpr three inverse(const double (&a)[3][3]) {
    three adj{};
    for (unsigned i = 0; i < 3; ++i)
        for (unsigned j = 0; j < 3; ++j) {
            const unsigned r = (j + 1) % 3, s = (j + 2) % 3;
            const unsigned x = (i + 1) % 3, y = (i + 2) % 3;
            adj.a[i][j] = a[r][x] * a[s][y] - a[s][x] * a[r][y];
        }
    double det = 0;
    for (unsigned i = 0; i < 3; ++i) det += a[0][i] * adj.a[i][0];
    for (auto &r : adj.a)
        for (double &x : r) x /= det;
    return adj;
}
constexpr auto response = product(d65.a, rgb_to_xyz.a);
constexpr double white(unsigned i) {
    return response.a[i][0] + response.a[i][1] + response.a[i][2];
}
constexpr unsigned ch(unsigned site) { return site == 0 ? 0 : site == 3 ? 2 : 1; }
constexpr double exposure(unsigned site) {
    // Deliberately unbalanced green sites. Not actual ZR gain factors.
    return site == 1 ? 768. : site == 2 ? 1280. : 1024.;
}
constexpr auto to_rwg() {
    three v = response;
    for (unsigned i = 0; i < 3; ++i)
        for (double &x : v.a[i]) x /= white(i);
    const auto rgb_to_rwg = product(inverse(rwg_to_ap0).a, rgb_to_ap0.a);
    return product(rgb_to_rwg.a, inverse(v.a).a);
}
constexpr uint16_t black = 1008;
constexpr uint16_t clip = 15892;
constexpr zr_bayer_calibration example(zr_size size, bool merged_input) {
    auto p = bayer_checks::profile(size, merged_input);
    for (unsigned i = 0; i < 4; ++i) {
        p.unity_q16[i] = static_cast<uint32_t>(nearest(white(ch(i)) * exposure(i) * 65536.));
        p.ceiling_q16[i] = unsigned(clip - black) << 16U;
    }
    constexpr auto m = to_rwg();
    for (unsigned r = 0; r < 3; ++r) {
        auto &row = p.to_rwg_q20[r];
        row[0] = nearest(m.a[r][0] * ZR_LINEAR_ONE);
        row[2] = nearest(m.a[r][2] * ZR_LINEAR_ONE);
        row[1] = ZR_LINEAR_ONE - row[0] - row[2];
    }
    return p;
}
struct patch { double r, g, b; unsigned y, cb, cr; };
// OCIO-based targets from the independent linear Rec.709 chart. The
// two over-white anchors also guard against silently normalizing by clip.
constexpr patch patches[] = {
    {0, 0, 0, 95, 512, 512}, {.18, .18, .18, 420, 512, 512},
    {.9, .9, .9, 598, 512, 512}, {1, 1, 1, 610, 512, 512},
    {1, 0, 0, 384, 446, 624}, {0, 1, 0, 540, 430, 461}, {0, 0, 1, 406, 611, 479},
    {0, 1, 1, 577, 527, 459}, {1, 0, 1, 489, 569, 567}, {1, 1, 0, 580, 422, 524},
    {2, 2, 2, 688, 512, 512},
    {4, 4, 4, 766, 512, 512}
};
constexpr double scalar(patch colour, unsigned site) {
    const auto &v = response.a[ch(site)];
    return (colour.r * v[0] + colour.g * v[1] + colour.b * v[2]) * exposure(site);
}
constexpr uint16_t quantize(double value) {
    return value >= (clip - black) ? clip : static_cast<uint16_t>(black + nearest(value));
}
// Double-precision reference bypasses the fixed-point demosaic, RWG
// intermediate and octave table. For a spatially constant patch only the
// two greens differ after quantization. The red and blue sites interpolate
// their mean. A green site retains its local measurement.
constexpr double tap_light(double v) {
    const double lo = double(quantize(v) - black);
    const double hi = double(quantize(4. * v) - black);
    if (hi <= 2000.) return hi / 4.;
    if (hi >= 3500.) return lo;
    const double mix = (hi - 2000.) / 1500.;
    return (1. - mix) * (hi / 4.) + mix * lo;
}
constexpr three linear_cam_to_cine() {
    three v = response;
    for (unsigned i = 0; i < 3; ++i)
        for (double &x : v.a[i]) x /= white(i);
    return product(product(ap0_to_cine, rgb_to_ap0.a).a, inverse(v.a).a);
}
constexpr zr_log_420 analytic(patch colour, bool dual) {
    double cam[4]{};
    for (unsigned i = 0; i < 4; ++i) {
        const auto raw = scalar(colour, i);
        cam[i] = (dual ? tap_light(raw) : raw) / (exposure(i) * white(ch(i)));
    }
    zr_log_420 out{};
    double cb = 0., cr = 0.;
    constexpr auto m = linear_cam_to_cine();
    for (unsigned site = 0; site < 4; ++site) {
        const auto green = (site == 1 || site == 2) ? cam[site] : (cam[1] + cam[2]) / 2.;
        double pixel[3]{};
        for (unsigned i = 0; i < 3; ++i) {
            const auto &r = m.a[i];
            const double v = cam[0] * r[0] + green * r[1] + cam[3] * r[2];
            const int log = nearest(code(v));
            if (log < 0 || log > 1023) return {};
            pixel[i] = log;
        }
        const auto luma = .2126 * pixel[0] + .7152 * pixel[1] + .0722 * pixel[2];
        out.y[site] = static_cast<uint16_t>(nearest(luma));
        cb += (pixel[2] - luma) / 1.8556;
        cr += (pixel[0] - luma) / 1.5748;
    }
    out.cb = static_cast<uint16_t>(nearest(512. + cb / 4.));
    out.cr = static_cast<uint16_t>(nearest(512. + cr / 4.));
    return out;
}
constexpr bool chart(bool dual) {
    using namespace bayer_checks;
    constexpr zr_size size{2, 2};
    const auto p = example(size, dual);
    zr_gain_counts counts{};
    unsigned deviations = 0;
    for (const auto colour : patches) {
        auto c = control(size, dual);
        if (!bayer::can_start(c, p, key)) return false;
        uint8_t y[8]{}, uv[4]{};
        zr_bayer10_writer w{};
        open_frame(c, w, p);
        w.packed.dst = {y, uv, sizeof(y), sizeof(uv), 4, 2};
        zr_model10_sizes sizes{};
        if (!model10_storage(size, w.packed.dst, sizes)) return false;
        mosaic<2, 1> data{};
        for (unsigned j = 0; j < 4; ++j) {
            const double signal = scalar(colour, j);
            if (signal < 0. || signal > clip - black) return false;
            auto &sample = data.pixels[j / 2][j % 2][0];
            if (!dual) {
                sample = static_cast<uint32_t>(nearest(signal * 65536.));
                continue;
            }
            // Synthetic split at 4x, including a high-gain clipping transition.
            const auto site = static_cast<zr_site>(j + 1);
            const zr_gain_calibration g{site, black, clip, black, clip, 2000, 3500, 16384};
            const uint16_t lo = quantize(signal), hi = quantize(4. * signal);
            const zr_readout a{key.frame, key.integration, key.exposure_ns, j / 2, j % 2,
                               1, ZR_TAP_LOW, site, &lo};
            auto b = a;
            b.tap = ZR_TAP_HIGH;
            b.pixels = &hi;
            if (!calibrated(g) || !paired(a, b, site) ||
                !admit_plane(&c, key.generation, a, ZR_GAIN_Q16)) return false;
            zr_gain_counts one{};
            gain_plane(g, &lo, &hi, &sample, 1, one);
            counts.high += one.high;
            counts.mixed += one.mixed;
            counts.low += one.low;
            counts.clipped += one.clipped;
            accept_plane(c.progress, a);
        }
        const auto b = data.block(p, {0, 0, 2});
        if (!valid_block(w, b) || !bayer::develop(w, b) ||
            !write_model10_pixels(w.packed, bayer::tile(w, b), encode_quad) ||
            !ready(&c, key.generation, key.frame)) return false;
        const auto reference = analytic(colour, dual);
        // Check both luma rows and both chroma components in packed memory.
        for (unsigned r = 0; r < 2; ++r)
            for (unsigned j = 0; j < 2; ++j) {
                const unsigned expected = reference.y[2 * r + j];
                if (field10(y + r * 4, j) != expected) return false;
                if (expected != colour.y) {
                    if (expected > colour.y + 1 || expected + 1 < colour.y) return false;
                    ++deviations;
                }
            }
        if (field10(uv, 0) != reference.cb || field10(uv, 1) != reference.cr ||
            reference.cb != colour.cb || reference.cr != colour.cr) return false;
    }
    if (!dual) return deviations == 0;
    return deviations == 1 && counts.high && counts.mixed && counts.low && !counts.clipped &&
           counts.high + counts.mixed + counts.low == 48;
}
static_assert(analytic(patches[4], true).y[2] == 385 && patches[4].y == 384);
static_assert(chart(false));
static_assert(chart(true));
} // namespace bayer_reference
} // namespace
