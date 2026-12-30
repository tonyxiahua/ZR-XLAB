// A one-read snapshot of the same observation used to choose captions.
namespace native_menu {
#include "zr_control_storage.inc"

struct destination {
    span copy, rows, text;
    constexpr bool apart(span input) const {
        return disjoint<2>({copy, input}) &&
               (!rows.bytes || disjoint<2>({rows, input})) &&
               (!text.bytes || disjoint<2>({text, input}));
    }
    constexpr bool separate(span controller, span state, span io) const {
        return disjoint<3>({controller, state, io}) &&
               (!rows.bytes || disjoint<2>({rows, copy})) &&
               (!text.bytes || disjoint<2>({text, copy})) &&
               (!rows.bytes || !text.bytes || disjoint<2>({text, rows})) &&
               apart(controller) && apart(state) && apart(io);
    }
    template<class T> bool operator()(const T *data, unsigned count) const {
        return apart(region(data, count));
    }
};

template<class Source>
struct observer {
    const Source &source;
    zr_language_view &seen;
    constexpr bool read(zr_language_view &v) const {
        if (!source.read(v)) return false;
        seen = v;
        return true;
    }
    constexpr bool bound() const { return false; }
    constexpr bool choose(const zr_language_view &, uint16_t) const { return false; }
};

// Each identifier passed native_tag. A list with 65535 options and one
// extra selected value needs at most 65536 * 64 bytes including NULs.
constexpr unsigned length(const char *s) {
    if (!s) return 0;
    for (unsigned i = 0; i < 64; ++i) if (!s[i]) return i + 1;
    return 0;
}
constexpr const char *store(char *text, unsigned &next, const char *tag) {
    const unsigned start = next;
    for (unsigned i = 0; i < 64; ++i) {
        text[next++] = tag[i];
        if (!tag[i]) break;
    }
    return text + start;
}
template<class Apart>
constexpr zr_language_result save(const zr_language_view &v, zr_language_storage memory,
                                  zr_language_copy &out, Apart apart) {
    unsigned total = length(v.selected);
    if (!total || !apart(v.selected, total) || (v.count && !apart(v.options, v.count)))
        return ZR_LANGUAGE_INVALID;
    for (unsigned i = 0; i < v.count; ++i) {
        const unsigned bytes = length(v.options[i]);
        if (!bytes || !apart(v.options[i], bytes)) return ZR_LANGUAGE_INVALID;
        total += bytes;
    }
    out.bytes = total;
    out.rows = v.count;
    if (total > memory.bytes || v.count > memory.rows) {
        out.view = {};
        return ZR_LANGUAGE_SPACE;
    }
    unsigned next = 0;
    out.view = v;
    out.view.selected = store(memory.text, next, v.selected);
    for (unsigned i = 0; i < v.count; ++i)
        memory.options[i] = store(memory.text, next, v.options[i]);
    out.view.options = v.count ? memory.options : nullptr;
    return ZR_LANGUAGE_FOLLOWING;
}
template<class Source, class Apart>
constexpr zr_language_result read(zr_control &c, zr_language_session &s, const Source &port,
                                  zr_language_storage memory, zr_language_copy &out, Apart apart) {
    zr_language_view v{};
    const observer<Source> only{port, v};
    const auto result = language_follow(c, s, only, nullptr);
    if (result != ZR_LANGUAGE_FOLLOWING && result != ZR_LANGUAGE_UNMAPPED) return result;
    const auto copied = save(v, memory, out, apart);
    if (copied == ZR_LANGUAGE_FOLLOWING) return result;
    // A sizing probe or a failed copy must never authorize a choice.
    s.generation = 0;
    c.words = nullptr;
    return copied;
}
} // namespace native_menu
