// The authenticated channel, file lease and both SHA-256 computations
// belong to the adapter. Do not accept the sender digest from the receiver.
struct lease_source {
    const zr_share_source *source;
    bool digest(const zr_share_binding &b, uint64_t n, zr_jpeg_digest &out) const {
        return source && source->lease_digest &&
               source->lease_digest(source->context, &b, n, &out) == 1;
    }
};
constexpr bool same_content(const zr_jpeg_digest &a, const zr_jpeg_digest &b) {
    unsigned present = 0, different = 0;
    for (unsigned i = 0; i < sizeof(a.sha256); ++i) {
        present |= a.sha256[i];
        different |= static_cast<unsigned>(a.sha256[i] ^ b.sha256[i]);
    }
    return present && !different;
}
template<class Source>
constexpr zr_share_action receipt(zr_share &s, const zr_share_receipt &r, Source &source) {
    if (s.status != ZR_SHARE_CHECK_REQUIRED) return ZR_NO_CHANGE;
    const auto permission = authorize(s, r.transfer);
    if (permission == ZR_WRITE_AGAIN) return close(s, ZR_SHARE_INCOMPLETE);
    if (permission != ZR_WAIT_FOR_RECEIPT) return permission;
    if (r.file_closed != 1 || r.received_bytes != s.jpeg_bytes)
        return close(s, ZR_SHARE_INCOMPLETE);
    zr_jpeg_digest original{};
    if (!source.digest(r.transfer, s.jpeg_bytes, original)) return close(s, ZR_SHARE_FAILED);
    if (!same_content(original, r.stored)) return close(s, ZR_SHARE_MISMATCH);
    return close(s, ZR_SHARE_MATCHED);
}
constexpr zr_share_action released(zr_control &c, const zr_share_release &r) {
    auto &s = c.share;
    if (!owns(&c, ZR_SHARING, r.attempt) || s.phase != ZR_SHARE_RELEASING ||
        s.attempt != r.attempt || r.now_ms < s.last_ms || r.volume_epoch != s.volume_epoch ||
        r.jpeg_handle != s.jpeg_handle || r.peer_session != s.peer_session)
        return ZR_NO_CHANGE;
    // A partial observation is still newer than a queued completion.
    s.last_ms = r.now_ms;
    if (r.jpeg_free != 1 || r.channel_free != 1 || r.radio_free != 1) return ZR_NO_CHANGE;
    c.activity = ZR_PLAYBACK;
    return retire(s);
}
constexpr uint64_t open_send(zr_control &c, const zr_photo &p, uint64_t now, uint64_t deadline,
                             bool checked) {
    if (!available(&c, ZR_PLAYBACK) || !c.words ||
        begin(c.share, p, c.generation + 1, now, deadline) != ZR_SELECT_RECEIVER)
        return 0;
    if (checked) c.share.status = ZR_SHARE_CHECK_REQUIRED;
    c.activity = ZR_SHARING;
    return ++c.generation;
}
constexpr zr_share_action event(zr_control &c, const zr_share_event &e) {
    if (!owns(&c, ZR_SHARING, e.attempt)) return ZR_NO_CHANGE;
    const auto result = step(c.share, e);
    if (result == ZR_RETURN_TO_PLAYBACK) c.activity = ZR_PLAYBACK;
    return result;
}
