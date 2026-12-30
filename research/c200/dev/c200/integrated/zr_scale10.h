/* Area reduction of calibrated sensor rows in linear light, before Log
   encoding and chroma sampling. No scaler registers or camera transport. */
#ifndef ZR_XLAB_SCALE10_H
#define ZR_XLAB_SCALE10_H
#include "zr_pair10.h"

#ifdef __cplusplus
extern "C" {
#endif

/* One unfinished area integral and, if present, a pending even output row.
   Opaque. Use the structure size on the target, including tail padding. */
struct zr_scale10_column {
    int64_t r, g, b;
    struct zr_linear_rgb top;
};
struct zr_scale10_memory {
    int32_t *rows; /* four normalized lines at measured input width */
    uint32_t words; /* capacity in int32_t elements */
    struct zr_scale10_column *columns; /* one per output column */
    uint32_t count; /* capacity in columns */
};
struct zr_scale10_writer {
    struct zr_pair10_writer input;
    struct zr_scale10_column *columns;
    uint32_t count, received;
    uint16_t numerator, denominator; /* input width / output width */
    struct zr_linear_rgb tile[2 * ZR_BAYER_TILE_WIDTH];
};

/* Use in place of zr_movie_frame. Input and master must be even, strictly
   reduced and have identical aspect ratio. The input is the actual active
   region after cropping. The master size does not establish its extent,
   origin, lens, stabilization window or measured field of view.
   Use a fresh, calibrated profile for the current exposure. For single
   readout only colour is used. For dual readout use ZR_GAIN_Q16 with both
   gain profiles and the same simultaneous tap checks as zr_pair10.h.
   Zero-initialize writer. Preserve it, the owner and workspaces throughout
   the frame. Keep all storage separate. Hold output until released. */
int zr_movie_scale10_frame(struct zr_control *control, struct zr_bayer_key key,
                           const struct zr_observed *actual, struct zr_model10_surface dst,
                           const struct zr_pair10_profile *profile,
                           struct zr_scale10_memory memory, struct zr_scale10_writer *writer);

/* Pick exactly one row source per frame. In the single case present the
   full split storage row with its physical row number, as in zr_bayer.h.
   In the paired case use active coordinates as in zr_pair10.h. Rows must
   remain valid during the call and arrive in increasing order. A rejected
   descriptor cannot advance the frame. Never submit a partial surface.
   Follow zr_movie_ready, zr_movie_written and zr_movie_released rules. */
int zr_movie_scale10_single(struct zr_scale10_writer *writer, const struct zr_bayer_line *line);
int zr_movie_scale10_pair(struct zr_scale10_writer *writer, const struct zr_pair10_line *line);

#ifdef __cplusplus
}
#endif
#endif
