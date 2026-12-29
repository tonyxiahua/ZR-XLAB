#include "zr_share.h"

namespace {
constexpr zr_share_action begin(zr_share &s, const zr_photo &photo, uint64_t id, uint64_t now, uint64_t deadline) {
    if (s.phase != ZR_SHARE_IDLE || id <= s.attempt || now < s.last_ms || now >= deadline ||
        (photo.kind != ZR_JPEG && photo.kind != ZR_NEF_JPEG) || !photo.volume_epoch ||
        photo.file_closed != 1 || photo.jpeg_verified != 1 || !photo.jpeg_handle || !photo.jpeg_bytes)
        return ZR_NO_CHANGE;
    s.phase = ZR_SHARE_PICK;
    s.status = ZR_SHARE_PENDING;
    s.attempt = id;
    s.last_ms = now;
    s.deadline_ms = deadline;
    s.volume_epoch = photo.volume_epoch;
    s.jpeg_handle = photo.jpeg_handle;
    s.jpeg_bytes = photo.jpeg_bytes;
    s.peer_session = 0;
    s.submitted = 0;
    return ZR_SELECT_RECEIVER;
}

constexpr zr_share_action close(zr_share &s, zr_share_status status) {
    s.status = status;
    s.phase = ZR_SHARE_CLOSING;
    return status == ZR_SHARE_OK ? ZR_CLOSE : ZR_ABORT_AND_CLOSE;
}

constexpr zr_share_action step(zr_share &s, const zr_share_event &e) {
    if (s.phase == ZR_SHARE_IDLE || e.attempt != s.attempt || e.now_ms < s.last_ms)
        return ZR_NO_CHANGE;
    s.last_ms = e.now_ms;
    if (s.phase == ZR_SHARE_CLOSING) {
        if (e.type != ZR_RELEASED)
            return ZR_NO_CHANGE;
        s.phase = ZR_SHARE_IDLE;
        s.volume_epoch = s.jpeg_handle = s.jpeg_bytes = s.peer_session = s.deadline_ms = s.submitted = 0;
        return ZR_RETURN_TO_PLAYBACK;
    }
    if (e.type == ZR_MEDIA_LOST) return close(s, ZR_SHARE_MEDIA_CHANGED);
    if (e.type == ZR_USER_CANCELLED) return close(s, ZR_SHARE_CANCELLED);
    if (e.type == ZR_TRANSPORT_ERROR) return close(s, ZR_SHARE_FAILED);
    if (e.now_ms >= s.deadline_ms) return close(s, ZR_SHARE_TIMED_OUT);
    if ((e.type != ZR_PEER_SELECTED || s.phase != ZR_SHARE_PICK) &&
        (e.type != ZR_USER_ACCEPTED || s.phase != ZR_SHARE_CONFIRM) &&
        (e.type != ZR_DELIVERED || s.phase != ZR_SHARE_SENDING))
        return ZR_NO_CHANGE;
    if (e.volume_epoch != s.volume_epoch) return close(s, ZR_SHARE_MEDIA_CHANGED);
    if (!e.peer_session || e.peer_verified != 1 || (s.peer_session && e.peer_session != s.peer_session))
        return close(s, ZR_SHARE_UNTRUSTED);
    if (e.type == ZR_PEER_SELECTED) {
        s.peer_session = e.peer_session;
        s.phase = ZR_SHARE_CONFIRM;
        return ZR_ASK_TO_SEND;
    }
    if (e.type == ZR_USER_ACCEPTED) {
        s.phase = ZR_SHARE_SENDING;
        return ZR_SEND_JPEG;
    }
    const bool delivered = e.received_bytes == s.jpeg_bytes && s.submitted == s.jpeg_bytes;
    return close(s, delivered ? ZR_SHARE_OK : ZR_SHARE_INCOMPLETE);
}

constexpr zr_share_action authorize(zr_share &s, const zr_share_binding &b) {
    if (s.phase != ZR_SHARE_SENDING || b.attempt != s.attempt || b.now_ms < s.last_ms)
        return ZR_NO_CHANGE;
    s.last_ms = b.now_ms;
    if (b.now_ms >= s.deadline_ms) return close(s, ZR_SHARE_TIMED_OUT);
    if (b.volume_epoch != s.volume_epoch || b.jpeg_handle != s.jpeg_handle)
        return close(s, ZR_SHARE_MEDIA_CHANGED);
    if (b.peer_verified != 1 || !b.peer_session || b.peer_session != s.peer_session)
        return close(s, ZR_SHARE_UNTRUSTED);
    if (s.submitted > s.jpeg_bytes) return close(s, ZR_SHARE_FAILED);
    return s.submitted == s.jpeg_bytes ? ZR_WAIT_FOR_RECEIPT : ZR_WRITE_AGAIN;
}
struct byte_window {
    uint64_t remaining;
    uint32_t capacity;
};
constexpr uint32_t limit(byte_window window_size) {
    const auto remaining = window_size.remaining;
    const auto capacity = window_size.capacity;
    const uint32_t window = capacity < 65536U ? capacity : 65536U;
    return remaining < window ? static_cast<uint32_t>(remaining) : window;
}
constexpr zr_share_action account(zr_share &s, uint32_t offered, int32_t consumed) {
    if (!offered || consumed < 0 || static_cast<uint32_t>(consumed) > offered ||
        s.submitted > s.jpeg_bytes || offered > s.jpeg_bytes - s.submitted)
        return close(s, ZR_SHARE_FAILED);
    s.submitted += static_cast<uint32_t>(consumed);
    return s.submitted == s.jpeg_bytes ? ZR_WAIT_FOR_RECEIPT : ZR_WRITE_AGAIN;
}
void erase(volatile uint8_t *data, uint32_t n) {
    for (uint32_t i = 0; i < n; ++i) data[i] = 0;
}

constexpr zr_photo jpeg{ZR_NEF_JPEG, 3, 10, 12345, 1, 1};
constexpr zr_share_event evt(zr_share_event_type type, uint64_t id, uint64_t t) {
    return {type, id, t, 3, 91, jpeg.jpeg_bytes, 1};
}
constexpr bool sequential() {
    zr_share s{};
    for (uint64_t i = 1; i <= 4; ++i) {
        const auto t = i * 100;
        if (begin(s, jpeg, i, t, t + 30) != ZR_SELECT_RECEIVER ||
            step(s, evt(ZR_DELIVERED, i - 1, t + 25)) != ZR_NO_CHANGE ||
            step(s, evt(ZR_USER_ACCEPTED, i, t + 1)) != ZR_NO_CHANGE ||
            step(s, evt(ZR_PEER_SELECTED, i, t + 2)) != ZR_ASK_TO_SEND ||
            step(s, evt(ZR_USER_ACCEPTED, i, t + 3)) != ZR_SEND_JPEG ||
            step(s, evt(ZR_USER_ACCEPTED, i, t + 4)) != ZR_NO_CHANGE ||
            account(s, 4096, 0) != ZR_WRITE_AGAIN || account(s, 4096, 2500) != ZR_WRITE_AGAIN ||
            s.submitted != 2500 || account(s, 9845, 9845) != ZR_WAIT_FOR_RECEIPT ||
            step(s, evt(ZR_DELIVERED, i, t + 5)) != ZR_CLOSE ||
            begin(s, jpeg, i + 1, t + 6, t + 59) != ZR_NO_CHANGE ||
            step(s, evt(ZR_RELEASED, i, t + 7)) != ZR_RETURN_TO_PLAYBACK ||
            s.status != ZR_SHARE_OK || s.jpeg_handle || s.peer_session ||
            begin(s, jpeg, i, t + 8, t + 15) != ZR_NO_CHANGE)
            return false;
    }
    return true;
}
constexpr bool blocked(zr_share_event_type reason, zr_share_status expected) {
    zr_share s{};
    if (begin(s, jpeg, 5, 1, 100) != ZR_SELECT_RECEIVER) return false;
    if (step(s, evt(reason, 5, reason == ZR_TIMER ? 100 : 10)) != ZR_ABORT_AND_CLOSE ||
        s.status != expected || step(s, evt(ZR_RELEASED, 4, 101)) != ZR_NO_CHANGE ||
        step(s, evt(ZR_RELEASED, 5, 102)) != ZR_RETURN_TO_PLAYBACK)
        return false;
    return begin(s, jpeg, 6, 110, 200) == ZR_SELECT_RECEIVER;
}
constexpr bool reject_inputs() {
    zr_share s{};
    zr_photo f = jpeg;
    f.kind = ZR_MOVIE;
    if (begin(s, f, 1, 1, 4) != ZR_NO_CHANGE) return false;
    f.kind = ZR_RAW_ONLY;
    if (begin(s, f, 1, 1, 4) != ZR_NO_CHANGE) return false;
    f.kind = ZR_JPEG;
    f.file_closed = 0;
    if (begin(s, f, 1, 1, 4) != ZR_NO_CHANGE) return false;
    f.file_closed = 1;
    f.jpeg_verified = 0;
    if (begin(s, f, 1, 1, 4) != ZR_NO_CHANGE) return false;
    f.jpeg_verified = 1;
    return begin(s, f, 1, 1, 4) == ZR_SELECT_RECEIVER;
}
constexpr bool binding_cases() {
    zr_share s{};
    if (begin(s, jpeg, 1, 0, 10) != ZR_SELECT_RECEIVER) return false;
    auto peer = evt(ZR_PEER_SELECTED, 1, 1);
    peer.peer_verified = 0;
    zr_share copy = s;
    if (step(copy, peer) != ZR_ABORT_AND_CLOSE || copy.status != ZR_SHARE_UNTRUSTED)
        return false;
    peer.peer_verified = 1;
    if (step(s, peer) != ZR_ASK_TO_SEND) return false;
    auto accept = evt(ZR_USER_ACCEPTED, 1, 2);
    copy = s;
    ++accept.volume_epoch;
    if (step(copy, accept) != ZR_ABORT_AND_CLOSE || copy.status != ZR_SHARE_MEDIA_CHANGED)
        return false;
    --accept.volume_epoch;
    copy = s;
    ++accept.peer_session;
    if (step(copy, accept) != ZR_ABORT_AND_CLOSE || copy.status != ZR_SHARE_UNTRUSTED)
        return false;
    --accept.peer_session;
    if (step(s, accept) != ZR_SEND_JPEG) return false;
    auto ack = evt(ZR_DELIVERED, 1, 3);
    copy = s;
    if (step(copy, ack) != ZR_ABORT_AND_CLOSE || copy.status != ZR_SHARE_INCOMPLETE)
        return false;
    zr_share_binding b{1, 2, jpeg.volume_epoch, jpeg.jpeg_handle, 91, 1};
    if (authorize(s, b) != ZR_WRITE_AGAIN) return false;
    copy = s;
    b.peer_verified = 0;
    if (authorize(copy, b) != ZR_ABORT_AND_CLOSE || copy.status != ZR_SHARE_UNTRUSTED) return false;
    copy = s;
    b.peer_verified = 1;
    ++b.jpeg_handle;
    if (authorize(copy, b) != ZR_ABORT_AND_CLOSE || copy.status != ZR_SHARE_MEDIA_CHANGED)
        return false;
    --b.jpeg_handle;
    copy = s;
    if (account(copy, 100, 101) != ZR_ABORT_AND_CLOSE || copy.submitted) return false;
    copy = s;
    if (account(copy, 100, -1) != ZR_ABORT_AND_CLOSE || copy.submitted) return false;
    if (account(s, 12345, 12345) != ZR_WAIT_FOR_RECEIPT ||
        authorize(s, b) != ZR_WAIT_FOR_RECEIPT) return false;
    --ack.received_bytes;
    return step(s, ack) == ZR_ABORT_AND_CLOSE && s.status == ZR_SHARE_INCOMPLETE;
}
static_assert(limit({UINT64_MAX, UINT32_MAX}) == 65536);
static_assert(limit({17, 1000}) == 17 && limit({20000, 512}) == 512);
static_assert(sequential());
static_assert(reject_inputs());
static_assert(binding_cases());
static_assert(blocked(ZR_TIMER, ZR_SHARE_TIMED_OUT));
static_assert(blocked(ZR_MEDIA_LOST, ZR_SHARE_MEDIA_CHANGED));
static_assert(blocked(ZR_USER_CANCELLED, ZR_SHARE_CANCELLED));
static_assert(blocked(ZR_TRANSPORT_ERROR, ZR_SHARE_FAILED));
} // namespace

extern "C" zr_share_action zr_share_open(zr_share *s, const zr_photo *p, uint64_t id,
                                         uint64_t now, uint64_t deadline) {
    return s && p ? begin(*s, *p, id, now, deadline) : ZR_NO_CHANGE;
}
extern "C" zr_share_action zr_share_step(zr_share *s, const zr_share_event *e) {
    return s && e ? step(*s, *e) : ZR_NO_CHANGE;
}
extern "C" zr_share_action zr_share_pump(zr_share *s, const zr_share_binding *binding,
                                         const zr_share_io *io, uint8_t *scratch, uint32_t capacity) {
    if (!s || !binding) return ZR_NO_CHANGE;
    const auto b = *binding;
    const auto permission = authorize(*s, b);
    if (permission != ZR_WRITE_AGAIN) return permission;
    if (!io || !io->read_at || !io->write_at || !scratch || !capacity)
        return close(*s, ZR_SHARE_FAILED);
    const auto n = limit({s->jpeg_bytes - s->submitted, capacity});
    const auto got = io->read_at(io->context, &b, s->submitted, scratch, n);
    if (got <= 0 || static_cast<uint32_t>(got) > n) {
        erase(scratch, n);
        return close(*s, ZR_SHARE_INCOMPLETE);
    }
    const auto bytes = static_cast<uint32_t>(got);
    const auto consumed = io->write_at(io->context, &b, s->submitted, scratch, bytes);
    erase(scratch, n);
    return account(*s, bytes, consumed);
}
