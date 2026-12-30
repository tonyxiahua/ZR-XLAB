/* Source-level names are stable. Only the symbols that depend on the
   controller, its request / observation or its owner pointer are versioned.
   Keep this header visible even to ISO and language-only clients. */
#ifndef ZR_XLAB_CONTROL_ABI_H
#define ZR_XLAB_CONTROL_ABI_H
#define ZR_CONTROL_API_VERSION 3
#define zr_burst_estimate zr_v3_burst_estimate
#define zr_burst_begin zr_v3_burst_begin
#define zr_burst_event zr_v3_burst_event
#define zr_burst_offer zr_v3_burst_offer
#define zr_burst_inspect zr_v3_burst_inspect
#define zr_burst_next zr_v3_burst_next
#define zr_burst_finish zr_v3_burst_finish
#define zr_burst_send_open_checked zr_v3_burst_send_open_checked
#define zr_choose_words zr_v3_choose_words
#define zr_iso_change zr_v3_iso_change
#define zr_language_follow zr_v3_language_follow
#define zr_language_read_native zr_v3_language_read_native
#define zr_language_forget zr_v3_language_forget
#define zr_language_select_native zr_v3_language_select_native
#define zr_movie_begin zr_v3_movie_begin
#define zr_movie_begin_d65 zr_v3_movie_begin_d65
#define zr_movie_bayer10_frame zr_v3_movie_bayer10_frame
#define zr_movie_bayer10_tile zr_v3_movie_bayer10_tile
#define zr_movie_estimate zr_v3_movie_estimate
#define zr_movie_frame zr_v3_movie_frame
#define zr_movie_merge zr_v3_movie_merge
#define zr_movie_merge_q16 zr_v3_movie_merge_q16
#define zr_movie_model10_frame zr_v3_movie_model10_frame
#define zr_movie_model10_tile zr_v3_movie_model10_tile
#define zr_movie_pair10_frame zr_v3_movie_pair10_frame
#define zr_movie_pair10_row zr_v3_movie_pair10_row
#define zr_movie_ready zr_v3_movie_ready
#define zr_record10_attach zr_v3_record10_attach
#define zr_record10_written zr_v3_record10_written
#define zr_record10_stop zr_v3_record10_stop
#define zr_record10_headers zr_v3_record10_headers
#define zr_movie_released zr_v3_movie_released
#define zr_movie_rows zr_v3_movie_rows
#define zr_movie_scale10_frame zr_v3_movie_scale10_frame
#define zr_movie_scale10_single zr_v3_movie_scale10_single
#define zr_movie_scale10_pair zr_v3_movie_scale10_pair
#define zr_movie_stop zr_v3_movie_stop
#define zr_movie_tile zr_v3_movie_tile
#define zr_movie_written zr_v3_movie_written
#define zr_pre_arm zr_v3_pre_arm
#define zr_pre_end zr_v3_pre_end
#define zr_pre_hold zr_v3_pre_hold
#define zr_pre_next zr_v3_pre_next
#define zr_pre_released zr_v3_pre_released
#define zr_review zr_v3_review
#define zr_send_event zr_v3_send_event
#define zr_send_open zr_v3_send_open
#define zr_send_open_checked zr_v3_send_open_checked
#define zr_send_pump zr_v3_send_pump
#define zr_send_receipt zr_v3_send_receipt
#define zr_send_released zr_v3_send_released
#endif
