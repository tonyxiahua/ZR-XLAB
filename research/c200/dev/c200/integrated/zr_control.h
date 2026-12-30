/* Consolidated single-owner C API for a future camera adapter.
   Initialize one zr_control to zero per camera, serialize calls and preserve
   its counter across mode changes. Fields are diagnostic, not write controls. */
#ifndef ZR_XLAB_CONTROL_H
#define ZR_XLAB_CONTROL_H
#include "zr_control_abi.h" /* Rebuild all callers when the layout changes. */
#include "../capture/zr_frame.h"
#include "../capture/zr_preroll.h"
#include "../color/zr_log.h"
#include "zr_iso.h"
#include "zr_text.h"
#include "zr_language.h"

#ifdef __cplusplus
extern "C" {
#endif

enum zr_activity {
    ZR_READY = 0, ZR_RECORDING, ZR_FLUSHING, ZR_PREROLL, ZR_PLAYBACK, ZR_SHARING,
    ZR_ADJUSTING_BASE, ZR_CHANGING_LANGUAGE, ZR_FAST_STILLS, ZR_RECORDING_D65
};
struct zr_video_request {
    enum zr_log_choice colour;
    enum zr_base base;
    uint8_t full_height, dual_readout;
    uint32_t format_id;
    uint64_t iso_epoch; /* For a locked base, use the active mode epoch. */
    /* Select once per recording. Q16 requires simultaneous dual readout. */
    uint8_t gain_output; /* enum zr_gain_output, defaults to ZR_GAIN_CODES */
};
struct zr_observed {
    /* Physical camera adapter observations, never derived from menu intent. */
    uint32_t format_id;
    enum zr_log_path path;
    enum zr_log_signal source, sink;
    struct zr_size full_active, sampled, master;
    struct zr_iso_reading iso;
    uint8_t simultaneous_taps;
    /* Direct confirmation for this mode's demosaic / input interface.
       Set to 1 only for a consumer that accepts unsigned Q16 in 32-bit words. */
    uint8_t isp_accepts_gain_q16;
};
/* An ordered pair of contiguous linear input rows with separate Y, Cb, Cr
   outputs. Capacities are element counts. The two Y rows are contiguous,
   chroma is planar and each word holds one low-aligned 10-bit sample. */
struct zr_rows {
    const struct zr_linear_rgb *input;
    uint16_t *y, *cb, *cr;
    uint32_t input_count, y_count, cb_count, cr_count, first_row;
};
/* A contiguous two-row tile in the master. The two rows in 'data' are
   packed at exactly width, with pairs aligned to even pixel boundaries.
   Supply calibrated demosaiced samples and any filter overlap externally. */
struct zr_tile {
    struct zr_rows data;
    uint16_t column, width;
};
struct zr_frame_rate {
    uint32_t numerator, denominator;
};
/* Scalar byte counts for this library's public buffer representations.
   These are neither camera bus measurements nor compressed movie sizes. */
struct zr_movie_footprint {
    uint64_t tap_bytes, merged_bytes, linear_bytes, planar_bytes;
    uint64_t bytes_per_frame, bytes_per_second;
    uint32_t gain_plane_bytes, colour_tile_bytes;
};
struct zr_frame_progress {
    uint64_t integration, exposure_ns;
    uint32_t merged_planes, colour_rows;
    enum zr_site first_site;
    uint8_t open, model10;
    uint16_t colour_column;
};
struct zr_control {
    enum zr_activity activity;
    uint64_t generation, frame, last_iso_serial;
    struct zr_video_request request;
    struct zr_observed initial;
    enum zr_log_route route;
    struct zr_frame_progress progress;
    struct zr_preroll raw;
    uint32_t outstanding_lease, last_lease;
    struct zr_share share;
    const struct zr_words *words;
};

/* Explicit draft lookup only, without a native observation. Use
   zr_language_follow to bind captions to a verified camera selection.
   Preview or a switch into / out of playback invalidates the menu view. */
int zr_choose_words(struct zr_control *c, const char *tag);
int zr_review(struct zr_control *c, int enter);

/* Omit unrequested processing stages from the estimate. Pass an even
   maximum tile width for S-Log3 or zero for stock. Failure leaves out
   untouched. Frame rate is a positive rational in frames per second. */
int zr_movie_estimate(const struct zr_video_request *request, const struct zr_observed *actual,
                      struct zr_frame_rate rate, uint16_t tile_width, struct zr_movie_footprint *out);
/* For a LOW/HIGH request obtain a new direct, locked base observation in
   standby at begin, then a new rolling observation for every frame. KEEP
   does not request ISO control or assume a base. Never pass cached samples.
   The caller presents the exact observed configuration before each frame.
   Zero = no session. A new generation supersedes all previous callbacks. */
uint64_t zr_movie_begin(struct zr_control *c, const struct zr_video_request *request,
                        const struct zr_observed *actual);
int zr_movie_frame(struct zr_control *c, uint64_t generation, uint64_t frame,
                   const struct zr_observed *actual);
/* For each row of the sampled Bayer area, provide its two full split planes
   in order. Column 0 contains pixels 0, 2, ... and column 1 pixels 1, 3, ...
   The adapter must use the results for demosaic and white balance. */
int zr_movie_merge(struct zr_control *c, uint64_t generation,
                   const struct zr_gain_calibration *cal, const struct zr_readout *lo,
                   const struct zr_readout *hi, uint16_t *out, uint32_t capacity,
                   struct zr_gain_counts *counts);
/* Use only when gain_output == ZR_GAIN_Q16. Capacity is in output words.
   The per-frame integration ID must differ from the previous frame's.
   Both entry points reject the wrong output type without advancing. */
int zr_movie_merge_q16(struct zr_control *c, uint64_t generation,
                       const struct zr_gain_calibration *cal, const struct zr_readout *lo,
                       const struct zr_readout *hi, uint32_t *out, uint32_t capacity,
                       struct zr_gain_counts *counts);
/* Feed 2 rows per call after demosaic, white balance, calibration and any
   supported scaling to master size. No output for the stock path. */
enum zr_log_route zr_movie_rows(struct zr_control *c, uint64_t generation, uint64_t frame,
                                const struct zr_rows *data);
/* Optional bounded alternative to zr_movie_rows. Always use increasing
   columns from zero, then advance by two rows. On dual readout without
   scaling, both underlying rows must have been merged. The ISP may require
   more rows before delivery. With scaling, finish all merges first. */
enum zr_log_route zr_movie_tile(struct zr_control *c, uint64_t generation, uint64_t frame,
                                const struct zr_tile *tile);
/* Optional direct destination matching the zr-gui host model. This is not
   a physical encoder ABI. Use only on ordinary, writable, CPU-owned memory.
   One row holds triples of 10-bit samples in big-endian 32-bit words.
   Y and interleaved CbCr have the same byte stride. Lengths are capacities
   in bytes, storage_height counts allocated Y rows, including padding. */
struct zr_model10_surface {
    uint8_t *y, *uv;
    uint32_t y_bytes, uv_bytes;
    uint16_t stride, storage_height;
};
struct zr_model10_sizes {
    uint32_t active_row_bytes, y_bytes, uv_bytes;
};
struct zr_model10_writer {
    struct zr_control *owner;
    uint64_t generation, frame;
    struct zr_model10_surface dst;
    uint32_t next, carry[3];
};
struct zr_linear_tile {
    const struct zr_linear_rgb *input;
    uint32_t count; /* elements, two rows packed at width */
    uint16_t row, column, width;
};
int zr_model10_size(struct zr_size active, uint16_t stride, uint16_t storage_height,
                    struct zr_model10_sizes *out);
/* Use instead of zr_movie_frame for a standalone S-Log3 model frame.
   Zero-initialize one writer per control. Never copy it, change fields or swap
   destinations during a frame. Keep controller, writer, input and output
   allocations disjoint and valid. Don't recycle planes until released. */
int zr_movie_model10_frame(struct zr_control *c, uint64_t generation, uint64_t frame,
                            const struct zr_observed *actual, struct zr_model10_surface dst,
                            struct zr_model10_writer *writer);
/* Supply already calibrated linear RWG. Never pass the GUI's RGGB14
   directly. Invalid tiles do not advance. Discard all incomplete frames. */
int zr_movie_model10_tile(struct zr_model10_writer *writer, uint64_t generation,
                           uint64_t frame, struct zr_linear_tile tile);

/* Only submit a complete frame. A failed writer must be reported with zero.
   A successful acknowledgement permits admission of the next frame. */
int zr_movie_ready(const struct zr_control *c, uint64_t generation, uint64_t frame);
int zr_movie_written(struct zr_control *c, uint64_t generation, uint64_t frame, int accepted);
int zr_movie_stop(struct zr_control *c, uint64_t generation);
/* Call only when the encoder and writer have actually relinquished buffers.
   A release acknowledgement says nothing about the validity of the movie. */
int zr_movie_released(struct zr_control *c, uint64_t generation);

/* The caller may use zr_photo_crop and zr_monitor_fit to set photo and
   monitor geometry. Arm only after the real buffer budget is known. */
uint64_t zr_pre_arm(struct zr_control *c, unsigned fps, unsigned ms, unsigned slots);
/* Lease IDs increase throughout the burst, even if memory is reused. */
enum zr_hold_status zr_pre_hold(struct zr_control *c, uint64_t generation,
                                 struct zr_lease frame, uint32_t *evicted);
enum zr_pre_action { ZR_PRE_DISCARD = 0, ZR_PRE_SAVE };
int zr_pre_end(struct zr_control *c, uint64_t generation, enum zr_pre_action action, uint64_t trigger_us);
enum zr_take_status zr_pre_next(struct zr_control *c, uint64_t generation, struct zr_lease *out);
/* Acknowledge each evicted or dequeued handle only after the consumer releases it. */
int zr_pre_released(struct zr_control *c, uint64_t generation, uint32_t lease);

/* Open from playback only. Dispatch through the real authenticated adapter.
   Zero means no transfer has begun. This legacy path only checks counts. */
uint64_t zr_send_open(struct zr_control *c, const struct zr_photo *file,
                      uint64_t now_ms, uint64_t deadline_ms);
enum zr_share_action zr_send_event(struct zr_control *c, const struct zr_share_event *event);
enum zr_share_action zr_send_pump(struct zr_control *c, const struct zr_share_binding *binding,
                                 const struct zr_share_io *io, uint8_t *scratch, uint32_t capacity);

/* Prefer the checked path only when the adapter supports a receipt for the
   closed destination file. After open use the same send_event and send_pump
   calls for the selection, explicit confirmation and transfer. A byte-count
   event cannot finish a checked send. Never downgrade a pending attempt to
   the legacy path. Always retire it with zr_send_released after cleanup,
   including after a timeout or a cancellation before peer selection. */
uint64_t zr_send_open_checked(struct zr_control *c, const struct zr_photo *file,
                              uint64_t now_ms, uint64_t deadline_ms);
enum zr_share_action zr_send_receipt(struct zr_control *c, const struct zr_share_receipt *receipt,
                                    const struct zr_share_source *source);
enum zr_share_action zr_send_released(struct zr_control *c, const struct zr_share_release *release);
#ifdef __cplusplus
}
#endif
#endif
