// Bounded JPEG marker walk. This checks a native-looking layout only.
// The adapter must independently register a separate file and decode it.
namespace jpeg_file {
using raw_file::header;
using raw_file::contains;
constexpr bool metadata(header h, uint16_t &version) {
    if (!contains(h, 0, 8) || raw_file::u32(h, 0) != 0x002a4949) return false;
    const auto first = raw_file::u32(h, 4);
    uint32_t end = 0, model = 0, software = 0, exif = 0, colour = 0, quality = 0;
    header maker{};
    if (!raw_file::directory(h, first, end) ||
        !raw_file::tag(h, first, {0x110, 2, 9}, model) || model < end ||
        !raw_file::tag(h, first, {0x131, 2, 13}, software) || software < end ||
        !raw_file::tag(h, first, {0x8769, 4, 1}, exif) || exif < end ||
        !raw_file::text_is(h, model, "NIKON ZR\0") || !raw_file::version(h, software, version) ||
        !raw_file::maker_fields(h, exif, maker, colour) || (colour != 1 && colour != 2))
        return false;
    const auto root = raw_file::u32(maker, 4);
    return raw_file::directory(maker, root, end) &&
           raw_file::tag(maker, root, {4, 2, 8}, quality) && quality >= end &&
           raw_file::text_is(maker, quality, "NORMAL \0");
}
constexpr uint32_t be16(header h, uint32_t at) {
    return (uint32_t{h.data[at]} << 8U) | h.data[at + 1];
}
struct frame {
    zr_size size;
    uint16_t version;
    bool exif, normal;
};
constexpr bool scan(header h, uint32_t total, frame &info) {
    if (!h.data || h.size > total || !contains(h, 0, 2) || be16(h, 0) != 0xffd8) return false;
    uint32_t i = 2;
    frame found{};
    for (unsigned n = 0; n < 128; ++n) {
        if (!contains(h, i, 4) || h.data[i] != 0xff) return false;
        const uint8_t code = h.data[i + 1];
        const uint32_t length = be16(h, i + 2);
        i += 2;
        if (length < 2 || !contains(h, i, length)) return false;
        if (code == 0xe1 && length >= 8 && raw_file::text_is(h, i + 2, "Exif\0\0")) {
            if (found.exif) return false;
            found.exif = true;
            found.normal = metadata({h.data + i + 8, length - 8}, found.version);
        } else if (code == 0xc0) {
            if (found.size.w || length != 17 || h.data[i + 2] != 8 || h.data[i + 7] != 3)
                return false;
            found.size.w = static_cast<uint16_t>(be16(h, i + 5));
            found.size.h = static_cast<uint16_t>(be16(h, i + 3));
            if (!found.size.w || !found.size.h) return false;
        } else if (code == 0xda) {
            if (!found.size.w || length != 12 || h.data[i + 2] != 3 || total - (i + length) < 3)
                return false;
            info = found;
            return true;
        } else if ((code < 0xe0 || code > 0xef) && code != 0xdb && code != 0xc4 &&
                   code != 0xdd && code != 0xfe) return false;
        i += length;
    }
    return false;
}
constexpr bool acceptable(const zr_burst_jpeg &j, uint32_t total, zr_size active) {
    frame info{};
    return j.handle && j.standalone == 1 && j.decoded == 1 &&
           scan(j.prefix, total, info) && info.normal && info.version == 200 &&
           same_size(info.size, active);
}
} // namespace jpeg_file
