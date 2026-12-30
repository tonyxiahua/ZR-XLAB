// A read-only subset of TIFF for the ZR public samples. No recursive IFD
// traversal, arbitrary offset reads, data decompression or file operations.
// All offsets are relative to the current bounded header view.
namespace raw_file {
using header = zr_burst_header;
constexpr bool contains(header h, uint32_t off, uint32_t size) {
    return h.data && off <= h.size && size <= h.size - off;
}
// Call only for validated fields or directories.
constexpr uint32_t u16(header h, uint32_t a) {
    return uint32_t{h.data[a]} | (uint32_t{h.data[a + 1]} << 8U);
}
constexpr uint32_t u32(header h, uint32_t a) {
    return u16(h, a) | (u16(h, a + 2) << 16U);
}
template <unsigned N>
constexpr bool text_is(header h, uint32_t at, const char (&s)[N]) {
    if (!contains(h, at, N - 1)) return false;
    for (unsigned i = 0; i < N - 1; ++i)
        if (h.data[at + i] != static_cast<uint8_t>(s[i])) return false;
    return true;
}
constexpr bool directory(header h, uint32_t pos, uint32_t &end) {
    if (pos < 8 || !contains(h, pos, 2)) return false;
    const auto n = u16(h, pos);
    if (!n || n > 128 || !contains(h, pos, 6 + 12 * n)) return false;
    end = pos + 6 + 12 * n;
    return true;
}
// Require exactly one matching tag with the expected type and count.
struct field { uint32_t name, type, count; };
constexpr bool tag(header h, uint32_t pos, field spec, uint32_t &value) {
    bool found = false;
    const auto n = u16(h, pos);
    for (unsigned i = 0; i < n; ++i) {
        const auto e = pos + 2 + 12 * i;
        if (u16(h, e) != spec.name) continue;
        if (found || u16(h, e + 2) != spec.type || u32(h, e + 4) != spec.count) return false;
        found = true;
        value = spec.type == 3 ? u16(h, e + 8) : u32(h, e + 8);
    }
    return found;
}
constexpr bool scalar(header h, uint32_t pos, uint32_t name, uint32_t type, uint32_t expected) {
    uint32_t v = 0;
    return tag(h, pos, {name, type, 1}, v) && v == expected;
}
constexpr bool version(header h, uint32_t at, uint16_t &out) {
    if (!contains(h, at, 13) || !text_is(h, at, "Ver.") || h.data[at + 6] != '.') return false;
    unsigned v = 0;
    for (unsigned i = 4; i <= 8; ++i) {
        if (i == 6) continue;
        const auto c = h.data[at + i];
        if (c < '0' || c > '9') return false;
        v = 10 * v + static_cast<unsigned>(c - '0');
    }
    if (u32(h, at + 9)) return false;
    out = static_cast<uint16_t>(v);
    return true;
}
constexpr bool maker_fields(header h, uint32_t exif, header &maker, uint32_t &space) {
    uint32_t note = 0, size = 0, end = 0;
    if (!directory(h, exif, end)) return false;
    for (unsigned i = 0; i < u16(h, exif); ++i) {
        const auto e = exif + 2 + 12 * i;
        if (u16(h, e) != 0x927c) continue;
        if (size || u16(h, e + 2) != 7) return false;
        size = u32(h, e + 4);
        note = u32(h, e + 8);
        if (size < 18 || note < end || !contains(h, note, size)) return false;
    }
    if (!size || !text_is(h, note, "Nikon\0\x02\x11\0\0")) return false;
    maker = {h.data + note + 10, size - 10};
    if (u32(maker, 0) != 0x002a4949) return false;
    const auto root = u32(maker, 4);
    return directory(maker, root, end) && tag(maker, root, {0x1e, 3, 1}, space);
}
constexpr bool nikon(header h, uint32_t exif, zr_burst_raw_info &out) {
    uint32_t space = 0, block = 0, end = 0;
    header maker{};
    if (!maker_fields(h, exif, maker, space)) return false;
    const auto root = u32(maker, 4);
    if (!directory(maker, root, end) || !tag(maker, root, {0x51, 7, 24}, block) ||
        block < end || !contains(maker, block, 24) ||
        !text_is(maker, block, "01020501")) return false;
    out.colour_space = static_cast<uint16_t>(space);
    out.compression = static_cast<uint16_t>(u16(maker, block + 10));
    return true;
}
constexpr bool inspect(header h, uint32_t total, zr_burst_raw_info &out) {
    if (!h.data || h.size > total || !contains(h, 0, 8) || u32(h, 0) != 0x002a4949) return false;
    const auto root = u32(h, 4);
    uint32_t root_end = 0, model = 0, software = 0, sub = 0, exif = 0;
    if (!directory(h, root, root_end) || !tag(h, root, {0x110, 2, 9}, model) ||
        !tag(h, root, {0x131, 2, 13}, software) || !tag(h, root, {0x14a, 4, 6}, sub) ||
        !tag(h, root, {0x8769, 4, 1}, exif) || sub < root_end || !contains(h, sub, 24)) return false;
    const auto raw = u32(h, sub + 4);
    uint32_t end = 0, width = 0, height = 0, offset = 0, bytes = 0;
    if (raw < sub + 24 || !directory(h, raw, end) || !scalar(h, raw, 0xfe, 4, 0) ||
        !tag(h, raw, {0x100, 4, 1}, width) || !tag(h, raw, {0x101, 4, 1}, height) ||
        !width || width > UINT16_MAX || !height || height > UINT16_MAX ||
        !scalar(h, raw, 0x102, 3, 14) || !scalar(h, raw, 0x103, 3, 34713) ||
        !scalar(h, raw, 0x106, 3, 32803) || !tag(h, raw, {0x111, 4, 1}, offset) ||
        !scalar(h, raw, 0x115, 3, 1) || !scalar(h, raw, 0x116, 4, height) ||
        !tag(h, raw, {0x117, 4, 1}, bytes) || !bytes || offset < end || offset > total ||
        bytes != total - offset) return false;
    // No prefix field may be read from the declared image strip.
    if (h.size > offset) h.size = offset;
    zr_burst_raw_info result{};
    if (model < root_end || software < root_end || exif < root_end ||
        !text_is(h, model, "NIKON ZR\0") || !version(h, software, result.software) ||
        !nikon(h, exif, result)) return false;
    result.stored = {static_cast<uint16_t>(width), static_cast<uint16_t>(height)};
    result.strip_offset = offset;
    result.strip_bytes = bytes;
    out = result;
    return true;
}
constexpr bool acceptable(header h, uint32_t total, const zr_burst_request &r) {
    zr_burst_raw_info info{};
    if (!inspect(h, total, info) || info.software != 200 ||
        (info.colour_space != 1 && info.colour_space != 2)) return false;
    const zr_size expected = r.area == ZR_BURST_FX ? zr_size{6064, 4040} : zr_size{4000, 2672};
    return same_size(info.stored, expected) &&
           ((r.nef == ZR_NEF_HE && info.compression == 13) ||
            (r.nef == ZR_NEF_HE_STAR && info.compression == 14));
}
} // namespace raw_file
