/* Consolidated single-owner C API for a future camera adapter.
   Initialize one zr_control to zero per camera, serialize calls and preserve
   its counter across mode changes. Fields are diagnostic, not write controls. */
#ifndef ZR_XLAB_CONTROL_H
#define ZR_XLAB_CONTROL_H
#include "../capture/zr_frame.h"
#include "../capture/zr_preroll.h"
#include "../color/zr_log.h"
#include "zr_gain.h"
#include "zr_text.h"

#ifdef __cplusplus
extern "C" {
#endif

enum zr_activity {
    ZR_READY = 0, ZR_RECORDING, ZR_FLUSHING, ZR_PREROLL, ZR_PLAYBACK, ZR_SHARING
};
struct zr_video_request {
    enum zr_log_choice colour;
    enum zr_base base;
    uint8_t full_height, dual_readout;
    uint32_t format_id;
};
struct zr_observed {
    /* Physical camera adapter observations, never derived from menu intent. */
    uint32_t format_id;
    enum zr_log_path path;
    enum zr_log_signal source, sink;
    struct zr_size full_active, sampled, master;
    struct zr_iso_status iso;
    uint8_t simultaneous_taps;
};
/* An ordered pair of contiguous linear input rows with separate Y, Cb, Cr
   outputs. Capacities are element counts. The two Y rows are contiguous,
   chroma is planar and each word holds one low-aligned 10-bit sample. */
struct zr_rows {
    const struct zr_linear_rgb *input;
    uint16_t *y, *cb, *cr;
    uint32_t input_count, y_count, cb_count, cr_count, first_row;
};
struct zr_frame_progress {
    uint64_t integration, exposure_ns;
    uint32_t merged_planes, colour_rows;
    enum zr_site first_site;
    uint8_t open;
};
struct zr_control {
    enum zr_activity activity;
    uint64_t generation, frame;
    struct zr_video_request request;
    struct zr_observed initial;
    enum zr_log_route route;
    struct zr_frame_progress progress;
    struct zr_preroll raw;
    uint32_t outstanding_lease, last_lease;
    struct zr_share share;
    const struct zr_words *words;
};

/* No implicit language fallback or changes to factory settings. */
int zr_choose_words(struct zr_control *c, const char *tag);
int zr_review(struct zr_control *c, int enter);

/* The caller presents the exact observed configuration before each frame.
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
/* Feed 2 rows per call after demosaic, white balance, calibration and any
   supported scaling to master size. No output for the stock path. */
enum zr_log_route zr_movie_rows(struct zr_control *c, uint64_t generation, uint64_t frame,
                                const struct zr_rows *data);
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
   A zero result means no transfer has begun. */
uint64_t zr_send_open(struct zr_control *c, const struct zr_photo *file,
                      uint64_t now_ms, uint64_t deadline_ms);
enum zr_share_action zr_send_event(struct zr_control *c, const struct zr_share_event *event);
enum zr_share_action zr_send_pump(struct zr_control *c, const struct zr_share_binding *binding,
                                 const struct zr_share_io *io, uint8_t *scratch, uint32_t capacity);
#ifdef __cplusplus
}
#endif
#endif
