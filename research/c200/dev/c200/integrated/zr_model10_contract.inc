// Compile-time wire-format checks. No guest, camera or executable.
constexpr bool model10_dimensions() {
    zr_model10_sizes s{};
    if (!model10_size({5376, 3024}, 7168, 3024, s) ||
        s.active_row_bytes != 7168 || s.y_bytes != 21676032 || s.uv_bytes != 10838016)
        return false;
    if (!model10_size({6048, 4032}, 8064, 4032, s) ||
        s.active_row_bytes != 8064 || s.y_bytes != 32514048 || s.uv_bytes != 16257024)
        return false;
    if (!model10_size({6048, 4032}, 8192, 4096, s) || s.y_bytes != 33554432 ||
        s.uv_bytes != 16777216) return false;
    if (model10_size({6048, 4032}, 8060, 4032, s) || model10_size({6048, 4032}, 8065, 4032, s) ||
        model10_size({6048, 4032}, 8192, 4098, s) || model10_size({6048, 4098}, 8192, 4098, s) ||
        model10_size({6048, 4032}, 8192, 4030, s) || model10_size({6048, 4032}, 8192, 4033, s) ||
        model10_size({6146, 4032}, 8192, 4032, s) || model10_size({2, 4322}, 4, 4322, s) ||
        model10_size({5375, 3024}, 7168, 3024, s) || model10_size({2, 3}, 4, 4, s) ||
        model10_size({0, 2}, 4, 2, s) || s.y_bytes != 33554432) return false;
    return !model10_storage({4, 2}, {nullptr, nullptr, 15, 8, 8, 2}, s) &&
           !model10_storage({4, 2}, {nullptr, nullptr, 16, 7, 8, 2}, s);
}
constexpr bool model10_padding() {
    // 4 samples require 8 bytes. 4 spare bytes per row, 2 spare luma rows.
    uint8_t y[49]{}, uv[25]{};
    for (auto &a : y) a = 0xaa;
    for (auto &a : uv) a = 0xbb;
    zr_model10_surface surface{y, uv, 48, 24, 12, 4};
    zr_model10_sizes s{};
    if (!model10_storage({4, 2}, surface, s)) return false;
    clear_padding(surface, {4, 2}, s);
    for (unsigned i = 0; i < 48; ++i)
        if (y[i] != (i < 24 && i % 12 < 8 ? 0xaa : 0)) return false;
    for (unsigned i = 0; i < 24; ++i)
        if (uv[i] != (i < 8 ? 0xbb : 0)) return false;
    return y[48] == 0xaa && uv[24] == 0xbb;
}
constexpr bool model10_order_cases() {
    zr_control c{};
    c.activity = ZR_RECORDING;
    c.generation = 7;
    c.frame = 41;
    c.route = ZR_LOG_APPLY_CINE;
    c.progress.open = 1;
    c.initial.master = {130, 2};
    zr_model10_writer w{&c, 7, 41, {}, 0, {}};
    zr_linear_tile t{nullptr, 128, 0, 0, 64};
    if (model10_order(w, 7, 41, t)) return false; // planar session
    c.progress.model10 = 1;
    if (model10_order(w, 6, 41, t) || model10_order(w, 7, 40, t) ||
        !model10_order(w, 7, 41, t)) return false;
    t.count = 127;
    if (model10_order(w, 7, 41, t)) return false;
    t.count = 128;
    advance(c, 64);
    w.next += 64;
    if (model10_order(w, 7, 41, t)) return false;
    t.column = 64;
    if (!model10_order(w, 7, 41, t)) return false;
    advance(c, 64);
    t.column = 128;
    t.width = 2;
    if (model10_order(w, 7, 41, t)) return false; // stale writer
    w.next += 64;
    if (!model10_order(w, 7, 41, t) || ready(&c, 7, 41)) return false;
    advance(c, 2);
    return ready(&c, 7, 41) && !model10_order(w, 7, 41, t);
}
// Read the 10-bit fields from big-endian bytes independently of put_be().
constexpr unsigned field10(const uint8_t *data, unsigned x) {
    const auto *p = data + uintptr_t{4} * (x / 3);
    switch (x % 3) {
    case 0: return (unsigned{p[0]} << 2U) | (unsigned{p[1]} >> 6U);
    case 1: return ((unsigned{p[1]} & 63U) << 4U) | (unsigned{p[2]} >> 4U);
    default: return ((unsigned{p[2]} & 15U) << 6U) | (unsigned{p[3]} >> 2U);
    }
}
constexpr uint16_t ramp10(unsigned x) { return static_cast<uint16_t>(x & 1023U); }
template <unsigned W, unsigned Tile> constexpr bool model10_roundtrip() {
    static_assert(W && Tile && W % 2 == 0 && Tile % 2 == 0);
    constexpr unsigned bytes = ((W + 2) / 3) * 4;
    uint8_t y0[bytes]{}, y1[bytes]{}, uv[bytes]{};
    uint32_t carry[3]{};
    for (unsigned start = 0; start < W; start += Tile) {
        packed_rows rows{y0, y1, uv, carry, W};
        const unsigned end = start + Tile < W ? start + Tile : W;
        for (unsigned x = start; x < end; x += 2) {
            const zr_log_420 q{{ramp10(x), ramp10(x + 1), ramp10(x + 211), ramp10(x + 212)},
                               ramp10(x + 431), ramp10(x + 52)};
            put_quad(rows, x, q);
        }
    }
    if (carry[0] || carry[1] || carry[2]) return false;
    for (unsigned x = 0; x < W; ++x) {
        if (field10(y0, x) != ramp10(x) || field10(y1, x) != ramp10(x + 211) ||
            field10(uv, x) != ramp10(x + (x % 2 ? 51U : 431U))) return false;
    }
    for (unsigned x = W; x < bytes / 4 * 3; ++x)
        if (field10(y0, x) || field10(y1, x) || field10(uv, x)) return false;
    for (unsigned i = 3; i < bytes; i += 4)
        if ((unsigned{y0[i]} | unsigned{y1[i]} | unsigned{uv[i]}) & 3U) return false;
    return true;
}
static_assert(model10_dimensions());
static_assert(model10_padding());
static_assert(model10_order_cases());
static_assert(model10_roundtrip<2, 2>());
static_assert(model10_roundtrip<4, 2>());
static_assert(model10_roundtrip<130, 64>());
static_assert(model10_roundtrip<1280, 64>());
static_assert(model10_roundtrip<5376, 64>());
static_assert(model10_roundtrip<6048, 64>());
