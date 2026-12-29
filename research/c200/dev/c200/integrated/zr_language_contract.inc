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
    constexpr bool bound() const { return enabled; }
    constexpr bool read(zr_language_view &v) const {
        const unsigned i = counts->reads++;
        if (i >= 3) return false;
        v = i == 0 ? before : i == 1 ? next : after;
        return true;
    }
    constexpr bool choose(const zr_language_view &v, uint16_t slot) const {
        ++counts->attempts;
        return ack && v.serial == next.serial && slot == 4 && counts->reads == 2;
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
static_assert(follow_cases());
static_assert(choose_cases());
static_assert(denied_cases());
static_assert(uncertain_cases());
static_assert(unique_slot(example_view, "en_US") == 2);
static_assert(unique_slot(example_view, "zh-Hans") == 3);
static_assert(!unique_slot(example_view, "en-GB") && !unique_slot(example_view, "zh-CN"));
static_assert(!unique_slot(example_view, "ko"));
static_assert(!native_view({1, 2, 3, ZR_LANGUAGE_ACTIVE, "ja", nullptr, 0, 0, 1}));
