#include "zr_text.h"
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
constexpr const zr_words *lookup(const char *tag) {
    if (!tag || !*tag) return nullptr;
    if (same(tag, "zh-cn-prc") || same(tag, "zh-hans") || same(tag, "zh-hans-cn"))
        tag = "zh-cn";
    if (same(tag, "zh-hant") || same(tag, "zh-hant-tw"))
        tag = "zh-tw";
    if (same(tag, "nb") || same(tag, "nb-no"))
        tag = "no";
    if (same(tag, "sr-cyrl"))
        tag = "sr";
    for (const auto &w : words)
        if (same(w.tag, tag)) return &w;
    return nullptr;
}
constexpr bool complete() {
    for (const auto &w : words) {
        if (lookup(w.tag) != &w || (w.rtl == 1) != same(w.tag, "ar")) return false;
        const char *values[] = {w.share, w.choose, w.send, w.cancel, w.sending, w.sent, w.failed,
                                w.jpeg_only, w.untrusted, w.low, w.high, w.lock, w.pre_capture};
        for (const auto *v : values)
            if (!v || !*v) return false;
    }
    return true;
}
static_assert(count == 32 && complete());
static_assert(lookup("zh_CN_PRC") == lookup("zh-Hans"));
static_assert(lookup("zh-Hant") == lookup("ZH_tw"));
static_assert(lookup("zh-CN") != lookup("zh-TW"));
static_assert(!lookup(nullptr) && !lookup("xx") && !lookup("zh"));
static_assert(lookup("AR")->rtl && !lookup("ja")->rtl);

constexpr const char *message(const zr_words &w, const zr_share &s) {
    switch (s.phase) {
    case ZR_SHARE_PICK: return w.choose;
    case ZR_SHARE_CONFIRM: return w.send;
    case ZR_SHARE_SENDING: return w.sending;
    case ZR_SHARE_CLOSING:
    case ZR_SHARE_IDLE:
        if (s.status == ZR_SHARE_OK) return w.sent;
        if (s.status == ZR_SHARE_UNTRUSTED) return w.untrusted;
        if (s.status == ZR_SHARE_PENDING || s.status == ZR_SHARE_CANCELLED) return w.share;
        return w.failed;
    }
    return nullptr;
}
} // namespace

extern "C" const zr_words *zr_text_for(const char *tag) { return lookup(tag); }
extern "C" unsigned zr_text_count(void) { return count; }
extern "C" const zr_words *zr_text_at(unsigned i) { return i < count ? &words[i] : nullptr; }
extern "C" const char *zr_share_message(const zr_words *w, const zr_share *s) {
    return w && s ? message(*w, *s) : nullptr;
}
