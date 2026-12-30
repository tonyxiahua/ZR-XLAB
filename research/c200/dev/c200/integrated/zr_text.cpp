#include "zr_control.h"
#include "zr_native_menu.h"
#include "zr_language_names.h"
namespace {
constexpr zr_words words[] = {
#include "zr_words.inc"
};
constexpr unsigned count = sizeof(words) / sizeof(words[0]);
constexpr char fold(char c) {
    return c == '_' ? '-' : c >= 'A' && c <= 'Z' ? static_cast<char>(c - 'A' + 'a') : c;
}
constexpr bool same(const char *a, const char *b) {
    if (!a || !b) return false;
    for (unsigned i = 0; i < 16; ++i) {
        if (fold(a[i]) != fold(b[i])) return false;
        if (!b[i]) return true;
    }
    return false;
}
// Explicit aliases only. Never fall back to a different script, a guessed
// region, or English. None of these strings identify a firmware region.
struct alias { const char *spelling, *canonical; };
constexpr alias aliases[] = {
    {"ar-SA", "ar"}, {"bg-BG", "bg"}, {"cs-CZ", "cs"}, {"da-DK", "da"},
    {"de-DE", "de"}, {"el-GR", "el"}, {"en-GB", "en"}, {"en-US", "en"},
    {"es-ES", "es"}, {"et-EE", "et"}, {"fi-FI", "fi"}, {"fr-FR", "fr"},
    {"hu-HU", "hu"}, {"id-ID", "id"}, {"it-IT", "it"}, {"ja-JP", "ja"},
    {"kk-KZ", "kk"}, {"ko-KR", "ko"}, {"lt-LT", "lt"}, {"lv-LV", "lv"},
    {"nl-NL", "nl"}, {"no-NO", "no"}, {"nb", "no"}, {"nb-NO", "no"},
    {"pl-PL", "pl"}, {"pt-PT", "pt"}, {"ro-RO", "ro"}, {"ru-RU", "ru"},
    {"sk-SK", "sk"}, {"sl-SI", "sl"}, {"sr-Cyrl", "sr"}, {"sr-Cyrl-RS", "sr"},
    {"sv-SE", "sv"}, {"tr-TR", "tr"}, {"zh-cn-prc", "zh-cn"},
    {"zh-Hans", "zh-cn"}, {"zh-Hans-CN", "zh-cn"}, {"zh-Hans-SG", "zh-cn"},
    {"zh-Hant", "zh-tw"}, {"zh-Hant-TW", "zh-tw"}, {"zh-Hant-HK", "zh-tw"}
};
constexpr const zr_words *canonical(const char *tag) {
    for (const auto &w : words)
        if (same(w.tag, tag)) return &w;
    return nullptr;
}
constexpr const zr_words *lookup(const char *tag) {
    if (!tag || !*tag) return nullptr;
    if (const auto *w = canonical(tag)) return w;
    for (const auto &a : aliases)
        if (same(a.spelling, tag)) return canonical(a.canonical);
    return nullptr;
}

struct video_row {
    const char *tag;
    const char *terms[ZR_LABEL_SLOG3_CINE];
};
constexpr video_row video[] = {
#include "zr_video_words.inc"
};
static_assert(sizeof(video) / sizeof(video[0]) == count);
constexpr zr_caption caption(const zr_words *w, zr_video_label key) {
    if (!w) return {};
    for (unsigned i = 0; i < count; ++i) {
        if (w != &words[i]) continue;
        if (static_cast<unsigned>(key) < ZR_LABEL_SLOG3_CINE)
            return {video[i].terms[key], w->rtl};
        switch (key) {
        case ZR_LABEL_SLOG3_CINE: return {"S-Log3 / S-Gamut3.Cine", 0};
        case ZR_LABEL_LOG3G10: return {"Log3G10", 0};
        case ZR_LABEL_OPEN_GATE: return {"3:2 Open Gate", 0};
        default: return {};
        }
    }
    return {};
}
constexpr bool complete() {
    for (unsigned i = 0; i < count; ++i) {
        const auto &w = words[i];
        if (lookup(w.tag) != &w || w.rtl > 1 || (w.rtl == 1) != same(w.tag, "ar") ||
            !same(video[i].tag, w.tag)) return false;
        const char *values[] = {w.share, w.choose, w.send, w.cancel, w.sending, w.sent, w.failed,
                                w.jpeg_only, w.untrusted, w.low, w.high, w.lock, w.pre_capture};
        for (const auto *v : values)
            if (!v || !*v) return false;
        for (unsigned j = 0; j <= ZR_LABEL_OPEN_GATE; ++j) {
            const auto c = caption(&w, static_cast<zr_video_label>(j));
            if (!c.text || !*c.text || c.rtl != (j < ZR_LABEL_SLOG3_CINE ? w.rtl : 0))
                return false;
        }
    }
    return true;
}
constexpr bool aliases_ok() {
    for (const auto &a : aliases) {
        if (canonical(a.spelling) || !canonical(a.canonical) ||
            lookup(a.spelling) != canonical(a.canonical)) return false;
        for (const auto &b : aliases)
            if (&a != &b && same(a.spelling, b.spelling)) return false;
    }
    return true;
}
static_assert(count == 32 && complete());
static_assert(aliases_ok());
static_assert(lookup("zh_CN_PRC") == lookup("zh-Hans"));
static_assert(lookup("zh-Hant") == lookup("ZH_tw"));
static_assert(lookup("zh-CN") != lookup("zh-TW"));
static_assert(!lookup(nullptr) && !lookup("xx") && !lookup("zh"));
static_assert(!lookup("sr-Latn") && !lookup("zh-Hant-CN") && !lookup("en-US-extra"));
static_assert(lookup("AR")->rtl && !lookup("ja")->rtl);
static_assert(!caption(nullptr, ZR_LABEL_OPEN_GATE).text);
static_assert(caption(lookup("ar"), ZR_LABEL_COLOUR).rtl &&
              !caption(lookup("ar"), ZR_LABEL_SLOG3_CINE).rtl);
static_assert(!caption(lookup("en"), static_cast<zr_video_label>(15)).text);

constexpr const char *message(const zr_words &w, const zr_share &s) {
    switch (s.phase) {
    case ZR_SHARE_PICK: return w.choose;
    case ZR_SHARE_CONFIRM: return w.send;
    case ZR_SHARE_SENDING: return w.sending;
    case ZR_SHARE_RELEASING:
        if (s.status == ZR_SHARE_MATCHED) return w.sending;
        if (s.status == ZR_SHARE_UNTRUSTED) return w.untrusted;
        return s.status == ZR_SHARE_CANCELLED ? w.share : w.failed;
    case ZR_SHARE_CLOSING:
    case ZR_SHARE_IDLE:
        if (s.phase == ZR_SHARE_IDLE && s.status == ZR_SHARE_MATCHED) return w.sent;
        if (s.status == ZR_SHARE_OK) return w.sent;
        if (s.status == ZR_SHARE_UNTRUSTED) return w.untrusted;
        if (s.status == ZR_SHARE_PENDING || s.status == ZR_SHARE_CANCELLED) return w.share;
        return w.failed;
    }
    return nullptr;
}
constexpr bool receipt_labels() {
    zr_share s{};
    for (const auto &w : words) {
        s.phase = ZR_SHARE_RELEASING;
        s.status = ZR_SHARE_MATCHED;
        if (message(w, s) != w.sending) return false;
        s.phase = ZR_SHARE_IDLE;
        if (message(w, s) != w.sent) return false;
        s.status = ZR_SHARE_MISMATCH;
        if (message(w, s) != w.failed) return false;
        s.phase = ZR_SHARE_RELEASING;
        if (message(w, s) != w.failed) return false;
        s.status = ZR_SHARE_UNTRUSTED;
        if (message(w, s) != w.untrusted) return false;
    }
    return true;
}
static_assert(receipt_labels());
#include "zr_language.inc"
#include "zr_native_menu.inc"
#include "zr_language_names.inc"
#include "zr_language_contract.inc"
#include "zr_native_menu_contract.inc"
#include "zr_language_names_contract.inc"
} // namespace

extern "C" zr_language_result zr_language_follow(zr_control *control, zr_language_session *session,
                                                  const zr_language_io *io, const char *target) {
    if (!control || !session || !io || !io->read) return ZR_LANGUAGE_INVALID;
    const language_io port{*io};
    return language_follow(*control, *session, port, target);
}

extern "C" zr_language_result zr_language_read_native(zr_control *c, zr_language_session *s,
    const zr_language_io *io, zr_language_storage memory, zr_language_copy *out) {
    using native_menu::region;
    const native_menu::destination dst{region(out, 1), region(memory.options, memory.rows),
                                       region(memory.text, memory.bytes)};
    if (!dst.separate(region(c, 1), region(s, 1), region(io, 1)) || !io->read)
        return ZR_LANGUAGE_INVALID;
    return native_menu::read(*c, *s, language_io{*io}, memory, *out, dst);
}

extern "C" zr_language_result zr_language_read_names(zr_control *c, zr_language_session *s,
    const zr_language_names_io *io, zr_language_names_storage memory, zr_language_names_copy *out) {
    using native_menu::region;
    const language_names::destination dst{
        {region(out, 1), region(memory.ids.options, memory.ids.rows),
         region(memory.ids.text, memory.ids.bytes)},
        region(memory.names, memory.count), region(memory.text, memory.bytes)};
    if (!dst.separate(region(c, 1), region(s, 1), region(io, 1)) || !io->read)
        return ZR_LANGUAGE_INVALID;
    return language_names::read(*c, *s, language_names::input{*io}, memory, *out, dst);
}

extern "C" zr_language_result zr_language_select_native(zr_control *control,
    zr_language_session *session, const zr_language_io *io,
    const zr_language_view *displayed, uint16_t slot) {
    if (!control || !session || !io || !io->read || !displayed) return ZR_LANGUAGE_INVALID;
    return select_native(*control, *session, language_io{*io}, *displayed, slot);
}

extern "C" const zr_words *zr_text_for(const char *tag) { return lookup(tag); }
extern "C" unsigned zr_text_count(void) { return count; }
extern "C" const zr_words *zr_text_at(unsigned i) { return i < count ? &words[i] : nullptr; }
extern "C" const char *zr_share_message(const zr_words *w, const zr_share *s) {
    return w && s ? message(*w, *s) : nullptr;
}
extern "C" zr_caption zr_video_caption(const zr_words *w, zr_video_label label) {
    return caption(w, label);
}
