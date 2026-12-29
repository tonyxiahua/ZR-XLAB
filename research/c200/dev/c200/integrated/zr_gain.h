/* Pure camera-side arithmetic. No hardware addresses or device calls. */
#ifndef ZR_XLAB_GAIN_H
#define ZR_XLAB_GAIN_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

/* A base selection is an intent. The adapter must apply and read it back
   for the same format, before admitting a frame. Never infer base from EI. */
enum zr_base { ZR_BASE_KEEP = 0, ZR_BASE_LOW, ZR_BASE_HIGH };
struct zr_iso_range {
    uint32_t low, high;
};
struct zr_iso_status {
    struct zr_iso_range supported;
    uint32_t observed_base;
    uint8_t lock_confirmed;
};
uint32_t zr_base_request(enum zr_base choice, struct zr_iso_range supported);
int zr_base_matches(enum zr_base choice, struct zr_iso_status status);

/* Two already aligned, linear readouts of one sensor plane. Both must be
   identified by the capture adapter. No frame alternation or bracketing. */
enum zr_tap { ZR_TAP_LOW = 1, ZR_TAP_HIGH };
enum zr_site { ZR_SITE_UNKNOWN = 0, ZR_SITE_R, ZR_SITE_GR, ZR_SITE_GB, ZR_SITE_B };
struct zr_readout {
    /* integration identifies one exposure event, not its duration. */
    uint64_t frame, integration, exposure_ns;
    uint32_t row, column, samples;
    enum zr_tap tap;
    enum zr_site site;
    const uint16_t *pixels;
};
struct zr_gain_calibration {
    enum zr_site site;
    uint16_t black_low, clip_low, black_high, clip_high;
    /* Two breakpoints expressed in high-gain codes AFTER black subtraction. */
    uint16_t start, end;
    /* Low-gain signal / high-gain signal in Q16, from this sensor and mode. */
    uint32_t high_to_low_q16;
};
enum zr_gain_output { ZR_GAIN_CODES = 0, ZR_GAIN_Q16 = 1 };
struct zr_gain_counts {
    uint32_t high, mixed, low, clipped;
};
/* All pointers must remain valid. Keep descriptors and counts separate
   from sample buffers. Returns zero without output for invalid inputs.
   Output = black-subtracted linear low-gain code units, before demosaic. */
int zr_merge_readouts(const struct zr_gain_calibration *cal,
                      const struct zr_readout *lo, const struct zr_readout *hi,
                      uint16_t *out, uint32_t capacity, struct zr_gain_counts *counts);
/* Same units with 16 fractional bits. Capacity is in uint32_t samples.
   Preserve all bits through the calibrated ISP. Not normalized RGB or a
   camera RAW format. Descriptors, counts and sample buffers must not alias. */
int zr_merge_readouts_q16(const struct zr_gain_calibration *cal,
                          const struct zr_readout *lo, const struct zr_readout *hi,
                          uint32_t *out, uint32_t capacity, struct zr_gain_counts *counts);
#ifdef __cplusplus
}
#endif
#endif
