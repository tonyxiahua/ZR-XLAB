/* Caller-owned copy of a native language menu. No storage or camera I/O. */
#ifndef ZR_XLAB_NATIVE_MENU_H
#define ZR_XLAB_NATIVE_MENU_H
#include "zr_language.h"
#ifdef __cplusplus
extern "C" {
#endif

/* Use disjoint buffers outside the adapter and controller. A pointer slot
   per option and the exact byte count of all tags (including the selected
   spelling and all NULs) suffice. Empty storage requests sizing only. */
struct zr_language_storage {
    const char **options;
    char *text;
    uint32_t bytes;
    uint16_t rows;
};
struct zr_language_copy {
    struct zr_language_view view;
    uint32_t bytes;
    uint16_t rows;
};

/* Performs one fresh read, without choosing anything. FOLLOWING or UNMAPPED
   publishes a copy, including the exact native identifiers. SPACE publishes
   required sizes with an empty view, leaving the two buffers untouched.
   Other results publish nothing. Repeat with a new observation after sizing.
   For a fixed language only the selected tag takes storage.
   Keep the copy and its buffers frozen from display through the return of
   zr_language_select_native(..., &copy.view, slot). Refresh on every change.
   The adapter may reuse its input buffers between calls. */
enum zr_language_result zr_language_read_native(struct zr_control *,
    struct zr_language_session *, const struct zr_language_io *,
    struct zr_language_storage, struct zr_language_copy *);

/* Notify an external settings change or an uncertain load outcome at rest
   or in playback. This invalidates old choices and captions without reading
   or changing the device. Observe the active language before displaying it. */
int zr_language_forget(struct zr_control *);

#ifdef __cplusplus
}
#endif
#endif
