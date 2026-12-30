// Capture the exact native labels without using a translation as an identifier.
namespace language_names {
using native_menu::span;
using native_menu::disjoint;

struct destination {
    native_menu::destination ids;
    span rows, text;
    constexpr bool separate(span control, span session, span io) const {
        return ids.separate(control, session, io) &&
               (!rows.bytes || (ids.apart(rows) && disjoint<4>({rows, control, session, io}))) &&
               (!text.bytes || (ids.apart(text) && disjoint<4>({text, control, session, io}))) &&
               (!rows.bytes || !text.bytes || disjoint<2>({rows, text}));
    }
    constexpr bool apart(span input) const {
        return ids.apart(input) && (!rows.bytes || disjoint<2>({rows, input})) &&
               (!text.bytes || disjoint<2>({text, input}));
    }
    template<class T> bool operator()(const T *data, unsigned size) const {
        return apart(native_menu::region(data, size));
    }
};

// RFC 3629 scalar decoding. Keep ordinary combining marks and joining
// controls intact. Direction is supplied separately from the text.
constexpr bool acceptable(uint32_t u) {
    return u >= 0x20 && !(u >= 0x7f && u <= 0x9f) &&
           !(u >= 0xd800 && u <= 0xdfff) && u <= 0x10ffff &&
           !(u >= 0xfdd0 && u <= 0xfdef) && (u & 0xffffU) < 0xfffe &&
           u != 0x061c && u != 0x200b && u != 0x200e && u != 0x200f &&
           !(u >= 0x2028 && u <= 0x202e) && !(u >= 0x2066 && u <= 0x2069) &&
           u != 0xfeff && u != 0xfffd;
}
constexpr bool spacing(uint32_t u) {
    return u == 0x20 || u == 0xa0 || u == 0x1680 || (u >= 0x2000 && u <= 0x200a) ||
           u == 0x200c || u == 0x200d || u == 0x202f || u == 0x205f || u == 0x2060 ||
           u == 0x3000;
}
constexpr bool label(const zr_language_name &v) {
    if (!v.text || !v.bytes || v.rtl > 1) return false;
    bool content = false;
    for (unsigned i = 0; i < v.bytes;) {
        const auto first = static_cast<uint8_t>(v.text[i++]);
        uint32_t scalar = first;
        if (first >= 0x80) {
            if (first < 0xc2 || first > 0xf4) return false;
            const unsigned more = first < 0xe0 ? 1U : first < 0xf0 ? 2U : 3U;
            if (more > v.bytes - i) return false;
            scalar &= 0x3fU >> more;
            for (unsigned j = 0; j < more; ++j) {
                const auto next = static_cast<uint8_t>(v.text[i++]);
                if ((next & 0xc0U) != 0x80) return false;
                scalar = (scalar << 6U) | (next & 0x3fU);
            }
            if ((more == 2 && scalar < 0x800) || (more == 3 && scalar < 0x10000))
                return false;
        }
        if (!acceptable(scalar)) return false;
        if (!spacing(scalar)) content = true;
    }
    return content;
}

struct input {
    const zr_language_names_io &io;
    bool read(zr_language_named_view &v) const { return io.read(io.context, &v) == 1; }
};
template<class Port>
struct observer {
    const Port &source;
    zr_language_named_view &seen;
    constexpr bool read(zr_language_view &v) const {
        if (!source.read(seen)) return false;
        v = seen.menu;
        return true;
    }
    constexpr bool bound() const { return false; }
    constexpr bool choose(const zr_language_view &, uint16_t) const { return false; }
};

template<class Apart>
constexpr zr_language_result copy(const zr_language_named_view &v,
                                  const zr_language_names_storage &memory,
                                  zr_language_names_copy &out, const Apart &apart) {
    const auto expected = v.menu.count ? v.menu.count : 1U;
    if (!v.names || v.count != expected || !apart(v.names, v.count)) return ZR_LANGUAGE_INVALID;
    // Largest sum is 65535 * 65536 bytes, including the terminators.
    uint32_t required = 0;
    for (unsigned i = 0; i < v.count; ++i) {
        const auto &item = v.names[i];
        if (!item.text || !item.bytes || !apart(item.text, item.bytes) || !label(item))
            return ZR_LANGUAGE_INVALID;
        required += item.bytes + 1U;
    }
    const bool fits = memory.count >= v.count && memory.bytes >= required;
    // Validate every source span and measure the native tags even on a
    // short label buffer. No destination is written before both sides fit.
    const auto check = [&apart](const auto *p, unsigned n) { return apart(p, n); };
    const auto saved = native_menu::save(v.menu, fits ? memory.ids : zr_language_storage{},
                                         out.ids, check);
    if (saved != ZR_LANGUAGE_SPACE && saved != ZR_LANGUAGE_FOLLOWING) return saved;
    out.bytes = required;
    out.count = v.count;
    out.names = nullptr;
    if (saved == ZR_LANGUAGE_FOLLOWING) {
        uint32_t offset = 0;
        for (unsigned i = 0; i < v.count; ++i) {
            const auto &item = v.names[i];
            memory.names[i] = {memory.text + offset, item.bytes, item.rtl};
            for (unsigned j = 0; j < item.bytes; ++j)
                memory.text[offset++] = item.text[j];
            memory.text[offset++] = 0;
        }
        out.names = memory.names;
    }
    return saved;
}

template<class Port, class Apart>
constexpr zr_language_result read(zr_control &c, zr_language_session &s, const Port &port,
                                  const zr_language_names_storage &memory,
                                  zr_language_names_copy &out, const Apart &apart) {
    zr_language_named_view observed{};
    const auto state = language_follow(c, s, observer<Port>{port, observed}, nullptr);
    if (state != ZR_LANGUAGE_FOLLOWING && state != ZR_LANGUAGE_UNMAPPED) return state;
    const auto saved = copy(observed, memory, out, apart);
    if (saved == ZR_LANGUAGE_FOLLOWING) return state;
    c.words = nullptr;
    s.generation = 0;
    return saved;
}
} // namespace language_names
