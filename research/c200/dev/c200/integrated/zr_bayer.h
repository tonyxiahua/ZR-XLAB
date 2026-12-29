/* Independent linear sensor adapter for the GUI's Main 10 memory layout.
   No camera defaults. Supply a measured profile for this exact readout,
   format, white balance, exposure scale and base, separately from menu intent. */
#ifndef ZR_XLAB_BAYER_H
#define ZR_XLAB_BAYER_H
#include "zr_control.h"

#ifdef __cplusplus
extern "C" {
#endif

#define ZR_BAYER_TILE_WIDTH 64

/* A unique exposure, real time in ns and calibration identity. No inference
   from a presentation timestamp, requested ISO, filename or row contents. */
struct zr_bayer_key {
    uint64_t generation, frame, integration, exposure_ns, calibration;
};

enum zr_bayer_source { ZR_BAYER_UNSET = 0, ZR_SINGLE_Q16 = 1, ZR_MERGED_Q16 = 2 };
struct zr_bayer_calibration {
    uint64_t calibration;
    uint32_t format_id;
    uint32_t base_iso; /* actual locked base or zero for KEEP, not EI */
    struct zr_size raster; /* active area, identical to the observed master */
    struct zr_size storage; /* physical buffer extent, including any margins */
    uint16_t x, y; /* verified active origin in storage, never guessed */
    enum zr_site stored_first;
    enum zr_bayer_source source;
    enum zr_site first; /* sensor site at the selected raster origin */
    /* R, Gr, Gb, B, indexed by site minus one. Values are black-subtracted,
       unsigned linear sensor codes with 16 fractional bits. Unity specifies
       the response to a scene-neutral 1.0 under the current illumination.
       It need not coincide with clipping. Apply neither WB nor gain twice. */
    uint32_t unity_q16[4], ceiling_q16[4];
    /* After per-site normalization. Signed Q20 row-major matrix from
       white-balanced camera RGB into linear REDWideGamutRGB. Each row
       must sum to ZR_LINEAR_ONE, with a nonzero determinant. */
    int32_t to_rwg_q20[3][3];
};

struct zr_bayer_plane {
    const uint32_t *data;
    uint32_t count; /* samples, not bytes, from the beginning of the row */
    enum zr_site site;
};
struct zr_bayer_line {
    struct zr_bayer_key key;
    uint16_t row; /* storage row, including the leading margin */
    struct zr_bayer_plane even, odd; /* full split row, not interleaved */
};
struct zr_bayer_block {
    uint16_t row, column, width; /* two output rows, even coordinates */
    uint16_t count; /* valid entries in lines */
    /* Strictly increasing full storage rows for active [row-1, row+2],
       clipped to the active raster and shifted by the measured y origin.
       Internal tile boundaries use real neighbours, including the columns
       immediately outside the tile. Never mirror there. */
    struct zr_bayer_line lines[4];
};

/* Caller-owned, zero-initialized, exclusive and immovable like the surface
   writer. Opaque state. Do not copy or edit, including the nested writer. */
struct zr_bayer10_writer {
    struct zr_model10_writer packed;
    struct zr_bayer_key key;
    struct zr_bayer_calibration profile;
    uint64_t scale[4];
    int32_t window[4][ZR_BAYER_TILE_WIDTH + 2];
    struct zr_linear_rgb rgb[2 * ZR_BAYER_TILE_WIDTH];
};

/* Use instead of zr_movie_model10_frame for a full-resolution, unscaled
   H.265 10-bit S-Log3 frame. Supply actual mode observations. Low/high taps
   require zr_movie_merge_q16 on each plane before the window is admitted.
   Plane metadata, pointers and lengths describe storage. For merged crops
   deposit each active split plane at its corresponding stored parity and
   offset, or declare an unpadded active buffer. Merging itself always uses
   active coordinates. Single-tap input is linear and black-subtracted too. */
int zr_movie_bayer10_frame(struct zr_control *c, struct zr_bayer_key key,
                           const struct zr_observed *actual, struct zr_model10_surface dst,
                           const struct zr_bayer_calibration *profile,
                           struct zr_bayer10_writer *writer);
/* Submit even widths up to ZR_BAYER_TILE_WIDTH in raster order. Keep all
   referenced buffers distinct and immutable for the call. On rejection,
   do not submit the image to the encoder. A valid tile advances exactly
   once. The writer's rgb scratch is overwritten, including on rejection. */
int zr_movie_bayer10_tile(struct zr_bayer10_writer *writer, uint64_t generation,
                          uint64_t frame, const struct zr_bayer_block *block);

#ifdef __cplusplus
}
#endif
#endif
