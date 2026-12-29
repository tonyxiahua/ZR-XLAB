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

/* Present labels only after the camera adapter reads an active locale.
   Labels never imply availability, calibration or activation of a feature.
   Keep protocol names and ratios in their own left-to-right text run. */
enum zr_video_label {
    ZR_LABEL_COLOUR, ZR_LABEL_CAMERA, ZR_LABEL_AREA, ZR_LABEL_FULL_HEIGHT,
    ZR_LABEL_BASE_ISO, ZR_LABEL_DUAL_GAIN, ZR_LABEL_ONE_EXPOSURE, ZR_LABEL_UNAVAILABLE,
    ZR_LABEL_SLOG3_CINE, ZR_LABEL_LOG3G10, ZR_LABEL_OPEN_GATE
};
struct zr_caption {
    const char *text;
    uint8_t rtl;
};
/* Pass a catalogue pointer returned by this library. On failure text is NULL. */
struct zr_caption zr_video_caption(const struct zr_words *words, enum zr_video_label label);
#ifdef __cplusplus
}
#endif
#endif
