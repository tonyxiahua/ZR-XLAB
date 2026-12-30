// Constant expressions only. The example labels are not a camera catalogue.
namespace named_checks {
using native_checks::clear;
using language_names::label;
using native_menu::span;
template<unsigned N> constexpr zr_language_name name(const char (&text)[N], uint8_t rtl = 0) {
    static_assert(N <= 65536);
    return {text, static_cast<uint16_t>(N - 1), rtl};
}
constexpr bool text_rules() {
    if (!label(name("A")) || !label(name("中文")) || !label(name("عربي", 1)) ||
        !label(name("\x7e\xc2\xa1\xdf\xbf\xe0\xa0\x80")) ||
        !label(name("\xed\x9f\xbf\xee\x80\x80\xef\xbf\xbc")) ||
        !label(name("\xf0\x90\x80\x80\xf4\x8f\xbf\xbd")) ||
        !label(name("e\u0301")) || !label(name("\U00020001")) ||
        !label(name("الف\u200cب", 1)) || !label(name("a\u200db"))) return false;
    constexpr zr_language_name refused[] = {
        {nullptr, 1, 0}, name(""), name("one", 2), name("a\0b"), name("ab\ncd"),
        name("\u3000 \u00a0"), name("\u200d"), name("\u200eab"), name("ab\u202e"),
        name("a\u2069b"), name("a\u200bb"), name("\ufeffab"), name("ab\ufffd"),
        name("\x80"), name("\xc0\x80"), name("\xc1\xa0"), name("\xc2"),
        name("\xe1\x80"), name("\xf1\x80\x80"), name("\xe0\x80\xaf"),
        name("\x7f"), name("\xc2\x9f"), name("\u061c"), name("\u200f"),
        name("\u2028"), name("\u2066"), name("\ufdd0"), name("\ufdef"),
        name("\xf4\x8f\xbf\xbe"), name("\xed\xbf\xbf"),
        name("\xf0\x80\x80\xaf"), name("\xed\xa0\x80"), name("\xef\xbf\xbf"),
        name("\xf4\x90\x80\x80"), name("\xf5\x80\x80\x80"), name("\xc2 "),
        name("\xe0\xa0 "), name("\xf0\x90\x80 ")
    };
    for (const auto &item : refused) if (label(item)) return false;
    // A source length, not a C-string scan, sets the boundary.
    const char raw[] = {'Z', 'R'};
    return label({raw, 2, 0}) && !label({"语", 2, 0});
}
static_assert(text_rules());

struct port {
    const language_samples &tags;
    const zr_language_name *names;
    uint16_t size;
    constexpr bool read(zr_language_named_view &v) const {
        v.names = names;
        v.count = size;
        return tags.read(v.menu);
    }
};
constexpr bool same_name(zr_language_name a, zr_language_name b) {
    if (a.bytes != b.bytes || a.rtl != b.rtl || !a.text || !b.text || b.text[b.bytes]) return false;
    for (unsigned i = 0; i < a.bytes; ++i)
        if (a.text[i] != b.text[i]) return false;
    return true;
}

constexpr bool choices() {
    constexpr const char *options[] = {"zh-Hans", "zh-CN", "ar", "x-test"};
    for (unsigned i = 0; i < 6; ++i) {
        zr_control c{};
        zr_language_session s{};
        language_counts hits{};
        auto p = example_samples(hits);
        p.before = {2, 6, 10, ZR_LANGUAGE_ACTIVE, options[0], options, 4, 1, 1};
        const uint16_t slot = i < 4 ? static_cast<uint16_t>(i + 1) : 2;
        p.expected = slot;
        p.next = p.after = p.before;
        p.next.serial = 11;
        p.after.serial = 12;
        p.after.slot = slot;
        p.after.selected = options[slot - 1];
        if (i == 4) ++p.next.catalogue;
        if (i == 5) ++p.after.catalogue;
        char mutable_name[] = "中文";
        const zr_language_name source[] = {
            name(mutable_name), name("中文"), name("عربي", 1), name("X")
        };
        const char *rows[4]{};
        char ids[40]{}, text[32]{};
        zr_language_name labels[4]{};
        zr_language_names_copy out{};
        if (language_names::read(c, s, port{p, source, 4},
                {{rows, ids, 40, 4}, labels, text, 32, 4}, out, clear{}) != ZR_LANGUAGE_FOLLOWING ||
            out.names != labels || out.count != 4 || out.ids.view.slot != 1 ||
            hits.reads != 1 || hits.attempts || out.ids.view.options != rows) return false;
        unsigned offset = 0;
        for (unsigned j = 0; j < 4; ++j) {
            if (!same_name(source[j], labels[j]) || labels[j].text != text + offset) return false;
            offset += labels[j].bytes + 1U;
        }
        mutable_name[0] = '!';
        if (out.bytes != offset || !same_name(name("中文"), labels[0])) return false;
        constexpr zr_language_result status[] = {
            ZR_LANGUAGE_FOLLOWING, ZR_LANGUAGE_CHANGED, ZR_LANGUAGE_CHANGED,
            ZR_LANGUAGE_NATIVE_CHANGED, ZR_LANGUAGE_REFRESH, ZR_LANGUAGE_UNCONFIRMED
        };
        if (select_native(c, s, p, out.ids.view, slot) != status[i] ||
            hits.attempts != (i != 0 && i != 4) || (i < 4 && s.slot != slot) ||
            (i == 3 && c.words) || (i == 5 && s.generation)) return false;
    }
    return true;
}
static_assert(choices());

constexpr bool fixed() {
    zr_control c{};
    c.activity = ZR_PLAYBACK;
    zr_language_session s{};
    language_counts hits{};
    auto p = example_samples(hits);
    p.before = {2, 6, 10, ZR_LANGUAGE_ACTIVE, "x-demo", nullptr, 0, 0, 0};
    const zr_language_name source[] = {name("e\u0301")};
    char ids[7]{}, text[4]{};
    zr_language_name row{};
    zr_language_names_copy out{};
    return language_names::read(c, s, port{p, source, 1},
        {{nullptr, ids, 7, 0}, &row, text, 4, 1}, out, clear{}) == ZR_LANGUAGE_UNMAPPED &&
        c.activity == ZR_PLAYBACK && !c.words && !out.ids.rows && !out.ids.view.can_choose &&
        !out.ids.view.slot && out.ids.bytes == 7 && out.count == 1 && out.bytes == 4 &&
        same_name(source[0], row) && hits.reads == 1 && !hits.attempts;
}
static_assert(fixed());

constexpr bool buffers() {
    const zr_language_name source[] = {name("A"), name("B"), name("C"), name("D")};
    for (unsigned i = 0; i < 6; ++i) {
        zr_control c{};
        zr_language_session s{};
        language_counts hits{};
        auto p = example_samples(hits);
        zr_language_names_copy out{};
        const char *rows[4]{};
        char ids[29]{}, text[9]{};
        ids[0] = ids[28] = text[0] = text[8] = '#';
        zr_language_name labels[4]{};
        zr_language_names_storage m{{rows, ids, 28, 4}, labels, text, 8, 4};
        if (i == 0) m = {};
        if (i == 1) --m.ids.rows;
        if (i == 2) --m.ids.bytes;
        if (i == 3) --m.count;
        if (i == 4) --m.bytes;
        const auto result = language_names::read(c, s, port{p, source, 4}, m, out, clear{});
        if (out.bytes != 8 || out.count != 4 || out.ids.bytes != 28 || out.ids.rows != 4 ||
            hits.reads != 1 || hits.attempts || ids[28] != '#' || text[8] != '#') return false;
        if (i < 5) {
            if (result != ZR_LANGUAGE_SPACE || out.names || out.ids.view.options || out.ids.view.serial ||
                s.generation || c.words || rows[0] || labels[0].text || ids[0] != '#' || text[0] != '#')
                return false;
        } else if (result != ZR_LANGUAGE_FOLLOWING || ids[27] || text[7] ||
                   !same_name(source[3], labels[3])) return false;
    }
    return true;
}
static_assert(buffers());

constexpr bool refresh() {
    // Two reads separated by a resize, locale change or loss of the active view.
    for (unsigned i = 0; i < 6; ++i) {
        language_counts hits{};
        auto p = example_samples(hits);
        zr_control c{};
        zr_language_session s{};
        const zr_language_name small[] = {name("A"), name("B"), name("C"), name("D")};
        const zr_language_name larger[] = {
            name("A"), name("B"), name("C"),
            name("abcdefghijklmnopqrstuvwxyz0123456789abcdefghijklmnopqrstuvwxyz0123456789")
        };
        const char *rows[4]{};
        char ids[28]{}, text[80]{};
        text[0] = text[79] = '!';
        zr_language_name result[4]{};
        zr_language_names_copy out{};
        const zr_language_names_storage all{{rows, ids, 28, 4}, result, text, 79, 4};
        if (language_names::read(c, s, port{p, small, 4}, all, out, clear{}) !=
                ZR_LANGUAGE_FOLLOWING || !out.names || out.bytes != 8) return false;
        const auto last = out.ids.view;
        auto m = all;
        ++p.next.catalogue;
        if (i == 0) m.bytes = 78;
        if (i == 1) p.next.serial = last.serial;
        if (i == 2) p.next.origin = ZR_LANGUAGE_FOCUS;
        if (i == 3) ++p.next.boot;
        if (i == 4) hits.reads = 3;
        const auto state = language_names::read(c, s, port{p, larger, 4}, m, out, clear{});
        if (hits.attempts || hits.reads != (i == 4 ? 4U : 2U) || text[79] != '!' ||
            select_native(c, s, p, last, 4) != ZR_LANGUAGE_REFRESH) return false;
        if (i == 5) {
            if (state != ZR_LANGUAGE_FOLLOWING || out.bytes != 79 || out.names != result ||
                out.ids.view.catalogue != p.next.catalogue || !same_name(larger[3], result[3]))
                return false;
        } else {
            if (s.generation || c.words || !same_name(small[3], result[3])) return false;
            if (i == 0) {
                if (state != ZR_LANGUAGE_SPACE || out.names || out.bytes != 79 ||
                    out.ids.view.selected || out.ids.bytes != 28) return false;
            } else if (state != ZR_LANGUAGE_UNAVAILABLE || out.names != result || out.bytes != 8)
                return false;
        }
    }
    return true;
}
static_assert(refresh());

constexpr bool reject_inputs() {
    for (unsigned i = 0; i < 17; ++i) {
        zr_control c{};
        zr_language_session s{};
        language_counts hits{};
        auto p = example_samples(hits);
        zr_language_names_copy out{};
        out.bytes = 77;
        zr_language_name source[] = {name("A"), name("B"), name("C"), name("D")};
        const char *rows[4]{};
        char ids[28]{}, text[8]{};
        zr_language_name labels[4]{};
        port in{p, source, 4};
        if (i == 0) in.names = nullptr;
        if (i == 12) --in.size;
        if (i == 13) source[3].bytes = 0;
        if (i == 14) source[3].rtl = 9;
        if (i == 15) source[3].text = nullptr;
        if (i == 16) source[3] = {"语", 1, 0};
        unsigned calls = 0;
        if (language_names::read(c, s, in, {{rows, ids, 28, 4}, labels, text, 8, 4}, out,
                native_checks::reject{&calls, i}) != ZR_LANGUAGE_INVALID || c.words || s.generation ||
            out.bytes != 77 || out.names || rows[0] || labels[0].text || ids[0] || text[0] ||
            hits.reads != 1 || hits.attempts) return false;
    }
    return true;
}
static_assert(reject_inputs());

constexpr bool separation() {
    constexpr span c{100, 8, 4}, s{108, 4, 4}, io{112, 8, 4};
    constexpr native_menu::destination ids{{120, 16, 8}, {136, 24, 8}, {160, 33, 1}};
    constexpr span rows{200, 48, 8}, text{248, 4, 1}, none{0, 0, 1};
    using language_names::destination;
    constexpr span bad[] = {c, s, io, ids.copy, ids.rows, ids.text, {0, 2, 1},
                            {UINTPTR_MAX - 1, 2, 1}, {249, 4, 8}};
    for (const auto &v : bad)
        if (destination{ids, rows, v}.separate(c, s, io) ||
            destination{ids, v, text}.separate(c, s, io)) return false;
    constexpr destination full{ids, rows, text};
    return full.separate(c, s, io) && full.apart({252, 8, 4}) &&
           !full.apart({192, 8, 1}) && !full.apart({199, 2, 1}) &&
           !full.apart({248, 1, 1}) && !full.apart({251, 9, 1}) &&
           !full.apart({UINTPTR_MAX - 1, 2, 1}) &&
           destination{ids, none, none}.separate(c, s, io) &&
           !destination{ids, none, none}.separate(c, c, io) &&
           !destination{ids, rows, rows}.separate(c, s, io);
}
static_assert(separation());
} // namespace named_checks
