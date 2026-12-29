/* Standalone colour math. No firmware ABI, device I/O or persistent writes. */
#ifndef ZR_XLAB_LOG_H
#define ZR_XLAB_LOG_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum zr_log_path {
    ZR_PATH_UNVERIFIED = 0,
    ZR_PATH_H265_10_RECORD,
    ZR_PATH_VIEWFINDER,
    ZR_PATH_HDMI,
    ZR_PATH_RAW,
    ZR_PATH_OTHER
};

enum zr_log_signal {
    ZR_SIGNAL_UNKNOWN = 0,
    ZR_LINEAR_RWG_Q20, /* D65, white balanced, 0.18 is middle grey. */
    ZR_LOG3G10_RGB,
    ZR_SLOG3_CINE_RGB10_FULL,
    ZR_SLOG3_CINE_420_FULL_CENTER_BT709
};

enum zr_log_choice { ZR_KEEP_STOCK = 0, ZR_SLOG3_CINE };

enum zr_log_route { ZR_LOG_REJECT = 0, ZR_LOG_STOCK, ZR_LOG_APPLY_CINE };

/* Re-evaluate on every change of mode. Stock includes Nikon's Log3G10.
   An unknown signal or a display surface never authorizes record processing. */
enum zr_log_route zr_log_select(enum zr_log_choice choice, enum zr_log_path path,
                                enum zr_log_signal source, enum zr_log_signal sink);

#define ZR_LINEAR_ONE 1048576
#define ZR_STEPS 64
#define ZR_OCTAVES 13

struct zr_linear_rgb {
    int32_t r, g, b;
};
struct zr_rgb10 {
    uint16_t r, g, b;
};

/* Signed row-major Q20. Curve entries are full-range 10-bit codes with
   16 fractional bits. Knot (k*64+j) is at 2^(k-7) * (1+j/64).
   Use the linear toe through the join. Clamp only at final quantization.
   This representation is independent of any camera register layout. */
struct zr_log_tables {
    int32_t rwg_to_cine[3][3];
    int32_t toe_end_q20;
    int32_t toe_slope_q16;
    uint32_t curve_q16[ZR_OCTAVES * ZR_STEPS + 1];
};

const struct zr_log_tables *zr_slog3_tables(void);

/* A reference sample for an adapter with the verified linear input above.
   Output is RGB, not packed HEVC, Y'CbCr, a video tag or a display LUT. */
struct zr_rgb10 zr_slog3_sample(struct zr_linear_rgb linear_rwg);

/* Row-major 2x2. Center-sited, full-range, 10-bit scalar samples. The
   BT.709 coefficients describe Y'CbCr only, not primaries or transfer.
   No writes on reject or stock. This does not specify a device packing. */
struct zr_linear_quad {
    struct zr_linear_rgb pixel[4];
};
struct zr_log_420 {
    uint16_t y[4], cb, cr;
};

enum zr_log_route zr_log_encode_quad(enum zr_log_choice choice, enum zr_log_path path,
                                     enum zr_log_signal source, enum zr_log_signal sink,
                                     const struct zr_linear_quad *input,
                                     struct zr_log_420 *output);

#ifdef __cplusplus
}
#endif
#endif
