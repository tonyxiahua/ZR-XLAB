/* Capture-side lease and file accounting. No capture driver or storage I/O.
   Serialize all calls on the same owner as the movie and playback interfaces. */
#ifndef ZR_XLAB_BURST_H
#define ZR_XLAB_BURST_H
#include "zr_control.h"
#ifdef __cplusplus
extern "C" {
#endif

enum zr_burst_area { ZR_BURST_NO_AREA, ZR_BURST_FX, ZR_BURST_DX };
enum zr_burst_nef { ZR_NEF_NONE, ZR_NEF_HE, ZR_NEF_HE_STAR };
enum zr_burst_slot { ZR_CF_XQD, ZR_MICRO_SD };
enum zr_burst_route { ZR_NO_CARD, ZR_ONE_CARD, ZR_TWO_COPIES, ZR_RAW_PRIMARY };
enum zr_burst_file { ZR_FILE_NEF = 1, ZR_FILE_JPEG = 2 };
enum zr_burst_input { ZR_TICK = 1, ZR_FULL_PRESS, ZR_LIFT, ZR_CANCEL };
enum zr_burst_phase {
    ZR_NOT_PRESSED, ZR_HALF_PRESS, ZR_HALF_WARNING, ZR_HALF_EXPIRED, ZR_PRESSED,
    ZR_DRAINING, ZR_ABORTING, ZR_FINISHED
};
enum zr_burst_end {
    ZR_RUNNING, ZR_LIFTED, ZR_POST_LIMIT, ZR_BUFFER_LIMIT, ZR_CANCELLED,
    ZR_MEDIA_LIMIT, ZR_WRITE_FAILED, ZR_MODE_CHANGED
};

struct zr_burst_request {
    enum zr_burst_area area;
    enum zr_burst_nef nef;
    enum zr_burst_slot primary;
    enum zr_burst_route route;
    uint16_t fps, pre_ms;
    uint8_t post_seconds; /* 1, 2, 3 or 0 for Max. */
    uint8_t jpeg;         /* 1 = normal, large, SDR. No HEIF or resize. */
};
/* All pairs below use physical slot order [CFexpress or XQD, microSD].
   One card means the effective destination has already been selected.
   Fail closed on changes. Never infer or perform automatic card rollover. */
struct zr_burst_limits {
    uint64_t pool_bytes, free_bytes[2]; /* Exclusive budgets. Exclude writer scratch. */
    uint32_t lease_bytes, nef_bytes, jpeg_bytes; /* Positive maxima for enabled outputs. */
    uint16_t slots; /* Retained leases, including any writer, excluding incoming. */
};
struct zr_burst_plan {
    struct zr_size large;
    uint16_t history;
    uint8_t files[2]; /* OR of zr_burst_file, zero for an unused destination. */
    uint64_t needed_pool, per_frame[2];
};
/* Supply fresh adapter observations at start, on every frame and before dispatch. Mode epoch
   covers the sensor, format and routing configuration. Media tokens change
   on reinsertion, even for the same card. Use zero only for absent media. */
struct zr_burst_seen {
    uint64_t epoch, media[2];
    struct zr_size active;
    enum zr_burst_nef nef;
    uint16_t fps;
    uint8_t jpeg, sdr;
};
struct zr_burst_job {
    struct zr_lease frame;
    uint64_t media[2];
    uint8_t files[2]; /* Zero for a release without a write. */
    uint8_t before;
};
/* Bounded view of the header read back from an independently closed file.
   Supply a contiguous prefix through the requested metadata (not image data).
   Its address must remain valid during the call. */
struct zr_burst_header {
    const uint8_t *data;
    uint32_t size;
};
struct zr_burst_raw_info {
    struct zr_size stored;
    uint32_t strip_offset, strip_bytes;
    uint16_t software, colour_space, compression; /* Ver.02.00 -> 200 */
};
struct zr_burst_jpeg {
    struct zr_burst_header prefix; /* Include all segments through the SOS header. */
    uint64_t handle; /* Immutable file ID in this insertion of this card. */
    uint8_t standalone, decoded; /* Independent registration and full decode. */
};
/* One completion per job, after the encoder and both destinations have
   stopped accessing the lease. Include independent file readback lengths.
   A length check alone cannot authenticate content or prove durable storage. */
struct zr_burst_copy {
    uint64_t media;
    uint32_t nef_written, nef_read, jpeg_written, jpeg_read;
    struct zr_burst_header raw; /* Required for each NEF, zero otherwise. */
    struct zr_burst_jpeg jpeg; /* Required for each separate JPEG, zero otherwise. */
};
struct zr_burst_written {
    uint64_t epoch, session, captured_us;
    uint32_t frame;
    struct zr_size active;
    enum zr_burst_nef nef;
    uint8_t jpeg, committed; /* All requested files closed and registered. */
    struct zr_burst_copy copy[2];
};
enum { ZR_BURST_POST_SLOTS = 360 }; /* Up to three seconds at nominal C120. */
struct zr_burst {
    /* Zero-initialize once. Keep at a stable address. Read-only to the caller.
       Use separate storage for this context, the controller and all I/O. */
    struct zr_control *owner;
    const struct zr_burst *self;
    uint64_t generation, half_us, trigger_us, clock_us, last_frame_us;
    struct zr_burst_request request;
    struct zr_burst_limits limits;
    struct zr_burst_plan plan;
    struct zr_burst_seen initial;
    struct zr_lease post[ZR_BURST_POST_SLOTS], evicted, current;
    uint16_t first, count;
    enum zr_take_status action;
    enum zr_burst_phase phase;
    enum zr_burst_end end;
    uint8_t before;
    uint32_t accepted, saved_pre, saved_post, discarded, failed, last_saved;
    uint64_t jpeg_handle[2];
    uint32_t jpeg_bytes[2];
};

/* Narrow reader for the little-endian single-strip 14-bit ZR layout.
   A structural match alone does not prove a pre-release capture. */
int zr_burst_inspect(struct zr_burst_header prefix, uint32_t file_bytes,
                     struct zr_burst_raw_info *out);
/* Returns 1 only for a supported plan with enough space for one complete
   frame and enough memory for the selected pre-window and one post lease. */
int zr_burst_estimate(const struct zr_burst_request *request, const struct zr_burst_limits *limits,
                      struct zr_burst_plan *plan);
uint64_t zr_burst_begin(struct zr_control *owner, struct zr_burst *burst,
                        const struct zr_burst_request *request, const struct zr_burst_limits *limits,
                        const struct zr_burst_seen *observed, uint64_t half_us);
/* Use one monotonic microsecond clock. Tick even without incoming frames.
   Send LIFT before rearming after expiry. CANCEL also stops a drain. */
int zr_burst_event(struct zr_burst *burst, uint64_t session, enum zr_burst_input event,
                   uint64_t time_us);
/* 1 transfers ownership. 0 always leaves the incoming lease with the caller.
   Use increasing nonzero lease IDs and increasing timestamps. Service next
   after every offer, including a rejected offer, and after every event. */
int zr_burst_offer(struct zr_burst *burst, uint64_t session, struct zr_lease frame,
                   uint32_t occupied_bytes, const struct zr_burst_seen *observed);
/* Recheck immediately before dispatch. A changed or absent observation
   turns queued saves into releases. Pass NULL only to abandon writing. */
enum zr_take_status zr_burst_next(struct zr_burst *burst, uint64_t session,
                                  const struct zr_burst_seen *fresh, struct zr_burst_job *out);
/* Return 1 for an accepted release, even when the write failed. For a
   RELEASE pass NULL. For a SAVE, NULL means writer failure. Check end and
   failed, then continue draining. Never acknowledge an active DMA buffer. */
int zr_burst_finish(struct zr_burst *burst, uint64_t session, uint32_t lease,
                    const struct zr_burst_written *written);

/* Optional handoff on the first transition into playback after a successful
   burst. Require a new, independently selected file lease for the last saved
   photograph. Opens the receiver picker, never sends or chooses a peer. */
uint64_t zr_burst_send_open_checked(const struct zr_burst *burst, uint64_t session, uint32_t frame,
                                    const struct zr_photo *selected, uint64_t now_ms,
                                    uint64_t deadline_ms);

#ifdef __cplusplus
}
#endif
#endif
