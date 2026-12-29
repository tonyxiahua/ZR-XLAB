/* Geometry only, in active picture pixels. No sensor or file operations. */
#ifndef ZR_XLAB_FRAME_H
#define ZR_XLAB_FRAME_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

struct zr_size {
    uint16_t w, h;
};
struct zr_rect {
    uint16_t x, y, w, h;
};
struct zr_photo_plan {
    struct zr_rect rendered; /* JPEG, HEIF or framing guide */
    struct zr_rect raw;      /* region to request from the uncropped input */
};

enum zr_crop { ZR_CROP_4_3 = 1, ZR_CROP_239_100, ZR_CROP_65_24 };
enum zr_raw_area { ZR_RAW_CROP = 1, ZR_RAW_RETAIN_INPUT };
/* Invalid dimensions or unsupported choices return an empty plan.
   Supply the actual available raster, never padded or display dimensions. */
struct zr_photo_plan zr_photo_crop(struct zr_size input, enum zr_crop crop,
                                   enum zr_raw_area raw_area);

/* Fit the unsqueezed image into a square-pixel display. Use 100 for off.
   The returned rectangle applies to the viewfinder only. */
struct zr_rect zr_monitor_fit(struct zr_size input, struct zr_size display,
                              unsigned lens_percent);

/* Checks geometry, not optical field of view or actual sensor readout.
   A cropped raster must never be stretched to synthesize missing rows. */
enum zr_gate_fit {
    ZR_GATE_INVALID = 0,
    ZR_GATE_MISSING_ROWS,
    ZR_GATE_WRONG_WIDTH,
    ZR_GATE_EXACT_RASTER
};
enum zr_gate_fit zr_gate_compare(struct zr_size available, struct zr_size target);

#ifdef __cplusplus
}
#endif
#endif
