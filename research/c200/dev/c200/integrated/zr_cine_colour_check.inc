// Compile only, with the actual curve, converter and storage code in scope.
namespace {
namespace cine_checks {
using bayer_checks::key;
constexpr auto main_path = ZR_PATH_H265_10_RECORD;
constexpr auto linear = ZR_LINEAR_RWG_Q20;
constexpr auto sink420 = ZR_SLOG3_CINE_420_FULL_CENTER_BT709;
constexpr zr_cine_input valid_input{ZR_CINE_LINEAR_BEFORE_F, 9};
constexpr auto mode = bayer_checks::control({6, 4});

constexpr bool origins() {
    auto o = mode.initial;
    auto r = mode.request;
    if (!cine::eligible(&r, &o, valid_input) || cine::eligible(nullptr, &o, valid_input) ||
        cine::eligible(&r, nullptr, valid_input) || cine::eligible(&r, &o, {ZR_CINE_UNKNOWN, 9}) ||
        cine::eligible(&r, &o, {ZR_CINE_LINEAR_AFTER_F, 9}) ||
        cine::eligible(&r, &o, {ZR_CINE_ENCODED, 9}) ||
        cine::eligible(&r, &o, {ZR_CINE_LINEAR_BEFORE_F, 10})) return false;
    o.format_id = 8;
    if (cine::eligible(&r, &o, valid_input) || stable(r, mode.initial, o)) return false;
    o.format_id = 9;
    r.format_id = 8;
    if (cine::eligible(&r, &o, valid_input)) return false;
    o.format_id = r.format_id = 0;
    if (cine::eligible(&r, &o, {ZR_CINE_LINEAR_BEFORE_F, 0})) return false;
    o = mode.initial;
    r = mode.request;
    r.colour = ZR_KEEP_STOCK;
    if (cine::eligible(&r, &o, valid_input)) return false;
    r = mode.request;
    o.path = ZR_PATH_VIEWFINDER;
    if (cine::eligible(&r, &o, valid_input)) return false;
    o.path = main_path;
    o.source = ZR_LOG3G10_RGB;
    if (cine::eligible(&r, &o, valid_input)) return false;
    o.source = linear;
    o.sink = ZR_SLOG3_CINE_RGB10_FULL;
    return !cine::eligible(&r, &o, valid_input);
}
static_assert(origins());

constexpr bool owner() {
    zr_control c{};
    unsigned calls = 0;
    auto start = [&calls](zr_control *p, const zr_video_request *, const zr_observed *) {
        ++calls;
        if (!available(p, ZR_READY)) return uint64_t{0};
        *p = mode;
        return p->generation;
    };
    auto begin = [&start](zr_control *p, zr_cine_input in) {
        return cine::begin(p, &mode.request, &mode.initial, in, start);
    };
    if (begin(nullptr, valid_input) || begin(&c, {ZR_CINE_LINEAR_AFTER_F, 9}) ||
        calls || c.generation || c.activity != ZR_READY) return false;
    c.activity = ZR_PLAYBACK;
    if (begin(&c, valid_input) || calls != 1 || c.activity != ZR_PLAYBACK) return false;
    c.activity = ZR_READY;
    const auto id = begin(&c, valid_input);
    if (id != key.generation || c.activity != ZR_RECORDING_D65 || !recording(&c, id) ||
        recording(&c, id + 1) || available(&c, ZR_READY) || available(&c, ZR_PLAYBACK))
        return false;
    c.frame = key.frame;
    c.progress.open = 1;
    if (!current(&c, id, key.frame) || current(&c, id, key.frame + 1) ||
        ready(&c, id, key.frame)) return false;
    flush(c);
    return !current(&c, id, key.frame) && !recording(&c, id) &&
           owns(&c, ZR_FLUSHING, id) && !c.progress.open;
}
static_assert(owner());

constexpr bool routes() {
    auto c = mode;
    constexpr zr_linear_rgb red{ZR_LINEAR_ONE, 0, 0};
    constexpr zr_linear_quad q{{red, red, red, red}};
    zr_log_420 o{};
    const auto standard = cine::choose<encode_quad>(c, nullptr);
    if (standard(ZR_SLOG3_CINE, main_path, linear, sink420, &q, &o) != ZR_LOG_APPLY_CINE ||
        o.y[0] != 292 || o.cb != 354 || o.cr != 728 ||
        standard(ZR_KEEP_STOCK, main_path, ZR_LOG3G10_RGB, sink420, &q, &o) != ZR_LOG_STOCK)
        return false;
    c.activity = ZR_RECORDING_D65;
    const auto trial = cine::choose<encode_quad>(c, &tables);
    const auto empty = cine::choose<encode_quad>(c, nullptr);
    c.activity = ZR_FLUSHING;
    const auto stopped = cine::choose<encode_quad>(c, &tables);
    if (empty(ZR_SLOG3_CINE, main_path, linear, sink420, &q, &o) != ZR_LOG_REJECT ||
        stopped(ZR_SLOG3_CINE, main_path, linear, sink420, &q, &o) != ZR_LOG_REJECT ||
        trial(ZR_KEEP_STOCK, main_path, linear, sink420, &q, &o) != ZR_LOG_REJECT ||
        trial(ZR_SLOG3_CINE, ZR_PATH_HDMI, linear, sink420, &q, &o) != ZR_LOG_REJECT ||
        trial(ZR_SLOG3_CINE, main_path, ZR_LOG3G10_RGB, sink420, &q, &o) != ZR_LOG_REJECT ||
        trial(ZR_SLOG3_CINE, main_path, linear, ZR_SIGNAL_UNKNOWN, &q, &o) != ZR_LOG_REJECT ||
        trial(ZR_SLOG3_CINE, main_path, linear, sink420, nullptr, &o) != ZR_LOG_REJECT ||
        trial(ZR_SLOG3_CINE, main_path, linear, sink420, &q, nullptr) != ZR_LOG_REJECT ||
        o.y[0] != 292 || o.cb != 354 || o.cr != 728) return false;
    return trial(ZR_SLOG3_CINE, main_path, linear, sink420, &q, &o) == ZR_LOG_APPLY_CINE &&
           o.y[0] == 299 && o.cb == 402 && o.cr == 724;
}
static_assert(routes());

// Derive the two sets of primary weights independently from xy and
// a common white. The normalization of the white cancels in this ratio.
struct xy { double x, y; };
constexpr double volume(xy a, xy b, xy c) {
    // Determinant of columns [x, y, 1-x-y].
    return a.x * (b.y - c.y) + b.x * (c.y - a.y) + c.x * (a.y - b.y);
}
constexpr bool primaries() {
    constexpr xy white{0.3127, 0.3290};
    constexpr xy rwg[] = {{0.780308, 0.304253}, {0.121595, 1.493994}, {0.095612, -0.084589}};
    constexpr xy cine_rgb[] = {{0.766, 0.275}, {0.225, 0.800}, {0.089, -0.087}};
    for (unsigned row = 0; row < 3; ++row) {
        const auto b = cine_rgb[(row + 1) % 3], c = cine_rgb[(row + 2) % 3];
        for (unsigned col = 0; col < 3; col += 2) {
            const double factor = volume(white, rwg[(col + 1) % 3], rwg[(col + 2) % 3]) /
                                  volume(rwg[0], rwg[1], rwg[2]);
            const double m = factor * volume(rwg[col], b, c) / volume(white, b, c);
            if (cine::direct[row][col] != nearest(m * ZR_LINEAR_ONE)) return false;
        }
        const auto &r = cine::direct[row];
        if (r[1] != ZR_LINEAR_ONE - r[0] - r[2]) return false;
    }
    return true;
}
static_assert(primaries());

constexpr bool grey(int32_t x) {
    const double signal = static_cast<double>(x) / ZR_LINEAR_ONE;
    const double y = signal <= 0.0 ? 95.0 : code(signal);
    const double ref = y < 1023.0 ? y : 1023.0;
    const auto actual = cine::log_q5(tables, x);
    const double error = actual / 32.0 - ref;
    return error >= -0.020 && error <= 0.020;
}
// Endpoints, half intervals and adjacent values throughout the LUT.
constexpr bool curve(unsigned first, unsigned last) {
    for (unsigned i = first; i < last; ++i) {
        const int32_t width = 128 << (i / 64);
        const int32_t x = width * (64 + static_cast<int32_t>(i % 64));
        if (!grey(x - 1) || !grey(x) || !grey(x + 1) || !grey(x + width / 2) ||
            cine::log_q5(tables, x) > cine::log_q5(tables, x + width)) return false;
    }
    return true;
}
static_assert(grey(-1) && grey(0) && grey(1) && grey(11796) && grey(11797) && grey(64 * ZR_LINEAR_ONE));
constexpr bool join() {
    for (int32_t x = 11776; x <= 11904; ++x)
        if (!grey(x) || cine::log_q5(tables, x) > cine::log_q5(tables, x + 1)) return false;
    return true;
}
static_assert(join());
static_assert(curve(0, 256));
static_assert(curve(256, 512));
static_assert(curve(512, 768));
static_assert(curve(768, 832));

struct patch { zr_linear_rgb input; uint16_t y, cb, cr; };
// Synthetic values from the analytic curve and the specified Q5 and
// full-range rounding rules. Negative samples test post-matrix clipping.
constexpr patch patches[] = {
    {{0, 0, 0}, 95, 512, 512},
    {{188744, 188744, 188744}, 420, 512, 512},
    {{943718, 943718, 943718}, 598, 512, 512},
    {{1048576, 0, 0}, 299, 402, 724},
    {{0, 1048576, 0}, 461, 315, 279},
    {{0, 0, 1048576}, 159, 772, 544},
    {{1048576, 1048576, 0}, 572, 255, 534},
    {{0, 1048576, 1048576}, 499, 574, 256},
    {{1048576, 0, 1048576}, 333, 676, 703},
    {{-131072, 377487, 104858}, 391, 438, 324},
    {{31457, -52429, 209715}, 164, 675, 595},
    {{209715, 125829, -20972}, 371, 363, 555},
    {{5243, 10486, 15729}, 156, 534, 490},
    {{346030, 241172, 859832}, 469, 588, 529},
    {{167772, 293601, 943718}, 463, 597, 470},
    {{838861, 209715, 157286}, 468, 459, 597},
    {{3145728, 6291456, 41943040}, 809, 627, 464},
    {{1049, 2097, 3146}, 107, 518, 508},
    {{2147483647, -2147483648, 2147483647}, 359, 870, 933},
    {{-2147483648, 2147483647, -2147483648}, 759, 154, 91},
    {{2147483647, 2147483647, 2147483647}, 1023, 512, 512},
    {{-2147483648, -2147483648, -2147483648}, 95, 512, 512}
};
constexpr bool solids() {
    for (const auto &row : cine::direct)
        if (row[0] + row[1] + row[2] != ZR_LINEAR_ONE) return false;
    for (const auto &p : patches) {
        const auto x = p.input;
        const auto result = cine::convert_block(tables, {{x, x, x, x}});
        for (const auto y : result.y) if (y != p.y) return false;
        if (result.cb != p.cb || result.cr != p.cr) return false;
    }
    return true;
}
static_assert(solids());

// Split a six-site row into three calls. The input spans each possible
// packing carry position with different luma on both lines.
constexpr bool mixed() {
    auto c = mode;
    c.initial.master = {6, 2};
    c.activity = ZR_RECORDING_D65;
    c.frame = key.frame;
    c.progress.open = c.progress.model10 = 1;
    paired_colour::destination<6, 2> output{};
    const auto dst = output.reset(0x39);
    zr_model10_writer w{&c, key.generation, key.frame, dst, 0, {}};
    constexpr unsigned ids[3][4] = {{3, 4, 5, 1}, {9, 10, 11, 12}, {13, 14, 15, 16}};
    constexpr uint16_t uv[3][2] = {{500, 515}, {503, 491}, {568, 515}};
    for (uint16_t i = 0; i < 3; ++i) {
        const auto &idx = ids[i];
        const zr_linear_rgb q[4] = {patches[idx[0]].input, patches[idx[1]].input,
                                    patches[idx[2]].input, patches[idx[3]].input};
        const zr_linear_tile t{q, 4, 0, static_cast<uint16_t>(2 * i), 2};
        if (!model10_order(w, key.generation, key.frame, t) ||
            !write_model10_pixels(w, t, cine::choose<encode_quad>(c, &tables)) ||
            ready(&c, key.generation, key.frame) != (i == 2)) return false;
    }
    for (unsigned i = 0; i < 6; ++i) {
        const auto &idx = ids[i / 2];
        if (field10(dst.y, i) != patches[idx[i % 2]].y ||
            field10(dst.y + dst.stride, i) != patches[idx[i % 2 + 2]].y ||
            field10(dst.uv, i) != uv[i / 2][i % 2]) return false;
    }
    return w.next == 6 && output.y[dst.y_bytes] == 47 && output.uv[dst.uv_bytes] == 53;
}
static_assert(mixed());
static_assert(paired_colour::compare<66, 4, true>(3));
static_assert(scale_reference::check<12, 8, 6, 4, false, true>(1));
static_assert(scale_reference::check<18, 18, 16, 16, true, true>(2));
} // namespace cine_checks
} // namespace
