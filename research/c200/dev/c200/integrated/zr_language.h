/* Explicitly follow a selected native menu language. The adapter supplies
   verified tags. No region, preference cache, font or firmware writes here. */
#ifndef ZR_XLAB_LANGUAGE_H
#define ZR_XLAB_LANGUAGE_H
#include "zr_control_abi.h"
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
struct zr_control;
enum zr_language_origin {
    ZR_LANGUAGE_UNKNOWN, ZR_LANGUAGE_STARTUP_HINT, ZR_LANGUAGE_FOCUS, ZR_LANGUAGE_ACTIVE
};
struct zr_language_view {
    uint64_t boot, catalogue, serial;
    enum zr_language_origin origin;
    const char *selected;
    /* Current, enabled options only, in native order. One-based indices.
       For a fixed language use NULL, count=slot=can_choose=0. */
    const char *const *options;
    uint16_t count, slot;
    uint8_t can_choose;
};
struct zr_language_io {
    void *context;
    /* One coherent fresh sample each time, serial strictly increasing.
       Change catalogue on any change to the option set, order or permissions.
       Tags and arrays stay immutable through the call. Preserve a separate
       immutable snapshot for an explicit native selection (see below).
       All callbacks are bounded, synchronous and return 1 only on success. */
    int (*read)(void *, struct zr_language_view *);
    /* Optional. Compare the view to the live menu atomically, then request
       just that enabled menu item. A stale view must never change a setting. */
    int (*choose_if_current)(void *, const struct zr_language_view *, uint16_t slot);
};
struct zr_language_session {
    /* Zero-initialize once per controller and cold boot. Do not copy. */
    struct zr_control *owner;
    uint64_t boot, catalogue, last_serial, generation;
    uint16_t slot;
};
enum zr_language_result {
    ZR_LANGUAGE_INVALID, ZR_LANGUAGE_BUSY, ZR_LANGUAGE_UNAVAILABLE, ZR_LANGUAGE_UNMAPPED,
    ZR_LANGUAGE_REFRESH, ZR_LANGUAGE_UNCONFIRMED, ZR_LANGUAGE_FOLLOWING, ZR_LANGUAGE_CHANGED,
    /* Only select_native returns these. No add-on translation is available. */
    ZR_LANGUAGE_NATIVE_CURRENT, ZR_LANGUAGE_NATIVE_CHANGED,
    ZR_LANGUAGE_SPACE /* Sizing result from read_native or read_names. */
};
/* NULL target reads the original setting at rest or during playback. An
   explicit target requires a preceding read on the same idle controller.
   Use an exact listed tag (case and dash/underscore differences accepted).
   Translation aliases do not authorize a different native menu option.
   A matching read after a change proves neither rendering nor persistence.
   After UNCONFIRMED, observe again. Never issue a blind retry or rollback. */
enum zr_language_result zr_language_follow(struct zr_control *control,
    struct zr_language_session *session, const struct zr_language_io *io, const char *target);

/* Independent of draft coverage. Supply the complete last active view copied
   by the adapter on an idle read (FOLLOWING or UNMAPPED), and one explicit
   user choice in that view. Keep it immutable through return. The slot is
   one-based in the enabled list, never a translation index or device code.
   Tags are adapter-verified ASCII identifiers of 1..63 bytes with alphanumeric
   components separated by '-' or '_'. No guessed tags, truncated names or
   automatic selection. Read again after changing modes or previewing labels.
   CURRENT / FOLLOWING mean no change. Both CHANGED results require readback.
   NATIVE_CURRENT and NATIVE_CHANGED leave control->words NULL. */
enum zr_language_result zr_language_select_native(struct zr_control *control,
    struct zr_language_session *session, const struct zr_language_io *io,
    const struct zr_language_view *displayed, uint16_t slot);
#ifdef __cplusplus
}
#endif
#endif
