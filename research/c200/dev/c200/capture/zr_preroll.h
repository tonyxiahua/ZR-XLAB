/* Single-owner queue for pre-release buffer leases. Caller serializes access
   and owns the storage, capture clock, NEF writer and release operations. */
#ifndef ZR_XLAB_PREROLL_H
#define ZR_XLAB_PREROLL_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

enum zr_burst_state { ZR_BURST_IDLE = 0, ZR_BURST_ARMED, ZR_BURST_FROZEN, ZR_BURST_CANCEL };
enum zr_hold_status { ZR_HOLD_REJECT = 0, ZR_HOLD_OK, ZR_HOLD_REPLACED };
enum zr_take_status { ZR_TAKE_NONE = 0, ZR_TAKE_RELEASE, ZR_TAKE_SAVE };
struct zr_lease {
    uint64_t time_us;
    uint32_t id;
};
struct zr_preroll {
    struct zr_lease items[120];
    uint64_t trigger_us;
    uint32_t window_us;
    uint16_t limit, first, count;
    enum zr_burst_state state;
};

/* Zero-initialize once. Off means do not arm. A nonzero return is the
   retained lease count. Exclude the incoming frame and writer's buffers
   from available_slots. No implicit downgrade on insufficient buffers. */
unsigned zr_preroll_arm(struct zr_preroll *q, unsigned fps, unsigned duration_ms,
                        unsigned available_slots);
/* Each nonzero id denotes a distinct retained buffer. Time must increase.
   Rejection leaves the incoming lease with the caller. On replacement the
   caller owns the evicted id. Use independent output storage. */
enum zr_hold_status zr_preroll_hold(struct zr_preroll *q, struct zr_lease frame,
                                    uint32_t *evicted_id);
/* Freeze on the same monotonic clock as the input. Cancel allows all
   outstanding leases to be reclaimed, including after a writer failure. */
int zr_preroll_trigger(struct zr_preroll *q, uint64_t trigger_us);
void zr_preroll_cancel(struct zr_preroll *q);
/* Drain until NONE. Both SAVE and RELEASE transfer one lease back. Never
   release a SAVE buffer until its writer has finished consuming it. */
enum zr_take_status zr_preroll_take(struct zr_preroll *q, struct zr_lease *out);

#ifdef __cplusplus
}
#endif
#endif
