/* UTF-8 labels for the add-on only. A language tag is supplied by the host.
   Never modify the region, enabled languages or firmware setting store. */
#ifndef ZR_XLAB_TEXT_H
#define ZR_XLAB_TEXT_H
#include "zr_share.h"
#ifdef __cplusplus
extern "C" {
#endif
struct zr_words {
    const char *tag;
    uint8_t rtl;
    const char *share, *choose, *send, *cancel, *sending, *sent, *failed;
    const char *jpeg_only, *untrusted, *low, *high, *lock, *pre_capture;
};
/* Unknown or missing locale returns null. The host chooses its own fallback.
   Exact catalogue tags plus the explicit aliases in zr_text.cpp are accepted. */
const struct zr_words *zr_text_for(const char *tag);
unsigned zr_text_count(void);
const struct zr_words *zr_text_at(unsigned index);
const char *zr_share_message(const struct zr_words *words, const struct zr_share *share);
#ifdef __cplusplus
}
#endif
#endif
