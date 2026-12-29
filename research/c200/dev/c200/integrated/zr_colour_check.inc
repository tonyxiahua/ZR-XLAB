// Included only for a -fsyntax-only compile of the two implementation files.
namespace {
// Compile-only check with the colour math, wire writer and sample reader in
// the same translation unit. No entry point and no input from the camera.
constexpr bool colour_layout_ok() {
    struct patch { zr_linear_rgb in; uint16_t y, cb, cr; };
    constexpr int d = ZR_LINEAR_ONE;
    constexpr int m = nearest(0.18 * d), n = nearest(0.9 * d);
    constexpr patch patches[] = {
        {{0, 0, 0}, 95, 512, 512}, {{m, m, m}, 420, 512, 512},
        {{n, n, n}, 598, 512, 512}, {{d, 0, 0}, 292, 354, 728},
        {{0, d, 0}, 434, 278, 236}, {{0, 0, d}, 159, 772, 550}
    };
    // 64 + 64 + 2 exercises both possible carry lengths. The second pair
    // starts at a different colour, so indexing the first row again fails.
    constexpr zr_size size{130, 4};
    constexpr unsigned pitch = 180;
    uint8_t y0[pitch * 6]{}, uv[pitch * 3]{};
    for (auto &v : y0) v = 0xff;
    for (auto &v : uv) v = 0xff;
    zr_control c{};
    c.activity = ZR_RECORDING;
    c.initial.master = size;
    c.initial.path = ZR_PATH_H265_10_RECORD;
    c.initial.source = ZR_LINEAR_RWG_Q20;
    c.initial.sink = ZR_SLOG3_CINE_420_FULL_CENTER_BT709;
    c.generation = 7;
    c.frame = 41;
    c.route = ZR_LOG_APPLY_CINE;
    c.progress.open = c.progress.model10 = 1;
    zr_model10_writer writer{&c, 7, 41, {y0, uv, sizeof(y0), sizeof(uv), pitch, 6}, 0, {}};
    zr_model10_sizes s{};
    if (!model10_storage(size, writer.dst, s)) return false;
    clear_padding(writer.dst, size, s);
    for (uint16_t row = 0; row < size.h; row += 2) {
        for (uint16_t col = 0; col < size.w; col += 64) {
            const uint16_t w = col == 128 ? 2 : 64;
            zr_linear_rgb tile[128]{};
            for (unsigned x = 0; x < w; ++x)
                tile[x] = tile[w + x] = patches[((col + x) / 2 + row) % 6].in;
            const zr_linear_tile in{tile, 2U * w, row, col, w};
            if (ready(&c, 7, 41) || !model10_order(writer, 7, 41, in) ||
                !write_model10_pixels(writer, in, encode_quad)) return false;
        }
    }
    if (!ready(&c, 7, 41) || writer.next != 260) return false;
    for (unsigned row = 0; row < size.h; row += 2) {
        const auto *y = y0 + uintptr_t{row} * pitch;
        const auto *chroma_row = uv + uintptr_t{row} * pitch / 2U;
        for (unsigned x = 0; x < size.w; ++x) {
            const auto &expected = patches[(x / 2 + row) % 6];
            if (field10(y, x) != expected.y || field10(y + pitch, x) != expected.y ||
                field10(chroma_row, x) != (x % 2 ? expected.cr : expected.cb)) return false;
        }
        for (unsigned i = s.active_row_bytes; i < pitch; ++i)
            if (y[i] || y[pitch + i] || chroma_row[i]) return false;
    }
    for (unsigned i = pitch * 4; i < sizeof(y0); ++i)
        if (y0[i]) return false;
    for (unsigned i = pitch * 2; i < sizeof(uv); ++i)
        if (uv[i]) return false;
    return true;
}
static_assert(colour_layout_ok());
} // namespace
