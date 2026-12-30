/* Link check only. Compile against one selected include directory.
   Keep this table out of the library. Never call through these pointers. */
#include <zr_iso.h>
#include <zr_language.h>
#include <zr_control.h>
#ifdef zr_movie_bayer10_frame
#include <zr_bayer.h>
#endif
#ifdef zr_movie_pair10_frame
#include <zr_pair10.h>
#endif
#ifdef zr_movie_scale10_frame
#include <zr_scale10.h>
#endif
#ifdef zr_burst_begin
#include <zr_burst.h>
#endif
#ifdef zr_movie_begin_d65
#include <zr_cine.h>
#endif
#ifdef zr_language_read_native
#include <zr_native_menu.h>
#endif
#ifdef zr_language_read_names
#include <zr_language_names.h>
#endif
#ifdef zr_record10_attach
#include <zr_record10.h>
#endif
#ifdef zr_record10_headers
#include <zr_sequence10.h>
#endif
#if ZR_CONTROL_API_VERSION != 2 && ZR_CONTROL_API_VERSION != 3
#error "Review the public layout and symbol list"
#endif
typedef void (*zr_link_ref)(void);
const zr_link_ref zr_controller_refs[] = {
#ifdef zr_record10_headers
    (zr_link_ref)zr_record10_headers,
#endif
#ifdef zr_record10_attach
    (zr_link_ref)zr_record10_attach,
    (zr_link_ref)zr_record10_written,
    (zr_link_ref)zr_record10_stop,
#endif
#ifdef zr_language_read_native
    (zr_link_ref)zr_language_read_native,
    (zr_link_ref)zr_language_forget,
#endif
#ifdef zr_language_read_names
    (zr_link_ref)zr_language_read_names,
#endif
#ifdef zr_movie_begin_d65
    (zr_link_ref)zr_movie_begin_d65,
#endif
#ifdef zr_burst_begin
    (zr_link_ref)zr_burst_estimate,
    (zr_link_ref)zr_burst_begin,
    (zr_link_ref)zr_burst_event,
    (zr_link_ref)zr_burst_offer,
    (zr_link_ref)zr_burst_inspect,
    (zr_link_ref)zr_burst_next,
    (zr_link_ref)zr_burst_finish,
    (zr_link_ref)zr_burst_send_open_checked,
#endif
    (zr_link_ref)zr_choose_words,
    (zr_link_ref)zr_iso_change,
    (zr_link_ref)zr_language_follow,
#ifdef zr_language_select_native
    (zr_link_ref)zr_language_select_native,
#endif
    (zr_link_ref)zr_movie_begin,
#ifdef zr_movie_bayer10_frame
    (zr_link_ref)zr_movie_bayer10_frame,
    (zr_link_ref)zr_movie_bayer10_tile,
#endif
    (zr_link_ref)zr_movie_estimate,
    (zr_link_ref)zr_movie_frame,
    (zr_link_ref)zr_movie_merge,
#if ZR_CONTROL_API_VERSION == 3
    (zr_link_ref)zr_movie_merge_q16,
#endif
    (zr_link_ref)zr_movie_model10_frame,
    (zr_link_ref)zr_movie_model10_tile,
#ifdef zr_movie_pair10_frame
    (zr_link_ref)zr_movie_pair10_frame,
    (zr_link_ref)zr_movie_pair10_row,
#endif
    (zr_link_ref)zr_movie_ready,
    (zr_link_ref)zr_movie_released,
    (zr_link_ref)zr_movie_rows,
#ifdef zr_movie_scale10_frame
    (zr_link_ref)zr_movie_scale10_frame,
    (zr_link_ref)zr_movie_scale10_single,
    (zr_link_ref)zr_movie_scale10_pair,
#endif
    (zr_link_ref)zr_movie_stop,
    (zr_link_ref)zr_movie_tile,
    (zr_link_ref)zr_movie_written,
    (zr_link_ref)zr_pre_arm,
    (zr_link_ref)zr_pre_end,
    (zr_link_ref)zr_pre_hold,
    (zr_link_ref)zr_pre_next,
    (zr_link_ref)zr_pre_released,
    (zr_link_ref)zr_review,
    (zr_link_ref)zr_send_event,
    (zr_link_ref)zr_send_open,
    (zr_link_ref)zr_send_pump,
#ifdef zr_send_open_checked
    (zr_link_ref)zr_send_open_checked,
    (zr_link_ref)zr_send_receipt,
    (zr_link_ref)zr_send_released,
#endif
};
