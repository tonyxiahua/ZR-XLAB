/* Explicit recording trial for a separately characterized linear colour
   source. The adapter owns identification of that source and its epoch. */
#ifndef ZR_XLAB_CINE_H
#define ZR_XLAB_CINE_H
#include "zr_control.h"

#ifdef __cplusplus
extern "C" {
#endif

enum zr_cine_origin {
    ZR_CINE_UNKNOWN = 0,
    ZR_CINE_LINEAR_BEFORE_F, /* White-balanced D65 RWG, before REDline F. */
    ZR_CINE_LINEAR_AFTER_F,
    ZR_CINE_ENCODED
};
struct zr_cine_input {
    enum zr_cine_origin origin;
    uint32_t format_id;
};

/* Use this entry only for an S-Log3 / S-Gamut3.Cine main recording with a
   verified pre-F source. Roll the observed format_id on any input transform
   or calibration change. Submit the observation on every frame as usual.
   On failure stop here. Do not silently retry with a different transform.
   zr_movie_begin keeps its original colour behaviour for all callers. */
uint64_t zr_movie_begin_d65(struct zr_control *, const struct zr_video_request *,
                            const struct zr_observed *, struct zr_cine_input);

#ifdef __cplusplus
}
#endif
#endif
