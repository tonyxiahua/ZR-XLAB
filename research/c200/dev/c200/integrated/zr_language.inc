// Native language selection and a translation lookup have different inputs.
// Never derive a hardware list from words[], a guide edition or a UI hint.
// Tags identify enabled options, not glyphs or draft locales. A tag can be
// longer than the short names accepted by the add-on translation table.
constexpr bool native_tag(const char *tag) {
    if (!tag) return false;
    bool component = false;
    for (unsigned i = 0; i < 64; ++i) {
        const char ch = fold(tag[i]);
        if (!ch) return component;
        if (ch == '-' && component) component = false;
        else if ((ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9')) component = true;
        else return false;
    }
    return false;
}
constexpr bool native_equal(const char *a, const char *b) {
    if (!a || !b) return false;
    for (unsigned i = 0; i < 64; ++i) {
        if (fold(a[i]) != fold(b[i])) return false;
        if (!b[i]) return true;
    }
    return false;
}
constexpr bool native_view(const zr_language_view &v) {
    if (!v.boot || !v.catalogue || !v.serial || v.origin != ZR_LANGUAGE_ACTIVE ||
        !native_tag(v.selected) || v.can_choose > 1) return false;
    if (!v.count) return !v.options && !v.slot && !v.can_choose;
    if (!v.options || !v.slot || v.slot > v.count) return false;
    for (unsigned i = 0; i < v.count; ++i)
        if (!native_tag(v.options[i])) return false;
    return native_equal(v.selected, v.options[v.slot - 1]);
}
constexpr uint16_t unique_slot(const zr_language_view &v, const char *requested) {
    uint16_t slot = 0;
    for (unsigned i = 0; i < v.count; ++i) {
        // Draft aliases never authorize a different native language variant.
        if (!native_equal(v.options[i], requested)) continue;
        if (slot) return 0;
        slot = static_cast<uint16_t>(i + 1);
    }
    return slot;
}
constexpr bool same_list(const zr_language_view &a, const zr_language_view &b) {
    if (a.boot != b.boot || a.catalogue != b.catalogue ||
        a.can_choose != b.can_choose || a.count != b.count) return false;
    for (unsigned i = 0; i < a.count; ++i)
        if (!native_equal(a.options[i], b.options[i])) return false;
    return true;
}
struct language_io {
    const zr_language_io &io;
    constexpr bool bound() const { return io.choose_if_current != nullptr; }
    bool read(zr_language_view &v) const { return io.read(io.context, &v) == 1; }
    bool choose(const zr_language_view &v, uint16_t slot) const {
        return io.choose_if_current(io.context, &v, slot) == 1;
    }
};
template<class Port>
constexpr bool acquire_language(const Port &port, zr_language_session &s, zr_language_view &v) {
    if (!port.read(v) || v.serial <= s.last_serial) return false;
    s.last_serial = v.serial;
    return native_view(v);
}
constexpr void remember(zr_control &c, zr_language_session &s, const zr_language_view &v) {
    s.catalogue = v.catalogue;
    s.boot = v.boot;
    s.slot = v.slot;
    s.generation = c.generation;
    c.words = lookup(v.selected);
}
template<class Port>
constexpr zr_language_result follow_active(zr_control &c, zr_language_session &s,
                                           const Port &port, const char *requested,
                                           const zr_language_view *displayed) {
    zr_language_view v{};
    const auto *previous = c.words;
    c.words = nullptr;
    const bool observed = s.generation == c.generation - 1 && s.generation != 0;
    s.generation = 0;
    if (!acquire_language(port, s, v) || (s.boot && v.boot != s.boot)) return ZR_LANGUAGE_UNAVAILABLE;
    const bool unchanged = observed && s.boot == v.boot && s.catalogue == v.catalogue &&
                           s.slot == v.slot && previous == lookup(v.selected);
    remember(c, s, v);
    if (!c.words && !displayed) return ZR_LANGUAGE_UNMAPPED;
    if (!requested) return ZR_LANGUAGE_FOLLOWING;
    if (!unchanged || (displayed && (!same_list(*displayed, v) ||
        !native_equal(displayed->selected, v.selected)))) return ZR_LANGUAGE_REFRESH;
    if (native_equal(requested, v.selected))
        return c.words ? ZR_LANGUAGE_FOLLOWING : ZR_LANGUAGE_NATIVE_CURRENT;
    if (!port.bound() || !v.can_choose || v.serial == UINT64_MAX) return ZR_LANGUAGE_UNAVAILABLE;
    const auto slot = unique_slot(v, requested);
    if (!slot) return ZR_LANGUAGE_UNAVAILABLE;
    // A failed callback may still have had a side effect. Drop old labels
    // until a fresh active selection is known. Never issue a second request.
    s.generation = 0;
    c.words = nullptr;
    zr_language_view after{};
    if (!port.choose(v, slot) || !acquire_language(port, s, after) || !same_list(v, after) ||
        (displayed && !same_list(*displayed, after)) ||
        after.slot != slot || !native_equal(after.selected, requested)) return ZR_LANGUAGE_UNCONFIRMED;
    remember(c, s, after);
    return c.words ? ZR_LANGUAGE_CHANGED : ZR_LANGUAGE_NATIVE_CHANGED;
}
template<class Port>
constexpr zr_language_result language_follow(zr_control &c, zr_language_session &s, const Port &port,
                                             const char *requested,
                                             const zr_language_view *displayed = nullptr) {
    if (s.owner && s.owner != &c) return ZR_LANGUAGE_INVALID;
    if ((c.activity != ZR_READY && (c.activity != ZR_PLAYBACK || requested)) ||
        c.generation == UINT64_MAX) return ZR_LANGUAGE_BUSY;
    if (!displayed && requested && !lookup(requested)) return ZR_LANGUAGE_UNMAPPED;
    const auto previous = c.activity;
    c.activity = ZR_CHANGING_LANGUAGE;
    ++c.generation;
    s.owner = &c;
    const auto outcome = follow_active(c, s, port, requested, displayed);
    c.activity = previous;
    return outcome;
}
template<class Port>
constexpr zr_language_result select_native(zr_control &c, zr_language_session &s,
                                           const Port &port, const zr_language_view &view,
                                           uint16_t slot) {
    if (s.owner != &c) return ZR_LANGUAGE_INVALID;
    if (c.activity != ZR_READY || c.generation == UINT64_MAX) return ZR_LANGUAGE_BUSY;
    if (!s.generation || s.generation != c.generation || view.serial != s.last_serial ||
        view.boot != s.boot || view.catalogue != s.catalogue || view.slot != s.slot)
        return ZR_LANGUAGE_REFRESH;
    if (!native_view(view) || !view.can_choose || !slot || slot > view.count ||
        unique_slot(view, view.selected) != view.slot) return ZR_LANGUAGE_UNAVAILABLE;
    const char *target = view.options[slot - 1];
    if (unique_slot(view, target) != slot) return ZR_LANGUAGE_UNAVAILABLE;
    return language_follow(c, s, port, target, &view);
}
