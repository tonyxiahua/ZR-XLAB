/* Read-only check of an experimental HEVC primary after closing its MOV.
   No files, heap, callbacks, decoder, recorder or device access. */
#ifndef ZR_XLAB_SEQUENCE10_H
#define ZR_XLAB_SEQUENCE10_H
#include "zr_record10.h"

#ifdef __cplusplus
extern "C" {
#endif

struct zr_header10_bytes {
    const uint8_t *data;
    uint32_t bytes;
};

/* Carry the original observation identity with each independent source. */
struct zr_header10_key {
    uint64_t boot, epoch, generation;
    uint32_t format_id;
};
struct zr_header10_encoder {
    struct zr_header10_key key;
    /* Exactly one VPS, SPS and PPS from the primary encoder, unchanged for
       the whole take. Keep NAL headers and emulation prevention, no framing. */
    struct zr_header10_bytes vps, sps, pps;
};
struct zr_header10_movie {
    struct zr_header10_key key;
    /* One complete moov atom including its 8-byte size/type header. */
    struct zr_header10_bytes moov;
};

/* Bit mask. Only zero means that all implemented checks agree. The order of
   structural checks limits later diagnostics when a field is unavailable. */
enum zr_header10_issue {
    ZR_H10_INPUT = 1u << 0U,       /* absent, overlapping or out of bounds */
    ZR_H10_TAKE = 1u << 1U,        /* wrong observation or unfinished take */
    ZR_H10_UNSUPPORTED = 1u << 2U, /* outside the narrow experimental subset */
    ZR_H10_CONTAINER = 1u << 3U,   /* missing, ambiguous or truncated fields */
    ZR_H10_PARAMETERS = 1u << 4U,  /* encoder and hvcC disagree */
    ZR_H10_PICTURE = 1u << 5U,     /* geometry, sampling or bit depth */
    ZR_H10_SIGNAL = 1u << 6U,      /* range, matrix, colour tags or siting */
    ZR_H10_CLOCK = 1u << 7U,       /* VUI clock ratio differs */
    ZR_H10_LEVEL = 1u << 8U,       /* size or luma sample rate exceeds level */
    ZR_H10_SAMPLES = 1u << 9U,     /* sample count or size table */
    ZR_H10_TIME = 1u << 10U        /* duration, time scale or sample interval */
};

/* After a positive zr_record10_stop, before zr_movie_released. Pass the
   actual stop result. This cannot authenticate caller observations. Supply
   disjoint, stable buffers from the same take, <= 4096 bytes per parameter
   set and <= 16 MiB for moov. Only for the S-Log3 experiment with the
   single-layer, progressive, no-reorder hvc1 layout described in the study.
   Stock Log3G10 stays outside this check. No state changes on any return.
   Even a match proves no transfer curve, image precision, VCL integrity,
   sensor coverage, write durability, camera playback or installability. */
uint32_t zr_record10_headers(const struct zr_record10 *tracker, uint64_t stopped,
                             const struct zr_header10_encoder *encoder,
                             const struct zr_header10_movie *movie);
#ifdef __cplusplus
}
#endif
#endif
