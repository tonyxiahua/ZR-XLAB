/* Playback sharing controller. The caller owns the JPEG lease, transport,
   authenticated channel, native UI and serial event dispatch. Zero-init once. */
#ifndef ZR_XLAB_SHARE_H
#define ZR_XLAB_SHARE_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

enum zr_media { ZR_MEDIA_NONE = 0, ZR_JPEG, ZR_NEF_JPEG, ZR_RAW_ONLY, ZR_MOVIE };
struct zr_photo {
    enum zr_media kind;
    uint64_t volume_epoch, jpeg_handle, jpeg_bytes;
    uint8_t file_closed, jpeg_verified;
};
enum zr_share_phase {
    ZR_SHARE_IDLE = 0, ZR_SHARE_PICK, ZR_SHARE_CONFIRM, ZR_SHARE_SENDING, ZR_SHARE_CLOSING,
    ZR_SHARE_RELEASING /* checked path, requires a complete release observation */
};
enum zr_share_event_type {
    ZR_PEER_SELECTED = 1, ZR_USER_ACCEPTED, ZR_DELIVERED, ZR_USER_CANCELLED,
    ZR_TRANSPORT_ERROR, ZR_MEDIA_LOST, ZR_TIMER, ZR_RELEASED
};
enum zr_share_action {
    ZR_NO_CHANGE = 0, ZR_SELECT_RECEIVER, ZR_ASK_TO_SEND, ZR_SEND_JPEG,
    ZR_ABORT_AND_CLOSE, ZR_CLOSE, ZR_RETURN_TO_PLAYBACK, ZR_WRITE_AGAIN, ZR_WAIT_FOR_RECEIPT
};
enum zr_share_status {
    ZR_SHARE_PENDING = 0, ZR_SHARE_OK, ZR_SHARE_CANCELLED, ZR_SHARE_FAILED,
    ZR_SHARE_TIMED_OUT, ZR_SHARE_MEDIA_CHANGED, ZR_SHARE_UNTRUSTED, ZR_SHARE_INCOMPLETE,
    ZR_SHARE_CHECK_REQUIRED, ZR_SHARE_MISMATCH, ZR_SHARE_MATCHED
};
struct zr_share_event {
    enum zr_share_event_type type;
    uint64_t attempt, now_ms, volume_epoch;
    /* Opaque connection identity from an authenticated receiver. A device
       name, discovery result or UI confirmation alone is insufficient. */
    uint64_t peer_session;
    uint64_t received_bytes;
    uint8_t peer_verified;
};
struct zr_share {
    enum zr_share_phase phase;
    enum zr_share_status status;
    uint64_t attempt, deadline_ms, last_ms;
    uint64_t volume_epoch, jpeg_handle, jpeg_bytes, peer_session;
    uint64_t submitted;
};
/* Use only an immutable verified JPEG and an authenticated channel. Both
   callbacks are synchronous, bounded and non-reentrant. Recheck the lease
   and channel identities inside the callbacks before consuming any data.
   read_at returns 1..limit, or a negative result / early EOF on failure.
   write_at consumes 0..size, returns a negative result on failure and may
   not retain the pointer. A short write causes a new read at the next
   unsent offset. Use disjoint state, binding, io and disposable scratch.
   The opaque context and underlying storage must also stay separate. */
struct zr_share_binding {
    uint64_t attempt, now_ms, volume_epoch, jpeg_handle, peer_session;
    uint8_t peer_verified;
};
struct zr_share_io {
    void *context;
    int32_t (*read_at)(void *ctx, const struct zr_share_binding *binding,
                       uint64_t offset, uint8_t *scratch, uint32_t limit);
    int32_t (*write_at)(void *ctx, const struct zr_share_binding *binding,
                        uint64_t offset, const uint8_t *data, uint32_t size);
};
/* A checked send requires an authenticated receiver that can report the
   stored JPEG digest after close. These local structs are NOT wire formats.
   Never deserialize an untrusted peer into them or rely on the peer to
   supply sender IDs, the local clock, verification flags or the source hash.
   The trusted adapter must match each receipt to this exact attempt on a
   fresh authenticated channel. Do not reuse connection IDs after reboot. */
struct zr_jpeg_digest {
    uint8_t sha256[32]; /* SHA-256 of the entire immutable JPEG, file order */
};
struct zr_share_receipt {
    struct zr_share_binding transfer;
    uint64_t received_bytes;
    struct zr_jpeg_digest stored;
    uint8_t file_closed;
};
struct zr_share_source {
    void *context;
    /* Synchronous and non-reentrant. Recheck this lease and channel, then
       copy the digest computed by a trusted library for this closed JPEG
       into out. Return exactly 1 on success. Never hash the scratch buffer
       again on a short write. All-zero is reserved for missing data. */
    int (*lease_digest)(void *ctx, const struct zr_share_binding *transfer,
                        uint64_t file_bytes, struct zr_jpeg_digest *out);
};
struct zr_share_release {
    uint64_t attempt, now_ms, volume_epoch, jpeg_handle, peer_session;
    /* One complete observation for this attempt. Confirm no ownership
       remains, including resources that were never acquired. Use the IDs
       being retired, with zero peer_session if no peer was selected. */
    uint8_t jpeg_free, channel_free, radio_free;
};
/* Returns NO_CHANGE on a busy or invalid request. The camera adapter must
   supply a unique nonzero attempt and a monotonic absolute deadline. */
enum zr_share_action zr_share_open(struct zr_share *state, const struct zr_photo *photo,
                                   uint64_t attempt, uint64_t now_ms, uint64_t deadline_ms);
/* ZR_SEND_JPEG is valid once for this attempt, peer and immutable JPEG.
   Legacy OK records a byte-count acknowledgement only. Both close actions
   on this legacy path require RELEASED for this attempt after the adapter has
   actually freed its session, radio and media leases. */
enum zr_share_action zr_share_step(struct zr_share *state, const struct zr_share_event *event);
/* After ZR_SEND_JPEG, pump on each writable notification. Never infer
   delivery from submitted bytes. ZR_WAIT_FOR_RECEIPT needs a peer receipt. */
enum zr_share_action zr_share_pump(struct zr_share *state, const struct zr_share_binding *binding,
                                  const struct zr_share_io *io, uint8_t *scratch, uint32_t capacity);

#ifdef __cplusplus
}
#endif
#endif
