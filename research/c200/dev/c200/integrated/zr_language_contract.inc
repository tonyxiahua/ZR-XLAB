// Compiler-only input cases. These tags do not describe a particular camera.
constexpr const char *const example_rows[] = {"ja", "en-US", "zh-Hans", "zh-Hant"};
constexpr const zr_language_view example_view{
    4, 7, 10, ZR_LANGUAGE_ACTIVE, "ja", example_rows, 4, 1, 1
};
struct language_counts { unsigned reads, attempts; };
struct language_samples {
    zr_language_view before, next, after;
    language_counts *counts;
    bool enabled, ack;
    uint16_t expected = 4;
    constexpr bool bound() const { return enabled; }
    constexpr bool read(zr_language_view &v) const {
        const unsigned i = counts->reads++;
        if (i >= 3) return false;
        v = i == 0 ? before : i == 1 ? next : after;
        return true;
    }
    constexpr bool choose(const zr_language_view &v, uint16_t slot) const {
        ++counts->attempts;
        return ack && v.serial == next.serial && slot == expected && counts->reads == 2;
    }
};
constexpr language_samples example_samples(language_counts &hits) {
    language_samples p{example_view, example_view, example_view, &hits, true, true};
    p.next.serial = 11;
    p.after.serial = 12;
    p.after.slot = 4;
    p.after.selected = "zh-Hant";
    return p;
}
constexpr bool follow_cases() {
    for (const auto &row : words) {
        zr_control c{};
        zr_language_session s{};
        language_counts hits{};
        auto p = example_samples(hits);
        p.before = {2, 5, 1, ZR_LANGUAGE_ACTIVE, row.tag, nullptr, 0, 0, 0};
        c.activity = ZR_PLAYBACK;
        if (language_follow(c, s, p, nullptr) != ZR_LANGUAGE_FOLLOWING ||
            c.words != &row || c.activity != ZR_PLAYBACK ||
            language_follow(c, s, p, "zh-tw") != ZR_LANGUAGE_BUSY ||
            hits.reads != 1 || hits.attempts) return false;
    }
    return true;
}
constexpr bool choose_cases() {
    zr_control c{};
    zr_language_session s{};
    language_counts hits{};
    const auto p = example_samples(hits);
    if (language_follow(c, s, p, nullptr) != ZR_LANGUAGE_FOLLOWING || c.words != lookup("ja"))
        return false;
    if (language_follow(c, s, p, "ZH_hant") != ZR_LANGUAGE_CHANGED ||
        c.words != lookup("zh-Hant") || c.activity != ZR_READY || hits.attempts != 1 ||
        hits.reads != 3 || s.slot != 4 || s.last_serial != 12 || s.generation != c.generation)
        return false;
    zr_control other{};
    return language_follow(other, s, p, nullptr) == ZR_LANGUAGE_INVALID;
}
constexpr bool denied_cases() {
    for (unsigned i = 0; i < 14; ++i) {
        zr_control c{};
        zr_language_session s{};
        language_counts hits{};
        auto p = example_samples(hits);
        if (language_follow(c, s, p, nullptr) != ZR_LANGUAGE_FOLLOWING) return false;
        const char *wanted = "zh-Hant";
        const char *const ambiguous[] = {"ja", "zh_hant", "en", "zh-Hant"};
        auto expected = ZR_LANGUAGE_UNAVAILABLE;
        switch (i) {
        case 0: p.next.origin = ZR_LANGUAGE_STARTUP_HINT; break;
        case 1: p.next.origin = ZR_LANGUAGE_FOCUS; break;
        case 2: p.next.serial = 10; break;
        case 3: p.next.can_choose = 0; break;
        case 4: p.next.options = ambiguous; break;
        case 5: wanted = "fr"; break;
        case 6: ++p.next.catalogue; expected = ZR_LANGUAGE_REFRESH; break;
        case 7: ++p.next.boot; break;
        case 8: p.next.slot = 2; break;
        case 9: p.enabled = false; break;
        case 10: c.activity = ZR_RECORDING; expected = ZR_LANGUAGE_BUSY; break;
        case 11: wanted = "en-GB"; break;
        case 12: wanted = "zh-TW"; break;
        default: ++c.generation; expected = ZR_LANGUAGE_REFRESH; break;
        }
        if (language_follow(c, s, p, wanted) != expected || hits.attempts) return false;
    }
    return true;
}
constexpr bool uncertain_cases() {
    for (unsigned i = 0; i < 7; ++i) {
        zr_control c{};
        zr_language_session s{};
        language_counts hits{};
        auto p = example_samples(hits);
        if (language_follow(c, s, p, nullptr) != ZR_LANGUAGE_FOLLOWING) return false;
        const char *const changed[] = {"ja", "ar", "zh-Hans", "zh-Hant"};
        switch (i) {
        case 0: p.ack = false; break;
        case 1: p.after.serial = 11; break;
        case 2: p.after.origin = ZR_LANGUAGE_FOCUS; break;
        case 3: ++p.after.catalogue; break;
        case 4: p.after.options = changed; break;
        case 5: ++p.after.boot; break;
        default: p.after.selected = "zh-Hans"; p.after.slot = 3; break;
        }
        if (language_follow(c, s, p, "zh-Hant") != ZR_LANGUAGE_UNCONFIRMED ||
            c.words || s.generation || c.activity != ZR_READY || hits.attempts != 1)
            return false;
    }
    return true;
}
// An artificial adapter list. Two translations are aliases, two long names
// share a prefix, and some choices lack add-on labels entirely.
constexpr const char *const native_rows[] = {
    "ja", "en-US", "en-GB", "sr-Latn", "zh-Hant",
    "en-US-u-ca-islamic-civil", "en-US-u-ca-islamic-umalqura"
};
struct native_route { uint16_t from, to; };
constexpr language_samples native_samples(language_counts &hits, native_route route) {
    const auto [from, to] = route;
    auto p = example_samples(hits);
    p.before = {4, 7, 10, ZR_LANGUAGE_ACTIVE, native_rows[from - 1], native_rows, 7, from, 1};
    p.next = p.after = p.before;
    p.next.serial = 11;
    p.after.serial = 12;
    p.after.slot = p.expected = to;
    p.after.selected = native_rows[to - 1];
    return p;
}
constexpr bool native_pairs(uint16_t from) {
    for (uint16_t to = 1; to <= 7; ++to) {
        zr_control c{};
        zr_language_session s{};
        language_counts hits{};
        const auto p = native_samples(hits, {from, to});
        const auto *before = lookup(p.before.selected);
        const auto *after = lookup(p.after.selected);
        const auto first = before ? ZR_LANGUAGE_FOLLOWING : ZR_LANGUAGE_UNMAPPED;
        const auto last = from == to ? (after ? ZR_LANGUAGE_FOLLOWING : ZR_LANGUAGE_NATIVE_CURRENT)
                                     : (after ? ZR_LANGUAGE_CHANGED : ZR_LANGUAGE_NATIVE_CHANGED);
        if (language_follow(c, s, p, nullptr) != first || c.words != before ||
            select_native(c, s, p, p.before, to) != last || c.words != after ||
            s.slot != to || s.generation != c.generation || c.activity != ZR_READY ||
            hits.attempts != (from != to) || hits.reads != (from == to ? 2u : 3u) ||
            s.last_serial != (from == to ? 11u : 12u)) return false;
        // The displayed view was consumed even when the user kept the same option.
        if (select_native(c, s, p, p.before, to) != ZR_LANGUAGE_REFRESH ||
            hits.attempts != (from != to) || hits.reads != (from == to ? 2u : 3u)) return false;
    }
    return true;
}
constexpr bool draft_only_cases() {
    zr_control c{};
    zr_language_session s{};
    language_counts hits{};
    const auto p = native_samples(hits, {4, 1});
    return select_native(c, s, p, p.before, 1) == ZR_LANGUAGE_INVALID &&
           language_follow(c, s, p, nullptr) == ZR_LANGUAGE_UNMAPPED &&
           language_follow(c, s, p, "sr-Latn") == ZR_LANGUAGE_UNMAPPED &&
           language_follow(c, s, p, "ja") == ZR_LANGUAGE_UNMAPPED &&
           hits.reads == 2 && !hits.attempts && !c.words;
}
constexpr bool stale_choices() {
    for (unsigned i = 0; i < 22; ++i) {
        zr_control c{};
        zr_language_session s{};
        language_counts hits{};
        auto p = native_samples(hits, {4, 6});
        if (language_follow(c, s, p, nullptr) != ZR_LANGUAGE_UNMAPPED) return false;
        auto v = p.before;
        auto to = p.expected;
        const char *altered[7]{};
        for (unsigned j = 0; j < 7; ++j) altered[j] = native_rows[j];
        auto expected = ZR_LANGUAGE_REFRESH;
        switch (i) {
        case 0: ++v.serial; break;
        case 1: ++v.boot; break;
        case 2: ++v.catalogue; break;
        case 3: v.slot = 1; v.selected = "ja"; break;
        case 4: ++c.generation; break;
        case 5: p.next.options = altered; altered[1] = "en-AU"; break;
        case 6: p.next.options = altered; altered[3] = p.next.selected = "sr-Latn-RS"; break;
        case 7: p.next.slot = 7; p.next.selected = native_rows[6]; break;
        case 8: p.next.can_choose = 0; break;
        case 9: p.next.catalogue = 8; break;
        case 10: v.origin = ZR_LANGUAGE_FOCUS; expected = ZR_LANGUAGE_UNAVAILABLE; break;
        case 11: v.can_choose = 0; expected = ZR_LANGUAGE_UNAVAILABLE; break;
        case 12: to = 0; expected = ZR_LANGUAGE_UNAVAILABLE; break;
        case 13: to = 8; expected = ZR_LANGUAGE_UNAVAILABLE; break;
        case 14: v.options = altered; altered[0] = "SR_latn"; expected = ZR_LANGUAGE_UNAVAILABLE; break;
        case 15: v.options = altered; altered[0] = native_rows[5]; expected = ZR_LANGUAGE_UNAVAILABLE; break;
        case 16: c.activity = ZR_PLAYBACK; expected = ZR_LANGUAGE_BUSY; break;
        case 17: c.activity = ZR_RECORDING; expected = ZR_LANGUAGE_BUSY; break;
        case 18: p.enabled = false; expected = ZR_LANGUAGE_UNAVAILABLE; break;
        case 19: p.next.serial = UINT64_MAX; expected = ZR_LANGUAGE_UNAVAILABLE; break;
        case 20: p.next.options = altered; altered[1] = "en--GB"; expected = ZR_LANGUAGE_UNAVAILABLE; break;
        default: p.next.options = altered; altered[5] = native_rows[6]; break;
        }
        const bool read_again = (i >= 5 && i <= 9) || i >= 18;
        if (select_native(c, s, p, v, to) != expected || hits.attempts ||
            hits.reads != (read_again ? 2u : 1u)) return false;
    }
    return true;
}
constexpr bool failed_native_changes() {
    for (unsigned i = 0; i < 6; ++i) {
        zr_control c{};
        zr_language_session s{};
        language_counts hits{};
        auto p = native_samples(hits, {2, 6});
        if (language_follow(c, s, p, nullptr) != ZR_LANGUAGE_FOLLOWING) return false;
        switch (i) {
        case 0: p.ack = false; break;
        case 1: p.after.selected = native_rows[6]; p.after.slot = 7; break;
        case 2: p.after.serial = 11; break;
        case 3: --p.after.count; break;
        case 4: ++p.after.boot; break;
        default: p.after.can_choose = 0; break;
        }
        if (select_native(c, s, p, p.before, 6) != ZR_LANGUAGE_UNCONFIRMED ||
            s.generation || c.words || c.activity != ZR_READY ||
            select_native(c, s, p, p.before, 6) != ZR_LANGUAGE_REFRESH ||
            hits.attempts != 1 || hits.reads != (i ? 3u : 2u)) return false;
    }
    return true;
}
static_assert(native_pairs(1) && native_pairs(2));
static_assert(native_pairs(3) && native_pairs(4));
static_assert(native_pairs(5) && native_pairs(6) && native_pairs(7));
static_assert(draft_only_cases() && stale_choices() && failed_native_changes());
static_assert(!native_tag(nullptr) && !native_tag("") && !native_tag("-a") && !native_tag("a_"));
static_assert(!native_tag("x--y") && !native_tag("en GB") && !native_tag("en/GB"));
static_assert(native_tag("123456789012345678901234567890123456789012345678901234567890123"));
static_assert(!native_tag("1234567890123456789012345678901234567890123456789012345678901234"));
static_assert(native_equal("EN_us_U_CA_Islamic_Civil", native_rows[5]));
static_assert(!native_equal(native_rows[5], native_rows[6]));
static_assert(follow_cases());
static_assert(choose_cases());
static_assert(denied_cases());
static_assert(uncertain_cases());
static_assert(unique_slot(example_view, "en_US") == 2);
static_assert(unique_slot(example_view, "zh-Hans") == 3);
static_assert(!unique_slot(example_view, "en-GB") && !unique_slot(example_view, "zh-CN"));
static_assert(!unique_slot(example_view, "ko"));
static_assert(!native_view({1, 2, 3, ZR_LANGUAGE_ACTIVE, "ja", nullptr, 0, 0, 1}));
