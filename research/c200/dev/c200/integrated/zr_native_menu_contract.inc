// Synthetic menu observations for constant evaluation only.
namespace native_checks {
using native_menu::destination;
using native_menu::span;
struct clear {
    template<class T> constexpr bool operator()(const T *, unsigned) const { return true; }
};
constexpr bool bytes_equal(const char *a, const char *b) {
    for (unsigned i = 0; i < 64; ++i) {
        if (a[i] != b[i]) return false;
        if (!a[i]) return true;
    }
    return false;
}
constexpr bool storage_order() {
    constexpr span ctl{100, 8, 4}, state{108, 4, 4}, io{112, 8, 4};
    constexpr span out{120, 16, 8}, rows{136, 24, 8}, text{160, 33, 1};
    constexpr span nil{0, 0, 1}, invalid{0, 3, 1}, overflow{UINTPTR_MAX - 3, 4, 1};
    constexpr destination d{out, rows, text};
    if (!d.separate(ctl, state, io) || !d.apart({193, 2, 1}) ||
        d.apart({119, 2, 1}) || d.apart({140, 2, 1}) || d.apart({192, 2, 1}) ||
        d.apart(overflow) || d.separate(ctl, ctl, io) || d.separate(out, state, io) ||
        d.separate(ctl, text, io) || d.separate(ctl, state, rows)) return false;
    return destination{out, nil, nil}.separate(ctl, state, io) &&
           destination{out, nil, text}.separate(ctl, state, io) &&
           !destination{out, out, text}.separate(ctl, state, io) &&
           !destination{out, rows, out}.separate(ctl, state, io) &&
           !destination{out, rows, rows}.separate(ctl, state, io) &&
           !destination{invalid, nil, nil}.separate(ctl, state, io) &&
           !destination{out, invalid, nil}.separate(ctl, state, io) &&
           !destination{out, nil, overflow}.separate(ctl, state, io) &&
           !destination{out, {137, 8, 8}, nil}.separate(ctl, state, io);
}
static_assert(storage_order());

constexpr bool short_then_ready() {
    for (unsigned i = 0; i < 3; ++i) {
        language_counts hits{};
        auto p = example_samples(hits);
        zr_control c{};
        zr_language_session s{};
        zr_language_copy out{example_view, 0, 0};
        const char *rows[5]{};
        char text[31]{};
        text[0] = text[30] = '#';
        // Selected "ja" plus the four NUL-terminated IDs = 3+3+6+8+8.
        zr_language_storage memory{rows, text, 28, 4};
        auto short_memory = memory;
        if (i == 0) short_memory = {};
        else if (i == 1) short_memory.bytes = 27;
        else short_memory.rows = 3;
        if (native_menu::read(c, s, p, short_memory, out, clear{}) != ZR_LANGUAGE_SPACE ||
            c.words || s.generation || s.last_serial != 10 || out.view.serial || out.view.options ||
            out.bytes != 28 || out.rows != 4 || rows[0] || text[0] != '#' || hits.reads != 1 ||
            select_native(c, s, p, p.before, 4) != ZR_LANGUAGE_REFRESH || hits.attempts)
            return false;
        if (native_menu::read(c, s, p, memory, out, clear{}) != ZR_LANGUAGE_FOLLOWING ||
            !native_equal(out.view.selected, "ja") || !same_list(out.view, p.next) ||
            out.view.serial != 11 || out.view.selected != text || out.view.options != rows ||
            rows[0] != text + 3 || rows[3] != text + 20 || text[27] || text[30] != '#' ||
            rows[4] || hits.attempts || hits.reads != 2) return false;
    }
    return true;
}
static_assert(short_then_ready());

constexpr bool fixed() {
    constexpr char long_id[] = "123456789012345678901234567890123456789012345678901234567890123";
    zr_control c{};
    zr_language_session s{};
    zr_language_copy out{};
    language_counts hits{};
    auto p = example_samples(hits);
    p.before = {2, 5, 1, ZR_LANGUAGE_ACTIVE, long_id, nullptr, 0, 0, 0};
    char text[65]{};
    text[64] = 'X';
    c.activity = ZR_PLAYBACK;
    const auto result = native_menu::read(c, s, p, {nullptr, text, 64, 0}, out, clear{});
    return result == ZR_LANGUAGE_UNMAPPED && !c.words && c.activity == ZR_PLAYBACK &&
           !out.rows && !out.view.options && !out.view.slot && !out.view.can_choose &&
           out.view.selected == text && bytes_equal(text, long_id) && text[64] == 'X' &&
           out.bytes == 64 && select_native(c, s, p, out.view, 1) == ZR_LANGUAGE_BUSY &&
           hits.reads == 1 && !hits.attempts;
}
static_assert(fixed());

constexpr bool detached_pairs() {
    for (uint16_t from = 1; from <= 7; ++from) {
        for (uint16_t to = 1; to <= 7; ++to) {
            zr_control c{};
            zr_language_session s{};
            zr_language_copy out{};
            language_counts hits{};
            const auto p = native_samples(hits, {from, to});
            const char *rows[7]{};
            char text[128]{};
            const auto result = native_menu::read(c, s, p, {rows, text, 128, 7}, out, clear{});
            const auto expected = lookup(native_rows[from - 1]) ? ZR_LANGUAGE_FOLLOWING :
                                                                    ZR_LANGUAGE_UNMAPPED;
            if (result != expected || out.rows != 7 || out.view.slot != from ||
                out.view.serial != 10 || !same_list(out.view, p.before) || hits.attempts ||
                hits.reads != 1 || !bytes_equal(out.view.selected, native_rows[from - 1]))
                return false;
            // Compare each pointer to its exact expected offset. Relational
            // comparisons with storage outside text would be unspecified.
            unsigned offset = 1;
            while (native_rows[from - 1][offset - 1]) ++offset;
            for (unsigned j = 0; j < 7; ++j) {
                if (offset >= sizeof(text) || rows[j] != text + offset ||
                    !bytes_equal(rows[j], native_rows[j])) return false;
                unsigned index = 0;
                do { ++offset; } while (native_rows[j][index++]);
            }
            if (offset != out.bytes) return false;
            const auto *labels = lookup(native_rows[to - 1]);
            const auto status = from == to ? (labels ? ZR_LANGUAGE_FOLLOWING : ZR_LANGUAGE_NATIVE_CURRENT)
                                           : (labels ? ZR_LANGUAGE_CHANGED : ZR_LANGUAGE_NATIVE_CHANGED);
            if (select_native(c, s, p, out.view, to) != status || c.words != labels || s.slot != to ||
                hits.attempts != (from != to) || hits.reads != (from == to ? 2U : 3U) ||
                select_native(c, s, p, out.view, to) != ZR_LANGUAGE_REFRESH) return false;
        }
    }
    return true;
}
static_assert(detached_pairs());

// The adapter reuses its scratch between calls. Edits to either copied
// identifiers or the live catalogue must not redirect a previous choice.
constexpr bool reuse() {
    for (unsigned variant = 0; variant < 6; ++variant) {
        language_counts hits{};
        auto p = example_samples(hits);
        char current_name[] = "JA";
        char second_name[] = "EN_us";
        const char *original[] = {"ja", second_name, "zh-Hans", "zh-Hant"};
        p.before.options = original;
        p.before.selected = current_name;
        zr_language_session s{};
        zr_control c{};
        zr_language_copy out{};
        const char *rows[4]{};
        char text[28]{};
        if (native_menu::read(c, s, p, {rows, text, 28, 4}, out, clear{}) != ZR_LANGUAGE_FOLLOWING)
            return false;
        current_name[0] = 'X';
        second_name[0] = 'Z';
        original[3] = "fr";
        if (!bytes_equal(out.view.selected, "JA") || !bytes_equal(rows[0], "ja") ||
            !bytes_equal(rows[1], "EN_us") || !bytes_equal(rows[3], "zh-Hant")) return false;
        const char *other[] = {"ja", "en-GB", "zh-Hans", "zh-Hant"};
        auto status = ZR_LANGUAGE_REFRESH;
        switch (variant) {
        case 0: p.next.options = other; break;
        case 1: p.next.can_choose = 0; break;
        case 2: ++p.next.catalogue; break;
        case 3: ++c.generation; break;
        case 4: rows[3] = "zh-Hans"; status = ZR_LANGUAGE_UNAVAILABLE; break;
        default: rows[1] = "en-GB"; break;
        }
        if (select_native(c, s, p, out.view, 4) != status || hits.attempts) return false;
    }
    return true;
}
static_assert(reuse());

struct changing {
    const char **live;
    unsigned *visits;
    constexpr bool bound() const { return true; }
    constexpr bool read(zr_language_view &v) const {
        v = example_view;
        v.options = live;
        v.serial += (*visits)++;
        if (*visits == 3) {
            // A list revision during readback that did not change the
            // requested slot, catalogue number, or the live array address.
            live[1] = "en-GB";
            v.selected = "zh-Hant";
            v.slot = 4;
        }
        return true;
    }
    constexpr bool choose(const zr_language_view &, uint16_t slot) const {
        return *visits == 2 && slot == 4;
    }
};
constexpr bool amended_after_choice() {
    const char *live[] = {"ja", "en-US", "zh-Hans", "zh-Hant"};
    unsigned visits = 0;
    const changing p{live, &visits};
    zr_language_session s{};
    zr_control c{};
    zr_language_copy copy{};
    const char *rows[4]{};
    char text[28]{};
    return native_menu::read(c, s, p, {rows, text, 28, 4}, copy, clear{}) == ZR_LANGUAGE_FOLLOWING &&
           copy.bytes == sizeof(text) && !text[2] && !text[5] && !text[11] &&
           !text[19] && !text[27] &&
           select_native(c, s, p, copy.view, 4) == ZR_LANGUAGE_UNCONFIRMED &&
           visits == 3 && !c.words && !s.generation && native_equal(rows[1], "en-US");
}
static_assert(amended_after_choice());

struct reject {
    unsigned *calls, at;
    template<class T> constexpr bool operator()(const T *, unsigned) const {
        return ++*calls != at;
    }
};
constexpr bool refuse() {
    for (unsigned i = 0; i < 10; ++i) {
        language_counts hits{};
        auto p = example_samples(hits);
        zr_language_session s{};
        zr_control c{};
        zr_language_copy out{};
        out.bytes = 71;
        unsigned calls = 0;
        auto expected = ZR_LANGUAGE_INVALID;
        if (i == 0) { p.before.origin = ZR_LANGUAGE_FOCUS; expected = ZR_LANGUAGE_UNAVAILABLE; }
        if (i == 7) { c.activity = ZR_RECORDING_D65; expected = ZR_LANGUAGE_BUSY; }
        if (i == 8) { s.boot = 89; expected = ZR_LANGUAGE_UNAVAILABLE; }
        if (i == 9) { p.before.options = nullptr; expected = ZR_LANGUAGE_UNAVAILABLE; }
        const char *rows[4]{};
        char text[28]{};
        text[0] = '#';
        if (native_menu::read(c, s, p, {rows, text, 28, 4}, out, reject{&calls, i}) != expected ||
            out.bytes != 71 || out.view.serial || text[0] != '#' || rows[0] || hits.attempts ||
            hits.reads != (i == 7 ? 0U : 1U) || c.words || s.generation) return false;
    }
    return true;
}
static_assert(refuse());
} // namespace native_checks
