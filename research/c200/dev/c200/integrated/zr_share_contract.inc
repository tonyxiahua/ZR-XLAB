// Compile-only event and I/O invariants. No network, file, cryptography
// or camera behavior is exercised by these artificial inputs.
namespace share_check {
constexpr zr_words labels{};
constexpr zr_photo selected{ZR_NEF_JPEG, 3, 10, 11, 1, 1};
constexpr zr_share_binding link(uint64_t id, uint64_t t) {
    return {id, t, 3, 10, 90 + id, 1};
}
constexpr zr_share_event signal(zr_share_event_type type, uint64_t id, uint64_t t) {
    return {type, id, t, 3, 90 + id, selected.jpeg_bytes, 1};
}
constexpr zr_share_release idle(uint64_t id, uint64_t t) {
    return {id, t, 3, 10, 90 + id, 1, 1, 1};
}
constexpr zr_jpeg_digest marker() {
    zr_jpeg_digest d{};
    d.sha256[31] = 54;
    return d;
}
struct source {
    bool success = true;
    unsigned calls = 0;
    constexpr bool digest(const zr_share_binding &b, uint64_t n, zr_jpeg_digest &d) {
        ++calls;
        d = marker();
        return success && b.jpeg_handle == selected.jpeg_handle && n == selected.jpeg_bytes;
    }
};
struct chunk {
    uint64_t expected;
    uint32_t limit_bytes;
    int32_t got, written;
    unsigned reads = 0, writes = 0;
    uint32_t cleared = 0;
    bool clean = true;
    constexpr bool safe(uint32_t capacity) const { return clean && capacity == 8; }
    constexpr int32_t read(const zr_share_binding &b, uint64_t offset, uint32_t n) {
        ++reads;
        return !cleared && offset == expected && n == limit_bytes &&
               b.jpeg_handle == selected.jpeg_handle ? got : -1;
    }
    constexpr int32_t write(const zr_share_binding &b, uint64_t offset, uint32_t n) {
        ++writes;
        return !cleared && offset == expected && n == static_cast<uint32_t>(got) &&
               b.peer_session == b.attempt + 90 ? written : -1;
    }
    constexpr void clear(uint32_t n) { cleared += n; }
};
constexpr bool start(zr_control &c, uint64_t id, uint64_t t) {
    c.words = &labels;
    return open_send(c, selected, t, t + 40, true) == id &&
           event(c, signal(ZR_PEER_SELECTED, id, t + 1)) == ZR_ASK_TO_SEND &&
           event(c, signal(ZR_USER_ACCEPTED, id, t + 2)) == ZR_SEND_JPEG;
}
constexpr bool send(zr_control &c, uint64_t id, uint64_t t) {
    auto &s = c.share;
    chunk backpressure{0, 8, 7, 0}, partial{0, 8, 5, 3}, tail{3, 8, 8, 6}, last{9, 2, 2, 2};
    return pump(s, link(id, t + 3), backpressure, 8) == ZR_WRITE_AGAIN &&
           !s.submitted && backpressure.cleared == 8 &&
           pump(s, link(id, t + 4), partial, 8) == ZR_WRITE_AGAIN &&
           s.submitted == 3 && partial.cleared == 8 &&
           pump(s, link(id, t + 5), tail, 8) == ZR_WRITE_AGAIN &&
           s.submitted == 9 && tail.cleared == 8 &&
           pump(s, link(id, t + 6), last, 8) == ZR_WAIT_FOR_RECEIPT &&
           s.submitted == 11 && last.cleared == 2 &&
           pump(s, link(id, t + 7), last, 8) == ZR_WAIT_FOR_RECEIPT &&
           last.reads == 1 && last.writes == 1 && last.cleared == 2 &&
           event(c, signal(ZR_DELIVERED, id, t + 8)) == ZR_WAIT_FOR_RECEIPT;
}
constexpr bool repeat() {
    zr_control c{};
    c.activity = ZR_PLAYBACK;
    for (uint64_t id = 1; id <= 4; ++id) {
        const auto t = 50 * id;
        source lease{};
        if (!start(c, id, t) || !send(c, id, t) ||
            receipt(c.share, {link(id - 1, t + 9), 11, marker(), 1}, lease) != ZR_NO_CHANGE ||
            lease.calls || c.share.last_ms != t + 8 ||
            receipt(c.share, {link(id, t + 9), 11, marker(), 1}, lease) != ZR_CLOSE ||
            c.share.status != ZR_SHARE_MATCHED || c.share.phase != ZR_SHARE_RELEASING ||
            event(c, signal(ZR_RELEASED, id, t + 10)) != ZR_NO_CHANGE ||
            event(c, signal(ZR_USER_CANCELLED, id, t + 10)) != ZR_NO_CHANGE ||
            event(c, signal(ZR_TIMER, id, t + 40)) != ZR_NO_CHANGE ||
            c.share.last_ms != t + 9 || c.share.status != ZR_SHARE_MATCHED ||
            released(c, idle(id - 1, t + 10)) != ZR_NO_CHANGE ||
            receipt(c.share, {link(id, t + 10), 11, marker(), 1}, lease) != ZR_NO_CHANGE ||
            lease.calls != 1 || open_send(c, selected, t + 11, t + 39, false) ||
            released(c, idle(id, t + 12)) != ZR_RETURN_TO_PLAYBACK ||
            c.share.phase != ZR_SHARE_IDLE || c.activity != ZR_PLAYBACK ||
            c.share.jpeg_handle || c.share.submitted || c.share.deadline_ms ||
            c.share.volume_epoch || c.share.peer_session || c.share.jpeg_bytes ||
            released(c, idle(id, t + 13)) != ZR_NO_CHANGE)
            return false;
    }
    return true;
}
constexpr bool reject_receipts() {
    zr_control c{};
    c.activity = ZR_PLAYBACK;
    if (!start(c, 1, 0)) return false;
    auto s = c.share;
    source lease{};
    const zr_share_receipt ok{link(1, 9), 11, marker(), 1};
    if (receipt(s, ok, lease) != ZR_ABORT_AND_CLOSE || s.status != ZR_SHARE_INCOMPLETE ||
        lease.calls || !send(c, 1, 0)) return false;
    for (unsigned i = 0; i < 32; ++i) {
        s = c.share;
        auto r = ok;
        r.stored.sha256[i] ^= 1U;
        if (receipt(s, r, lease) != ZR_ABORT_AND_CLOSE || s.status != ZR_SHARE_MISMATCH)
            return false;
    }
    if (lease.calls != 32 || same_content({}, {})) return false;
    for (unsigned i = 0; i < 8; ++i) {
        s = c.share;
        auto r = ok;
        if (i == 0) r.file_closed = 0;
        if (i == 1) --r.received_bytes;
        if (i == 2) ++r.transfer.volume_epoch;
        if (i == 3) ++r.transfer.jpeg_handle;
        if (i == 4) ++r.transfer.peer_session;
        if (i == 5) r.transfer.peer_verified = 0;
        if (i == 6) r.transfer.now_ms = 40;
        if (i == 7) lease.success = false;
        const auto want = i < 2 ? ZR_SHARE_INCOMPLETE : i < 4 ? ZR_SHARE_MEDIA_CHANGED :
                          i < 6 ? ZR_SHARE_UNTRUSTED : i == 6 ? ZR_SHARE_TIMED_OUT : ZR_SHARE_FAILED;
        if (receipt(s, r, lease) != ZR_ABORT_AND_CLOSE || s.status != want ||
            s.phase != ZR_SHARE_RELEASING || lease.calls != (i == 7 ? 33U : 32U))
            return false;
    }
    s = c.share;
    s.status = ZR_SHARE_PENDING; // A legacy attempt must stay legacy.
    return receipt(s, ok, lease) == ZR_NO_CHANGE && lease.calls == 33;
}
constexpr bool reject_io() {
    zr_control c{};
    c.activity = ZR_PLAYBACK;
    if (!start(c, 1, 0)) return false;
    for (unsigned i = 0; i < 7; ++i) {
        auto s = c.share;
        chunk part{0, 8, 5, 5};
        if (i == 0) part.got = 0;
        if (i == 1) part.got = -1;
        if (i == 2) part.got = 9;
        if (i == 3) part.written = -1;
        if (i == 4) part.written = 6;
        if (i == 5) part.clean = false;
        if (pump(s, link(1, 3), part, i == 6 ? 0U : 8U) != ZR_ABORT_AND_CLOSE ||
            s.phase != ZR_SHARE_RELEASING || s.submitted ||
            s.status != (i < 3 ? ZR_SHARE_INCOMPLETE : ZR_SHARE_FAILED) ||
            part.reads != (i < 5 ? 1U : 0U) || part.cleared != (i < 5 ? 8U : 0U) ||
            part.writes != (i == 3 || i == 4 ? 1U : 0U))
            return false;
    }
    return true;
}
constexpr bool cleanup() {
    zr_control c{};
    c.activity = ZR_PLAYBACK;
    if (!start(c, 1, 0) || event(c, signal(ZR_TIMER, 1, 40)) != ZR_ABORT_AND_CLOSE ||
        c.share.status != ZR_SHARE_TIMED_OUT) return false;
    for (unsigned i = 0; i < 6; ++i) {
        auto x = c;
        auto r = idle(1, 42);
        if (i == 0) ++r.volume_epoch;
        if (i == 1) ++r.jpeg_handle;
        if (i == 2) ++r.peer_session;
        if (i == 3) r.jpeg_free = 0;
        if (i == 4) r.channel_free = 0;
        if (i == 5) r.radio_free = 0;
        if (released(x, r) != ZR_NO_CHANGE || x.activity != ZR_SHARING ||
            (i >= 3 && released(x, idle(1, 41)) != ZR_NO_CHANGE) ||
            released(x, idle(1, 43)) != ZR_RETURN_TO_PLAYBACK) return false;
    }
    auto early = idle(2, 47);
    early.peer_session = 0;
    return released(c, idle(1, 44)) == ZR_RETURN_TO_PLAYBACK &&
           open_send(c, selected, 45, 80, true) == 2 &&
           event(c, signal(ZR_USER_CANCELLED, 2, 46)) == ZR_ABORT_AND_CLOSE &&
           released(c, early) == ZR_RETURN_TO_PLAYBACK && start(c, 3, 48);
}
static_assert(repeat());
static_assert(reject_receipts());
static_assert(reject_io());
static_assert(cleanup());
static_assert(disjoint<4>({{8, 72, 8}, {80, 48, 8}, {128, 24, 8}, {152, 8, 1}}));
static_assert(!disjoint<4>({{8, 72, 8}, {80, 48, 8}, {128, 24, 8}, {151, 8, 1}}));
static_assert(!disjoint<2>({{8, 2232, 8}, {2239, 8, 1}}));
static_assert(!disjoint<2>({{2239, 8, 1}, {8, 2232, 8}}));
static_assert(!disjoint<2>({{8, 2232, 8}, {UINTPTR_MAX - 7, 8, 1}}));
} // namespace share_check
