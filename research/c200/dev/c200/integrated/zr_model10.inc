// Standalone reproduction of the byte layout in the public zr-gui model.
// No device registers, guest access, allocations, OS calls or encoder.
constexpr bool model10_size(zr_size active, unsigned pitch, unsigned rows, zr_model10_sizes &out) {
    if (!even(active) || active.w > 8192 || active.h > 4320 || pitch > 8192 ||
        (pitch & 3U) || (rows & 1U) || rows < active.h || rows - active.h > 64)
        return false;
    const unsigned bytes = ((unsigned{active.w} + 2) / 3) * 4;
    const unsigned luma = pitch * rows;
    if (pitch < bytes || luma > 32U * 1024 * 1024) return false;
    out = {bytes, luma, luma / 2};
    return true;
}

constexpr bool model10_storage(zr_size size, const zr_model10_surface &d, zr_model10_sizes &s) {
    return model10_size(size, d.stride, d.storage_height, s) &&
           d.y_bytes >= s.y_bytes && d.uv_bytes >= s.uv_bytes;
}

constexpr void put_be(uint8_t *p, uint32_t word) {
    p[0] = static_cast<uint8_t>(word >> 24U);
    p[1] = static_cast<uint8_t>(word >> 16U);
    p[2] = static_cast<uint8_t>(word >> 8U);
    p[3] = static_cast<uint8_t>(word);
}

// One cursor for two luma rows and the corresponding Cb,Cr,Cb,Cr... row.
// Incomplete triples remain in the writer across tiles. A row ends with
// zero-filled low bits. Never read or modify another tile's output words.
struct packed_rows {
    uint8_t *top, *bottom, *uv;
    uint32_t *carry;
    unsigned width;
};
struct samples_at_column { uint16_t top, bottom, chroma; };
constexpr void put_sample(packed_rows r, unsigned x, samples_at_column samples) {
    const unsigned slot = x % 3;
    const unsigned shift = 22 - 10 * slot;
    r.carry[0] |= uint32_t{samples.top} << shift;
    r.carry[1] |= uint32_t{samples.bottom} << shift;
    r.carry[2] |= uint32_t{samples.chroma} << shift;
    if (slot != 2 && x + 1 != r.width) return;
    const unsigned offset = (x / 3) * 4;
    put_be(r.top + offset, r.carry[0]);
    put_be(r.bottom + offset, r.carry[1]);
    put_be(r.uv + offset, r.carry[2]);
    r.carry[0] = r.carry[1] = r.carry[2] = 0;
}
constexpr void put_quad(packed_rows r, unsigned column, const zr_log_420 &q) {
    put_sample(r, column, {q.y[0], q.y[2], q.cb});
    put_sample(r, column + 1, {q.y[1], q.y[3], q.cr});
}
struct padding { unsigned pitch, used, height, rows; };
constexpr void pad_plane(uint8_t *plane, padding p) {
    if (p.pitch != p.used)
        for (unsigned y = 0; y < p.height; ++y)
            for (unsigned i = p.used; i < p.pitch; ++i) plane[y * p.pitch + i] = 0;
    for (unsigned i = p.pitch * p.height; i < p.pitch * p.rows; ++i) plane[i] = 0;
}
constexpr void clear_padding(const zr_model10_surface &d, zr_size active, zr_model10_sizes s) {
    // Do not read recycled pixel data or touch bytes outside the allocation.
    pad_plane(d.y, {d.stride, s.active_row_bytes, active.h, d.storage_height});
    pad_plane(d.uv, {d.stride, s.active_row_bytes, active.h / 2U, d.storage_height / 2U});
}
constexpr bool model10_order(const zr_model10_writer &w, uint64_t id, uint64_t frame,
                              const zr_linear_tile &t, uint8_t input = 1) {
    const auto *c = w.owner;
    if (id != w.generation || frame != w.frame || !current(c, id, frame) ||
        c->route != ZR_LOG_APPLY_CINE || !input || c->progress.model10 != input ||
        t.count < 2U * t.width ||
        !next_tile(*c, {t.row, t.column, t.width})) return false;
    return w.next == (t.row / 2U) * c->initial.master.w + t.column;
}

// The same tile traversal is instantiated with the public colour API for
// normal builds and the constexpr colour function for compile-only checks.
template <typename Encoder>
constexpr bool write_model10_pixels(zr_model10_writer &w, const zr_linear_tile &t, Encoder encode_block) {
    auto &c = *w.owner;
    const auto size = c.initial.master;
    const auto &d = w.dst;
    const uintptr_t row_offset = uintptr_t{t.row} * d.stride;
    auto *top = d.y + row_offset;
    packed_rows rows{top, top + d.stride, d.uv + row_offset / 2U, w.carry, size.w};
    for (unsigned x = 0; x < t.width; x += 2) {
        const unsigned j = x + t.width;
        const zr_linear_quad q{{t.input[x], t.input[x + 1], t.input[j], t.input[j + 1]}};
        zr_log_420 yuv{};
        if (encode_block(ZR_SLOG3_CINE, c.initial.path, c.initial.source, c.initial.sink,
                         &q, &yuv) != ZR_LOG_APPLY_CINE) {
            flush(c); // discard the frame, including any previously written words
            return false;
        }
        put_quad(rows, t.column + x, yuv);
    }
    w.next += t.width;
    advance(c, t.width);
    return true;
}

bool write_model10(zr_model10_writer &w, const zr_linear_tile &t) {
    auto &c = *w.owner;
    const auto size = c.initial.master;
    const auto &d = w.dst;
    zr_model10_sizes s{};
    if (!model10_storage(size, d, s) ||
        !disjoint<5>({region(&c, 1), region(&w, 1), region(d.y, s.y_bytes),
                      region(d.uv, s.uv_bytes), region(t.input, 2U * t.width)}))
        return false;
    return write_model10_pixels(w, t, zr_log_encode_quad);
}
