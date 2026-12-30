/* Copy the labels of one observed factory menu. No device or settings I/O. */
#ifndef ZR_XLAB_LANGUAGE_NAMES_H
#define ZR_XLAB_LANGUAGE_NAMES_H
#include "zr_native_menu.h"
#ifdef __cplusplus
extern "C" {
#endif

/* bytes is the exact UTF-8 byte count, excluding any terminator. rtl is the
   native row direction (0 or 1), independent of the active UI direction.
   Present each label as an isolated text run with native shaping and fonts. */
struct zr_language_name {
    const char *text;
    uint16_t bytes;
    uint8_t rtl;
};

/* The same read provides the complete enabled menu, names and active slot.
   One name per option, in native order. A fixed language with zero options
   supplies exactly one display name, for the current language. */
struct zr_language_named_view {
    struct zr_language_view menu;
    const struct zr_language_name *names;
    uint16_t count;
};
struct zr_language_names_io {
    void *context;
    /* Follow zr_language_io.read rules. Also change catalogue if a name or
       direction changes. Keep all input memory stable through return.
       The source provides accessible spans of the reported lengths. */
    int (*read)(void *, struct zr_language_named_view *);
};

struct zr_language_names_storage {
    struct zr_language_storage ids;
    struct zr_language_name *names;
    char *text;
    uint32_t bytes;
    uint16_t count;
};
struct zr_language_names_copy {
    struct zr_language_copy ids;
    const struct zr_language_name *names;
    uint32_t bytes;
    uint16_t count;
};

/* Zero capacities query required sizes. SPACE publishes sizes only, even
   when only one of four buffers is short. FOLLOWING and UNMAPPED both
   publish an owned snapshot. The labels have an added trailing NUL.
   Every other result leaves the output untouched. Never use old output
   after a failure. Buffers, controller, state, adapter and out must be
   disjoint. Use separate memory from all source spans and opaque context.
   Freeze the whole copy until selection returns. Pass &out->ids.view and
   the explicit one-based native slot to zr_language_select_native with
   the same adapter's ordinary read and choose callbacks. Never choose by
   a translated label, a display name or a draft index. */
enum zr_language_result zr_language_read_names(struct zr_control *,
    struct zr_language_session *, const struct zr_language_names_io *,
    struct zr_language_names_storage, struct zr_language_names_copy *);

#ifdef __cplusplus
}
#endif
#endif
