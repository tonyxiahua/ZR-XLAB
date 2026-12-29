// Compile-only fixtures. These numbers are arithmetic examples, never camera presets.
namespace bayer_checks {
constexpr zr_bayer_key key{7, 41, 17, 1000000, 21};
constexpr zr_control control(zr_size size, bool dual = false) {
    zr_control c{};
    c.activity = ZR_RECORDING;
    c.generation = key.generation;
    c.request.colour = ZR_SLOG3_CINE;
    c.request.format_id = c.initial.format_id = 9;
    c.request.dual_readout = c.initial.simultaneous_taps = dual ? 1 : 0;
    c.request.gain_output = dual ? ZR_GAIN_Q16 : ZR_GAIN_CODES;
    c.initial.isp_accepts_gain_q16 = dual ? 1 : 0;
    c.initial.full_active = c.initial.sampled = c.initial.master = size;
    c.initial.source = ZR_LINEAR_RWG_Q20;
    c.initial.sink = ZR_SLOG3_CINE_420_FULL_CENTER_BT709;
    c.initial.path = ZR_PATH_H265_10_RECORD;
    c.route = ZR_LOG_APPLY_CINE;
    return c;
}
constexpr zr_bayer_calibration profile(zr_size size, bool dual = false) {
    zr_bayer_calibration p{};
    p.calibration = key.calibration;
    p.format_id = 9;
    p.storage = p.raster = size;
    p.source = dual ? ZR_MERGED_Q16 : ZR_SINGLE_Q16;
    p.first = p.stored_first = ZR_SITE_R;
    for (unsigned i = 0; i < 4; ++i) {
        p.unity_q16[i] = (64U << i) << 16U;
        p.ceiling_q16[i] = p.unity_q16[i] * 32U;
    }
    for (unsigned i = 0; i < 3; ++i) p.to_rwg_q20[i][i] = ZR_LINEAR_ONE;
    return p;
}
constexpr bool prerequisites() {
    constexpr zr_size size{6048, 4032};
    auto c = control(size);
    c.request.full_height = 1;
    auto p = profile(size);
    p.storage = {6064, 4040}; // example container geometry, not evidence of margins
    p.x = 8; p.y = 4;
    auto k = key;
    if (!bayer::can_start(c, p, k)) return false;
    p.x = 17;
    p.first = ZR_SITE_GR;
    if (bayer::can_start(c, p, k)) return false;
    p.x = 9;
    if (!bayer::can_start(c, p, k)) return false;
    p.y = 5;
    if (bayer::can_start(c, p, k)) return false; // both parities changed
    p.first = ZR_SITE_B;
    if (!bayer::can_start(c, p, k)) return false;
    p.y = 9;
    if (bayer::can_start(c, p, k)) return false;
    p = profile(size);
    p.storage = {6048, 3402};
    if (bayer::can_start(c, p, k)) return false;
    p = profile(size);
    p.stored_first = ZR_SITE_UNKNOWN;
    if (bayer::can_start(c, p, k)) return false;
    p = profile(size);
    ++k.calibration;
    if (bayer::can_start(c, p, k)) return false;
    k = key;
    k.exposure_ns = 0;
    if (bayer::can_start(c, p, k)) return false;
    k = key;
    c.progress.integration = k.integration;
    if (bayer::can_start(c, p, k)) return false;
    c.progress.integration = 0;
    ++p.format_id;
    if (bayer::can_start(c, p, k)) return false;
    p = profile(size);
    p.base_iso = 123;
    if (bayer::can_start(c, p, k)) return false;
    c.request.base = ZR_BASE_LOW;
    c.initial.iso.observed_base = 123;
    if (!bayer::can_start(c, p, k)) return false; // actual lock checked by movie_frame
    ++p.base_iso;
    if (bayer::can_start(c, p, k)) return false;
    c = control(size, true);
    p = profile(size);
    if (bayer::can_start(c, p, k)) return false;
    p.source = ZR_MERGED_Q16;
    if (!bayer::can_start(c, p, k)) return false;
    c.request.gain_output = ZR_GAIN_CODES;
    if (bayer::can_start(c, p, k)) return false;
    c = control(size, true);
    c.initial.master = {6048, 3402};
    if (bayer::can_start(c, p, k)) return false;
    c = control(size, true);
    c.initial.sampled = c.initial.full_active = {6064, 4040};
    if (bayer::can_start(c, p, k)) return false;
    c = control(size, true);
    c.route = ZR_LOG_STOCK;
    if (bayer::can_start(c, p, k)) return false;
    c = control(size, true);
    c.initial.path = ZR_PATH_HDMI;
    return !bayer::can_start(c, p, k);
}
constexpr bool bounds() {
    constexpr zr_size size{2, 2};
    auto p = profile(size);
    p.unity_q16[0] = 0;
    if (bayer::ranges_ok(p)) return false;
    p = profile(size);
    p.ceiling_q16[1] = 0;
    if (bayer::ranges_ok(p)) return false;
    p = profile(size);
    p.ceiling_q16[2] = p.unity_q16[2] * 64U;
    if (!bayer::ranges_ok(p)) return false;
    ++p.ceiling_q16[2];
    if (bayer::ranges_ok(p)) return false;
    p = profile(size);
    p.to_rwg_q20[1][1] = 0;
    if (bayer::ranges_ok(p)) return false;
    p.to_rwg_q20[1][0] = ZR_LINEAR_ONE;
    if (bayer::ranges_ok(p)) return false;
    p = profile(size);
    p.to_rwg_q20[0][0] = 8 * ZR_LINEAR_ONE;
    p.to_rwg_q20[0][1] = -7 * ZR_LINEAR_ONE;
    if (!bayer::ranges_ok(p)) return false;
    const int32_t h = 64 * ZR_LINEAR_ONE;
    if (bayer::dot(p.to_rwg_q20[0], {h, 0, 0}) != 8 * h ||
        bayer::dot(p.to_rwg_q20[0], {0, h, 0}) != -7 * h) return false;
    ++p.to_rwg_q20[0][0];
    --p.to_rwg_q20[0][1];
    return !bayer::ranges_ok(p);
}
constexpr void open_frame(zr_control &c, zr_bayer10_writer &w, const zr_bayer_calibration &p) {
    c.frame = key.frame;
    c.progress.open = 1;
    w.packed.owner = &c;
    w.packed.generation = key.generation;
    w.packed.frame = key.frame;
    bayer::bind(w, p, key);
}

struct test_window { uint16_t row, column, width; };
template <unsigned H, unsigned Half>
struct mosaic {
    uint32_t pixels[H][2][Half];
    constexpr zr_bayer_block block(zr_bayer_calibration p, test_window t) const {
        const auto row = t.row;
        zr_bayer_block b{};
        b.row = row;
        b.column = t.column;
        b.width = t.width;
        for (unsigned r = row ? unsigned(row) - 1U : 0U; r <= row + 2U && r < p.raster.h; ++r) {
            const auto y = static_cast<uint16_t>(p.y + r);
            const bool lower = y & 1U;
            auto &l = b.lines[b.count++];
            l.key = key;
            l.row = y;
            l.even = {pixels[y][0], Half, lower ? ZR_SITE_GB : ZR_SITE_R};
            l.odd = {pixels[y][1], Half, lower ? ZR_SITE_B : ZR_SITE_GR};
        }
        return b;
    }
};
constexpr bool valid_block(const zr_bayer10_writer &w, const zr_bayer_block &b) {
    return bayer::order(w, key.generation, key.frame, b);
}
constexpr bool ordering() {
    constexpr zr_size size{4, 6};
    auto c = control(size, true);
    auto p = profile(size, true);
    zr_bayer10_writer w{};
    open_frame(c, w, p);
    mosaic<6, 2> m{};
    auto b = m.block(p, {0, 0, 4});
    c.progress.integration = key.integration;
    c.progress.exposure_ns = key.exposure_ns;
    c.progress.first_site = ZR_SITE_R;
    c.progress.merged_planes = 4;
    if (valid_block(w, b)) return false; // missing lower neighbour
    c.progress.merged_planes = 5;
    if (valid_block(w, b)) return false;
    c.progress.merged_planes = 6;
    if (!valid_block(w, b) || model10_order(w.packed, 7, 41, bayer::tile(w, b))) return false;
    if (bayer::order(w, 6, 41, b) || bayer::order(w, 7, 40, b)) return false;
    const auto good = b;
    --b.count;
    if (valid_block(w, b)) return false;
    b = good;
    ++b.lines[1].row;
    if (valid_block(w, b)) return false;
    b = good;
    b.lines[0].even.site = ZR_SITE_B;
    if (valid_block(w, b)) return false;
    b = good;
    b.lines[1].odd.site = ZR_SITE_R;
    if (valid_block(w, b)) return false;
    b = good;
    --b.lines[0].odd.count;
    if (valid_block(w, b)) return false;
    b = good;
    --b.lines[1].even.count;
    if (valid_block(w, b)) return false;
    b = good;
    b.lines[2].odd.data = nullptr;
    if (valid_block(w, b)) return false;
    b = good;
    ++b.lines[0].key.calibration;
    if (valid_block(w, b)) return false;
    b = good;
    ++b.lines[1].key.generation;
    if (valid_block(w, b)) return false;
    b = good;
    ++b.lines[2].key.frame;
    if (valid_block(w, b)) return false;
    b = good;
    ++b.lines[2].key.integration;
    if (valid_block(w, b)) return false;
    b = good;
    --b.lines[1].key.exposure_ns;
    if (valid_block(w, b)) return false;
    b = good;
    ++c.progress.integration;
    if (valid_block(w, b)) return false;
    --c.progress.integration;
    ++c.progress.exposure_ns;
    if (valid_block(w, b)) return false;
    --c.progress.exposure_ns;
    c.progress.first_site = ZR_SITE_B;
    if (valid_block(w, b)) return false;
    c.progress.first_site = ZR_SITE_R;
    m.pixels[2][1][1] = p.ceiling_q16[1] + 1;
    if (bayer::develop(w, b) || c.progress.colour_rows || w.packed.next) return false;
    m.pixels[2][1][1] = p.ceiling_q16[1];
    return valid_block(w, b) && bayer::develop(w, b);
}

// Four Bayer phases and a guard around the active raster. Red, green and
// blue vary independently in x and y. For an affine signal the interpolation
// is exact inside. Each missing colour at an outer edge shifts its effective
// sample centre inward by one pixel (half a pixel for a missing green).
struct point { unsigned x, y; };
constexpr unsigned ramp(unsigned channel, point pt) {
    const unsigned x = pt.x, y = pt.y;
    if (channel == 0) return 17 + 3 * x + 7 * y;
    if (channel == 1) return 31 + 5 * x + 11 * y;
    return 43 + 13 * x + 17 * y;
}
constexpr int32_t ideal(unsigned channel, unsigned x, unsigned y, zr_bayer_calibration p) {
    const unsigned px = (x + p.x) % 2U, py = (y + p.y) % 2U;
    const unsigned dx = !x ? 1 : x + 1 == p.raster.w ? x - 1 : x;
    const unsigned dy = !y ? 1 : y + 1 == p.raster.h ? y - 1 : y;
    constexpr int32_t step = ZR_LINEAR_ONE / 128;
    if (channel == 1) {
        const unsigned v = px == py ? ramp(1, {dx, y}) + ramp(1, {x, dy}) : 2 * ramp(1, {x, y});
        return static_cast<int32_t>(v) * (step / 2);
    }
    const unsigned parity = channel / 2;
    return step * static_cast<int32_t>(ramp(channel, {px == parity ? x : dx, py == parity ? y : dy}));
}
constexpr bool borders(uint16_t left, uint16_t top, zr_site first) {
    constexpr zr_size size{70, 6};
    auto c = control(size);
    auto p = profile(size);
    p.x = left;
    p.y = top;
    p.first = first;
    p.storage = {73, 9}; // odd length, includes at least one margin on each side
    if (!bayer::can_start(c, p, key)) return false;
    zr_bayer10_writer w{};
    open_frame(c, w, p);
    mosaic<9, 37> m{};
    for (unsigned y = 0; y < 9; ++y)
        for (unsigned x = 0; x < 74; ++x) {
            auto &v = m.pixels[y][x % 2][x / 2];
            v = UINT32_MAX;
            if (x < left || x >= left + size.w || y < top || y >= top + size.h) continue;
            const unsigned k = 2 * (y % 2) + x % 2;
            const unsigned channel = k ? (k == 3 ? 2U : 1U) : 0U;
            v = ramp(channel, {x - left, y - top}) * (p.unity_q16[k] / 128);
        }
    for (uint16_t row = 0; row < size.h; row += 2) {
        for (uint16_t col = 0; col < size.w; col += 64) {
            const uint16_t width = col ? 6 : 64;
            auto b = m.block(p, {row, col, width});
            if (!col) {
                auto too_wide = b;
                too_wide.width = 66;
                if (valid_block(w, too_wide)) return false;
            }
            if (!valid_block(w, b) || !bayer::develop(w, b)) return false;
            for (unsigned r = 0; r < 2; ++r)
                for (unsigned j = 0; j < width; ++j) {
                    const auto got = w.rgb[r * width + j];
                    const unsigned x = j + col, y = r + row;
                    if (got.r != ideal(0, x, y, p) || got.g != ideal(1, x, y, p) ||
                        got.b != ideal(2, x, y, p)) return false;
                }
            w.packed.next += width;
            advance(c, width);
            if (valid_block(w, b)) return false;
        }
    }
    return ready(&c, key.generation, key.frame);
}
// Independent guards on the last read before pointer arithmetic. Even a
// caller that did not first validate frame order may not read missing data.
constexpr bool sampling_bounds() {
    constexpr zr_size size{4, 6};
    auto c = control(size);
    const auto p = profile(size);
    zr_bayer10_writer w{};
    open_frame(c, w, p);
    mosaic<6, 2> m{};
    const auto good = m.block(p, {2, 0, 4});
    if (!bayer::normalize(w, good)) return false;
    auto bad = good;
    bad.row = UINT16_MAX;
    if (bayer::normalize(w, bad)) return false;
    bad = good;
    bad.column = UINT16_MAX;
    if (bayer::normalize(w, bad)) return false;
    bad = good;
    --bad.count;
    if (bayer::normalize(w, bad)) return false;
    bad.count = 5;
    if (bayer::normalize(w, bad)) return false;
    bad = good;
    bad.lines[0].even.data = nullptr;
    if (bayer::normalize(w, bad)) return false;
    bad = good;
    bad.lines[3].odd.count = 1;
    if (bayer::normalize(w, bad)) return false;
    bad = good;
    bad.lines[1].odd.site = ZR_SITE_UNKNOWN;
    if (bayer::normalize(w, bad)) return false;
    bad = good;
    w.profile.raster.w = w.profile.storage.w = 66;
    bad.width = 66;
    return !bayer::normalize(w, bad) && w.packed.next == 0 && c.progress.colour_rows == 0;
}
constexpr bool low_bits() {
    // Legal neutral-preserving rows, signed sub-code excursions. Bright
    // flat fields alone can hide early integer truncation before the toe.
    constexpr int32_t mix[3] = {3 * ZR_LINEAR_ONE / 2, -ZR_LINEAR_ONE / 2, 0};
    constexpr int32_t direct[3] = {0, 0, ZR_LINEAR_ONE};
    if (bayer::dot(mix, {1, 0, 0}) != 2 || bayer::dot(mix, {0, 1, 0}) != -1 ||
        bayer::dot(mix, {1, 1, 0}) != 1) return false;
    for (int32_t n = 0; n < 65; ++n)
        if (bayer::dot(direct, {0, 0, n}) != n) return false;
    return true;
}
static_assert(low_bits());
static_assert(sampling_bounds());
static_assert(prerequisites());
static_assert(bounds());
static_assert(ordering());
static_assert(borders(2, 2, ZR_SITE_R));
static_assert(borders(1, 2, ZR_SITE_GR));
static_assert(borders(2, 1, ZR_SITE_GB));
static_assert(borders(1, 1, ZR_SITE_B));
static_assert(sizeof(zr_bayer10_writer) <= 3072);
} // namespace bayer_checks
