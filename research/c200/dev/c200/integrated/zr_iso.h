/* Independent base sensitivity controls. No camera transport or register I/O. */
#ifndef ZR_XLAB_ISO_H
#define ZR_XLAB_ISO_H
#include "zr_control_abi.h"
#include "zr_gain.h"
#ifdef __cplusplus
extern "C" {
#endif
struct zr_control;
enum zr_iso_codec { ZR_ISO_NO_CODEC, ZR_ISO_R3D_NE, ZR_ISO_HEVC10 };
enum zr_iso_origin { ZR_ISO_NO_SOURCE, ZR_ISO_VALUE_OR_MARK, ZR_ISO_BASE_READBACK };
enum zr_iso_lock { ZR_ISO_UNKNOWN, ZR_ISO_NO_LOCK, ZR_ISO_FREE, ZR_ISO_HELD };
enum zr_iso_phase { ZR_ISO_NO_PHASE, ZR_ISO_STANDBY, ZR_ISO_ROLLING };
struct zr_iso_mode {
    /* Replace epoch on camera, boot, mode, codec, tone or format changes. */
    uint64_t epoch;
    uint32_t format_id;
    enum zr_iso_codec codec;
};
struct zr_iso_reading {
    struct zr_iso_mode mode;
    /* Fresh sample serial, increasing across modes for this controller.
       Never re-stamp cached values. Zero denotes a missing observation. */
    uint64_t serial;
    enum zr_iso_origin origin;
    enum zr_iso_phase phase;
    struct zr_iso_range supported;
    uint32_t observed_base, working_iso; /* Working ISO may be unknown (0). */
    enum zr_iso_lock lock; /* NO_LOCK = confirmed absent, not unknown. */
    uint8_t can_select, can_lock;
};
enum zr_iso_intent { ZR_ISO_NONE, ZR_ISO_SELECT, ZR_ISO_SELECT_LOCK, ZR_ISO_UNLOCK };
struct zr_iso_command {
    struct zr_iso_mode mode;
    enum zr_iso_intent intent;
    enum zr_base base; /* KEEP only for explicit unlock */
};
enum zr_iso_operation { ZR_ISO_SET_BASE = 1, ZR_ISO_HOLD = 2, ZR_ISO_RELEASE = 4 };
struct zr_iso_io {
    void *context;
    /* Bounded, synchronous, non-reentrant callbacks. Return exactly 1 on
       success. Fill the complete snapshot from one coherent observation. */
    int (*read)(void *, struct zr_iso_reading *);
    /* Atomically verify the entire precondition against live state before
       applying a SINGLE operation. If unavailable, do not bind this callback.
       Never change working ISO, Auto ISO or another setting on our behalf. */
    int (*compare_apply)(void *, const struct zr_iso_reading *expected,
                         enum zr_iso_operation op, uint32_t target_base);
};
enum zr_iso_outcome {
    ZR_ISO_INVALID, ZR_ISO_BUSY, ZR_ISO_UNAVAILABLE, ZR_ISO_UNLOCK_FIRST,
    ZR_ISO_UNCONFIRMED, ZR_ISO_SELECTED, ZR_ISO_LOCKED, ZR_ISO_UNLOCKED
};
struct zr_iso_result {
    enum zr_iso_outcome outcome;
    uint8_t attempted, confirmed; /* bit masks of zr_iso_operation, in this call */
};
/* Idle only. Failed commands can have side effects. Check both masks and
   acquire fresh state on any failure. No automatic undo or retry. */
struct zr_iso_result zr_iso_change(struct zr_control *c, struct zr_iso_command command,
                                   const struct zr_iso_io *io);
/* For explicit low/high requests only. Does not establish freshness by itself. */
int zr_iso_locked(enum zr_base choice, const struct zr_iso_reading *sample,
                  enum zr_iso_phase phase);
#ifdef __cplusplus
}
#endif
#endif
