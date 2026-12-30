/* Ordered, simultaneous two-tap CFA to the zr-gui Main 10 surface.
   Independent research interface. No camera transport or device defaults. */
#ifndef ZR_XLAB_PAIR10_H
#define ZR_XLAB_PAIR10_H
#include "zr_bayer.h"

#ifdef __cplusplus
extern "C" {
#endif

/* One measured identity covers both taps, normalization and the matrix.
   Each limit in colour.ceiling_q16 must include the low-tap clipping code
   after black subtraction. Sites in order R, Gr, Gb, B. */
struct zr_pair10_profile {
    struct zr_bayer_calibration colour;
    struct zr_gain_calibration gain[4];
};

/* Entire active row, already aligned. For each tap, [0] spans even active
   pixels and [1] odd active pixels. Row and column are zero based relative
   to the active origin, regardless of sensor margins. Supply the actual
   exposure and calibration identity of this row. No inferred timestamps. */
struct zr_pair10_line {
    struct zr_bayer_key key;
    struct zr_readout low[2], high[2];
};

/* Zero-initialize, then keep exclusive and stationary. Members, including
   the nested writer and temporary rows, must not be edited or copied.
   The counts are diagnostic only. Read them after an entire frame is ready. */
struct zr_pair10_writer {
    struct zr_bayer10_writer sensor;
    struct zr_gain_calibration gain[4];
    int32_t *rows;
    uint32_t words;
    struct zr_gain_counts totals;
};

/* Begin in place of zr_movie_frame for unscaled S-Log3 Main 10 with
   simultaneous readouts and ZR_GAIN_Q16. Provide 4 * active width int32_t
   words of scratch. Separate all live buffers, writer, descriptors and
   controller. Keep the scratch valid until frame completion or abort.
   Keep the output valid until the actual encoder has released it. */
int zr_movie_pair10_frame(struct zr_control *control, struct zr_bayer_key key,
                          const struct zr_observed *actual, struct zr_model10_surface dst,
                          const struct zr_pair10_profile *profile, int32_t *scratch,
                          uint32_t words, struct zr_pair10_writer *writer);

/* Call once per row, in increasing order. Inputs remain immutable for
   this call only. A rejected descriptor consumes no row. If processing
   fails after consumption the controller enters FLUSHING. Never submit
   partial output. Check zr_movie_ready before submitting, then acknowledge
   the actual result with zr_movie_written. No encoding or I/O here. */
int zr_movie_pair10_row(struct zr_pair10_writer *writer, const struct zr_pair10_line *line);

#ifdef __cplusplus
}
#endif
#endif
