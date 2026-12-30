/* Optional recorder observations. No hardware or movie file I/O. */
#ifndef ZR_XLAB_RECORD10_H
#define ZR_XLAB_RECORD10_H
#include "zr_control.h"
#ifdef __cplusplus
extern "C" {
#endif

enum zr_record10_tone {
    ZR_REC_TONE_UNKNOWN, ZR_REC_LOG3G10, ZR_REC_SLOG3, ZR_REC_OTHER_TONE
};
enum zr_record10_gamut {
    ZR_REC_GAMUT_UNKNOWN, ZR_REC_RWG, ZR_REC_CINE, ZR_REC_OTHER_GAMUT
};
enum zr_record10_source {
    ZR_REC_UNKNOWN, ZR_REC_MENU, ZR_REC_MONITOR, ZR_REC_PROXY,
    ZR_REC_MAIN_CONFIG, ZR_REC_MAIN_ACCEPTED
};

/* One coherent observation of the effective recorder configuration or a
   matching primary HEVC encoder input acceptance. Do not fill this from the
   request, an overlay, ISO, a MOV tag or a read of the codec selector alone.
   Frame is zero for standby. During recording use consecutive one-based input
   ordinals before encoder reordering, not DTS order or display refreshes.
   Increase epoch on format, rate, size, tone, gamut or pipeline changes.
   Use the same mode epoch as a direct base lock, when one is requested. */
struct zr_record10_sample {
    uint64_t boot, epoch, serial, generation, frame;
    uint32_t format_id;
    enum zr_record10_source source;
    enum zr_log_path path;
    enum zr_record10_tone tone;
    enum zr_record10_gamut gamut;
    struct zr_size master;
    struct zr_frame_rate rate;
    uint8_t mov, luma_bits, chroma_bits;
};

/* One zero-initialized tracker per controller and cold boot. Do not copy,
   edit or reset between takes. Samples are separate, immutable inputs.
   The serial increases across all observations, including mode changes. */
struct zr_record10 {
    struct zr_control *owner;
    uint64_t boot, epoch, serial, generation, frames;
    struct zr_frame_rate rate;
    enum zr_record10_tone tone;
    enum zr_activity pipeline;
    struct zr_size master;
    uint32_t format_id;
};

/* After a successful movie_begin (or movie_begin_d65), before opening a
   frame, compare the requested pair and exact cadence to an independent
   observation. LOG3G10 requires the stock path and REDWideGamutRGB. SLOG3
   requires the linear-to-S-Gamut3.Cine path. Callers must check for 1. */
int zr_record10_attach(struct zr_control *, struct zr_record10 *, uint64_t generation,
    enum zr_record10_tone intended, struct zr_frame_rate rate,
    const struct zr_record10_sample *standby);

/* Use the regular frame opener and pixel path. Replace movie_written with
   this call for every input. Missing or conflicting current evidence and
   incomplete pixels invalidate the take and enter FLUSHING. Stale calls
   never confirm a frame or close another take. */
int zr_record10_written(struct zr_control *, struct zr_record10 *,
    uint64_t generation, uint64_t frame, const struct zr_record10_sample *accepted);

/* Replaces movie_stop on this path. Returns the number of consecutive
   accepted inputs, or zero if invalid or incomplete. A positive result does
   not establish output precision, tone accuracy, muxing, playback or storage.
   On FLUSHING, wait for actual release before calling movie_released. */
uint64_t zr_record10_stop(struct zr_control *, const struct zr_record10 *,
    uint64_t generation);

#ifdef __cplusplus
}
#endif
#endif
