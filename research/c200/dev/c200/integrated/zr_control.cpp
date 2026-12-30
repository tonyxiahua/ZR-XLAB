#include "zr_control.h"
#include "zr_scale10.h"
#include "zr_cine.h"
#include "zr_native_menu.h"
#include "zr_record10.h"

namespace {
#include "zr_control_storage.inc"
#include "zr_cine.inc"
constexpr bool recording(const zr_control *c, uint64_t id) {
    return owns(c, ZR_RECORDING, id) || owns(c, ZR_RECORDING_D65, id);
}
constexpr uint8_t paired_input = 3;
constexpr uint8_t scaled_input = 4;
constexpr bool current(const zr_control *c, uint64_t id, uint64_t frame) {
    return recording(c, id) && c->progress.open && frame && c->frame == frame;
}
constexpr bool equal(zr_size a, zr_size b) {
    return a.w == b.w && a.h == b.h;
}
constexpr bool even(zr_size a) {
    return a.w && a.h && !(a.w & 1U) && !(a.h & 1U);
}
constexpr bool inside(zr_size inner, zr_size outer) {
    return inner.w && inner.h && inner.w <= outer.w && inner.h <= outer.h;
}
#include "zr_iso_policy.inc"
constexpr bool iso_format(const zr_video_request &r, const zr_observed &o) {
    if (r.base == ZR_BASE_KEEP) return true;
    const auto &m = o.iso.mode;
    return (r.base == ZR_BASE_LOW || r.base == ZR_BASE_HIGH) &&
           r.iso_epoch && r.iso_epoch == m.epoch && r.format_id == m.format_id &&
           ((o.path == ZR_PATH_RAW && m.codec == ZR_ISO_R3D_NE) ||
            (o.path == ZR_PATH_H265_10_RECORD && m.codec == ZR_ISO_HEVC10));
}
constexpr bool newer(const zr_control &c, const zr_video_request &r, const zr_observed &o) {
    return r.base == ZR_BASE_KEEP || o.iso.serial > c.last_iso_serial;
}
constexpr bool compatible(const zr_video_request &r, const zr_observed &o) {
    if (!r.format_id || r.format_id != o.format_id ||
        r.full_height > 1 || r.dual_readout > 1 ||
        (r.gain_output != ZR_GAIN_CODES &&
         (r.gain_output != ZR_GAIN_Q16 || !r.dual_readout || o.isp_accepts_gain_q16 != 1)) ||
        !inside(o.sampled, o.full_active) || !inside(o.master, o.sampled) ||
        (o.path != ZR_PATH_RAW && o.path != ZR_PATH_H265_10_RECORD && o.path != ZR_PATH_OTHER))
        return false;
    if (r.full_height && (!equal(o.full_active, o.sampled) || !equal(o.full_active, o.master)))
        return false;
    if (r.dual_readout && (o.simultaneous_taps != 1 || !even(o.sampled)))
        return false;
    if (r.colour == ZR_KEEP_STOCK) return true;
    return r.colour == ZR_SLOG3_CINE && o.path == ZR_PATH_H265_10_RECORD &&
           o.source == ZR_LINEAR_RWG_Q20 && o.sink == ZR_SLOG3_CINE_420_FULL_CENTER_BT709 &&
           even(o.master);
}
constexpr bool stable(const zr_video_request &r, const zr_observed &a, const zr_observed &b) {
    return a.format_id == b.format_id && a.path == b.path && a.source == b.source &&
           a.sink == b.sink && equal(a.full_active, b.full_active) &&
           equal(a.sampled, b.sampled) && equal(a.master, b.master) &&
           (!r.dual_readout || a.simultaneous_taps == b.simultaneous_taps) &&
           (r.gain_output != ZR_GAIN_Q16 || a.isp_accepts_gain_q16 == b.isp_accepts_gain_q16) &&
           (r.base == ZR_BASE_KEEP ||
            (a.iso.supported.low == b.iso.supported.low && a.iso.supported.high == b.iso.supported.high &&
             a.iso.observed_base == b.iso.observed_base && a.iso.lock == b.iso.lock &&
             a.iso.mode.epoch == b.iso.mode.epoch && a.iso.mode.codec == b.iso.mode.codec));
}
constexpr bool observed_mode(const zr_video_request &r, const zr_observed &o, zr_iso_phase phase) {
    return compatible(r, o) && iso_format(r, o) &&
           (r.base == ZR_BASE_KEEP || iso_policy::locked(r.base, o.iso, phase));
}
zr_log_route admit(const zr_video_request &r, const zr_observed &o, zr_iso_phase phase) {
    if (!observed_mode(r, o, phase)) return ZR_LOG_REJECT;
    if (r.full_height && (zr_gate_compare(o.sampled, o.full_active) != ZR_GATE_EXACT_RASTER ||
                          zr_gate_compare(o.master, o.full_active) != ZR_GATE_EXACT_RASTER))
        return ZR_LOG_REJECT;
    return zr_log_select(r.colour, o.path, o.source, o.sink);
}
constexpr bool merged(const zr_control &c) {
    return !c.request.dual_readout || c.progress.merged_planes == 2U * c.initial.sampled.h;
}
constexpr bool ready(const zr_control *c, uint64_t id, uint64_t frame) {
    return current(c, id, frame) && merged(*c) && !c->progress.colour_column &&
           (c->route == ZR_LOG_STOCK || (c->route == ZR_LOG_APPLY_CINE &&
                                         c->progress.colour_rows == c->initial.master.h));
}
constexpr bool in_order(const zr_frame_progress &p, zr_size raster, const zr_readout &a) {
    const unsigned i = p.merged_planes;
    if (a.row >= raster.h || a.row != i / 2 || a.column != i % 2 ||
        a.samples != raster.w / 2U || a.site < ZR_SITE_R || a.site > ZR_SITE_B)
        return false;
    // Keep the first integration ID and Bayer phase until the next frame.
    // A recycled ID from the previous frame cannot start a new exposure.
    if (!i) return a.integration && a.integration != p.integration &&
                   (!p.integration || a.site == p.first_site);
    // The four ordinary Bayer orders are horizontal/vertical flips of RGGB.
    const unsigned expected = (static_cast<unsigned>(p.first_site) - 1U) ^ (i & 3U);
    return p.integration == a.integration && p.exposure_ns == a.exposure_ns &&
           static_cast<unsigned>(a.site) == expected + 1U;
}
constexpr bool room(const zr_rows &d, unsigned width) {
    return width && !(width & 1U) && d.input_count >= width * 2 &&
           d.y_count >= width * 2 && d.cb_count >= width / 2 && d.cr_count >= width / 2;
}
constexpr bool separate(const span (&buffers)[4]) { return disjoint(buffers); }
bool encode(const zr_control &c, const zr_rows &d, unsigned w) {
    const auto &o = c.initial;
    const auto block = cine::recorder(c);
    if (!room(d, w) || !separate({region(d.input, w * 2), region(d.y, w * 2),
                                  region(d.cb, w / 2), region(d.cr, w / 2)}))
        return false;
    for (unsigned x = 0; x < w; x += 2) {
        const zr_linear_quad q{{d.input[x], d.input[x + 1], d.input[w + x], d.input[w + x + 1]}};
        zr_log_420 result{};
        if (block(ZR_SLOG3_CINE, o.path, o.source, o.sink, &q, &result) != ZR_LOG_APPLY_CINE)
            return false;
        d.y[x] = result.y[0];
        d.y[x + 1] = result.y[1];
        d.y[w + x] = result.y[2];
        d.y[w + x + 1] = result.y[3];
        d.cb[x / 2] = result.cb;
        d.cr[x / 2] = result.cr;
    }
    return true;
}
constexpr void flush(zr_control &c) {
    c.progress.open = 0;
    c.activity = ZR_FLUSHING;
}
constexpr void drained(zr_control &c) {
    if (!c.outstanding_lease && c.raw.state == ZR_BURST_IDLE && !c.raw.count)
        c.activity = ZR_READY;
}
// A draft preview or a mode change invalidates a previous menu choice, even
// when the new labels happen to use the same translation as the old labels.
constexpr void forget_view(zr_control &c) {
    if (c.generation != UINT64_MAX) ++c.generation;
}
constexpr bool preview_allowed(zr_control &c) {
    if (c.activity != ZR_READY && c.activity != ZR_PLAYBACK) return false;
    forget_view(c);
    return true;
}
constexpr bool review(zr_control &c, int enter) {
    if (enter == 1 && c.activity == ZR_READY) c.activity = ZR_PLAYBACK;
    else if (!enter && c.activity == ZR_PLAYBACK) c.activity = ZR_READY;
    else return false;
    forget_view(c);
    return true;
}
constexpr bool admit_plane(const zr_control *c, uint64_t id, const zr_readout &lo,
                           zr_gain_output expected) {
    return current(c, id, lo.frame) && c->progress.model10 != paired_input &&
           c->progress.model10 != scaled_input &&
           c->request.dual_readout == 1 &&
           c->request.gain_output == expected &&
           in_order(c->progress, c->initial.sampled, lo);
}
constexpr bool discard_language(zr_control &c) {
    if (!preview_allowed(c)) return false;
    c.words = nullptr;
    return true;
}
constexpr void accept_plane(zr_frame_progress &p, const zr_readout &lo) {
    if (!p.merged_planes) {
        p.integration = lo.integration;
        p.exposure_ns = lo.exposure_ns;
        p.first_site = lo.site;
    }
    ++p.merged_planes;
}
template <typename Word, typename Merge>
int merge_next(zr_control *c, uint64_t id, const zr_gain_calibration *cal, const zr_readout *lo,
               const zr_readout *hi, Word *out, uint32_t capacity, zr_gain_counts *counts,
               Merge merge) {
    constexpr auto expected = sizeof(Word) == 4 ? ZR_GAIN_Q16 : ZR_GAIN_CODES;
    if (!lo || !hi || !admit_plane(c, id, *lo, expected)) return 0;
    const auto size = lo->samples;
    // Output and counts must not overwrite the current session. All data
    // and descriptor ranges are checked by the merger before it writes.
    if (!disjoint({region(c, 1), region(out, size), region(counts, 1)}) ||
        !merge(cal, lo, hi, out, capacity, counts)) return 0;
    accept_plane(c->progress, *lo);
    return 1;
}
#include "zr_stream.inc"
#include "zr_model10.inc"
#include "zr_bayer.inc"
#include "zr_gain_math.inc"
#include "zr_pair10.inc"
#include "zr_scale10.inc"
#include "zr_bayer_contract.inc"
#include "zr_pair10_contract.inc"
#include "zr_scale10_contract.inc"
#include "zr_model10_contract.inc"
#include "zr_contract.inc"
#include "zr_record10.inc"
#include "zr_record10_contract.inc"
} // namespace

extern "C" int zr_choose_words(zr_control *c, const char *tag) {
    if (!c || !preview_allowed(*c)) return 0;
    c->words = zr_text_for(tag);
    return c->words != nullptr;
}
extern "C" int zr_language_forget(zr_control *c) {
    return c && discard_language(*c);
}
extern "C" int zr_review(zr_control *c, int enter) {
    return c && review(*c, enter);
}
extern "C" int zr_movie_estimate(const zr_video_request *r, const zr_observed *o,
                                  zr_frame_rate rate, uint16_t width, zr_movie_footprint *out) {
    return r && o && out && admit(*r, *o, ZR_ISO_STANDBY) != ZR_LOG_REJECT &&
           footprint(*r, *o, rate, width, *out);
}
extern "C" uint64_t zr_movie_begin(zr_control *c, const zr_video_request *r, const zr_observed *o) {
    if (!available(c, ZR_READY) || !r || !o || !newer(*c, *r, *o)) return 0;
    const auto route = admit(*r, *o, ZR_ISO_STANDBY);
    if (r->base != ZR_BASE_KEEP) c->last_iso_serial = o->iso.serial;
    if (route == ZR_LOG_REJECT) return 0;
    c->request = *r;
    c->initial = *o;
    c->route = route;
    c->activity = ZR_RECORDING;
    c->frame = 0;
    c->progress.integration = 0;
    c->progress.open = 0;
    return ++c->generation;
}
extern "C" uint64_t zr_movie_begin_d65(zr_control *c, const zr_video_request *r,
                                          const zr_observed *o, zr_cine_input in) {
    return cine::begin(c, r, o, in, zr_movie_begin);
}
extern "C" int zr_movie_frame(zr_control *c, uint64_t id, uint64_t frame, const zr_observed *o) {
    if (!recording(c, id) || frame <= c->frame || c->progress.open) return 0;
    const bool fresh = o && newer(*c, c->request, *o);
    if (fresh && c->request.base != ZR_BASE_KEEP) c->last_iso_serial = o->iso.serial;
    if (!fresh || !stable(c->request, c->initial, *o) ||
        admit(c->request, *o, ZR_ISO_ROLLING) != c->route) {
        flush(*c);
        return 0;
    }
    c->frame = frame;
    c->progress.merged_planes = 0;
    c->progress.colour_rows = 0;
    c->progress.colour_column = 0;
    c->progress.model10 = 0;
    c->progress.open = 1;
    return 1;
}
extern "C" int zr_movie_merge(zr_control *c, uint64_t id, const zr_gain_calibration *cal,
                               const zr_readout *lo, const zr_readout *hi, uint16_t *out,
                               uint32_t capacity, zr_gain_counts *counts) {
    return merge_next(c, id, cal, lo, hi, out, capacity, counts, zr_merge_readouts);
}
extern "C" int zr_movie_merge_q16(zr_control *c, uint64_t id, const zr_gain_calibration *cal,
                                   const zr_readout *lo, const zr_readout *hi, uint32_t *out,
                                   uint32_t capacity, zr_gain_counts *counts) {
    return merge_next(c, id, cal, lo, hi, out, capacity, counts, zr_merge_readouts_q16);
}
extern "C" zr_log_route zr_movie_rows(zr_control *c, uint64_t id, uint64_t frame,
                                      const zr_rows *data) {
    if (!current(c, id, frame) || !merged(*c)) return ZR_LOG_REJECT;
    if (c->route == ZR_LOG_STOCK) return ZR_LOG_STOCK;
    if (!data) return ZR_LOG_REJECT;
    return emit_tile(*c, *data, {data->first_row, 0, c->initial.master.w});
}
extern "C" zr_log_route zr_movie_tile(zr_control *c, uint64_t id, uint64_t frame,
                                       const zr_tile *tile) {
    if (!current(c, id, frame)) return ZR_LOG_REJECT;
    if (c->route == ZR_LOG_STOCK) return merged(*c) ? ZR_LOG_STOCK : ZR_LOG_REJECT;
    if (!tile) return ZR_LOG_REJECT;
    return emit_tile(*c, tile->data, {tile->data.first_row, tile->column, tile->width});
}
extern "C" int zr_model10_size(zr_size active, uint16_t pitch, uint16_t rows, zr_model10_sizes *out) {
    return out && model10_size(active, pitch, rows, *out);
}
extern "C" int zr_movie_model10_frame(zr_control *c, uint64_t id, uint64_t frame,
                                       const zr_observed *o, zr_model10_surface dst,
                                       zr_model10_writer *writer) {
    if (!recording(c, id) || !writer || c->route != ZR_LOG_APPLY_CINE) return 0;
    zr_model10_sizes sizes{};
    const auto size = c->initial.master;
    if (!model10_storage(size, dst, sizes) ||
        !separate({region(c, 1), region(writer, 1), region(dst.y, sizes.y_bytes),
                   region(dst.uv, sizes.uv_bytes)}) || !zr_movie_frame(c, id, frame, o)) return 0;
    c->progress.model10 = 1;
    writer->owner = c;
    writer->generation = id;
    writer->frame = frame;
    writer->dst = dst;
    writer->next = 0;
    writer->carry[0] = writer->carry[1] = writer->carry[2] = 0;
    clear_padding(dst, size, sizes);
    return 1;
}
extern "C" int zr_movie_model10_tile(zr_model10_writer *writer, uint64_t id, uint64_t frame,
                                      zr_linear_tile tile) {
    return writer && model10_order(*writer, id, frame, tile) && write_model10(*writer, tile);
}
extern "C" int zr_movie_bayer10_frame(zr_control *c, zr_bayer_key k, const zr_observed *o,
                                       zr_model10_surface dst, const zr_bayer_calibration *p,
                                       zr_bayer10_writer *w) {
    if (!c || !o || !w || !p || !bayer::can_start(*c, *p, k)) return 0;
    zr_model10_sizes s{};
    if (!model10_storage(c->initial.master, dst, s) ||
        !disjoint<6>({region(c, 1), region(w, 1), region(p, 1), region(o, 1),
                      region(dst.y, s.y_bytes), region(dst.uv, s.uv_bytes)}) ||
        !zr_movie_model10_frame(c, k.generation, k.frame, o, dst, &w->packed)) return 0;
    bayer::bind(*w, *p, k);
    return 1;
}
extern "C" int zr_movie_bayer10_tile(zr_bayer10_writer *w, uint64_t id, uint64_t frame,
                                      const zr_bayer_block *b) {
    return w && b && bayer::order(*w, id, frame, *b) && bayer::buffers(*w, *b) &&
           bayer::develop(*w, *b) &&
           write_model10_pixels(w->packed, bayer::tile(*w, *b), cine::recorder(*w->packed.owner));
}
extern "C" int zr_movie_pair10_frame(zr_control *c, zr_bayer_key k, const zr_observed *o,
                                      zr_model10_surface dst, const zr_pair10_profile *p,
                                      int32_t *scratch, uint32_t words, zr_pair10_writer *w) {
    if (!c || !o || !p || !w || !pair10::profile_ok(*c, k, *p, words) ||
        !disjoint<7>({region(c, 1), region(o, 1), region(p, 1), region(w, 1),
                      region(scratch, words), region(dst.y, dst.y_bytes), region(dst.uv, dst.uv_bytes)}) ||
        !zr_movie_model10_frame(c, k.generation, k.frame, o, dst, &w->sensor.packed)) return 0;
    pair10::bind(*w, *p, k, scratch, words);
    return 1;
}
extern "C" int zr_movie_pair10_row(zr_pair10_writer *w, const zr_pair10_line *line) {
    return w && line && pair10::accepts(*w, *line) && pair10::buffers(*w, *line) &&
           pair10::consume(*w, *line, cine::recorder(*w->sensor.packed.owner));
}
extern "C" int zr_movie_scale10_frame(zr_control *c, zr_bayer_key k, const zr_observed *o,
                                       zr_model10_surface dst, const zr_pair10_profile *p,
                                       zr_scale10_memory mem, zr_scale10_writer *w) {
    if (!c || !o || !p || !w || !scale10::usable(*c, *p, k, mem) ||
        !disjoint<8>({region(c, 1), region(o, 1), region(p, 1), region(w, 1),
                      region(mem.rows, mem.words), region(mem.columns, mem.count),
                      region(dst.y, dst.y_bytes), region(dst.uv, dst.uv_bytes)}) ||
        !zr_movie_model10_frame(c, k.generation, k.frame, o, dst, &w->input.sensor.packed))
        return 0;
    scale10::bind(*w, *p, k, mem);
    return 1;
}
extern "C" int zr_movie_scale10_single(zr_scale10_writer *w, const zr_bayer_line *line) {
    if (!w || !line || !scale10::accepts(*w, *line)) return 0;
    const unsigned width = w->input.sensor.profile.storage.w;
    return scale10::buffers<3>(*w, {region(line, 1), region(line->even.data, (width + 1U) / 2U),
                                    region(line->odd.data, width / 2U)}) &&
           scale10::consume(*w, *line, cine::recorder(*w->input.sensor.packed.owner));
}
extern "C" int zr_movie_scale10_pair(zr_scale10_writer *w, const zr_pair10_line *line) {
    if (!w || !line || !scale10::accepts(*w, *line)) return 0;
    const unsigned n = w->input.sensor.profile.raster.w / 2U;
    return scale10::buffers<5>(*w, {region(line, 1), region(line->low[0].pixels, n),
                                    region(line->high[0].pixels, n), region(line->low[1].pixels, n),
                                    region(line->high[1].pixels, n)}) &&
           scale10::consume(*w, *line, cine::recorder(*w->input.sensor.packed.owner));
}
extern "C" int zr_record10_attach(zr_control *c, zr_record10 *s, uint64_t id,
                                    zr_record10_tone intended, zr_frame_rate rate,
                                    const zr_record10_sample *v) {
    if (!record10::separate(c, s, v)) return 0;
    return record10::attach(*c, *s, id, intended, rate, v);
}
extern "C" int zr_record10_written(zr_control *c, zr_record10 *s, uint64_t id,
                                     uint64_t frame, const zr_record10_sample *v) {
    if (!record10::separate(c, s, v)) return 0;
    return record10::written(*c, *s, id, frame, v);
}
extern "C" uint64_t zr_record10_stop(zr_control *c, const zr_record10 *s, uint64_t id) {
    if (!record10::separate(c, s, nullptr)) return 0;
    return record10::stop(*c, *s, id);
}
extern "C" int zr_movie_ready(const zr_control *c, uint64_t id, uint64_t frame) {
    return ready(c, id, frame);
}
extern "C" int zr_movie_written(zr_control *c, uint64_t id, uint64_t frame, int accepted) {
    if (!current(c, id, frame)) return 0;
    if (accepted != 1 || !ready(c, id, frame)) {
        flush(*c);
        return 0;
    }
    c->progress.open = 0;
    return 1;
}
extern "C" int zr_movie_stop(zr_control *c, uint64_t id) {
    if (!recording(c, id)) return 0;
    flush(*c);
    return 1;
}
extern "C" int zr_movie_released(zr_control *c, uint64_t id) {
    if (!owns(c, ZR_FLUSHING, id)) return 0;
    c->route = ZR_LOG_REJECT;
    c->activity = ZR_READY;
    return 1;
}
extern "C" uint64_t zr_pre_arm(zr_control *c, unsigned fps, unsigned ms, unsigned slots) {
    if (!available(c, ZR_READY) || !zr_preroll_arm(&c->raw, fps, ms, slots)) return 0;
    c->last_lease = 0;
    c->activity = ZR_PREROLL;
    return ++c->generation;
}
extern "C" zr_hold_status zr_pre_hold(zr_control *c, uint64_t id, zr_lease f, uint32_t *evicted) {
    if (!owns(c, ZR_PREROLL, id) || c->outstanding_lease || f.id <= c->last_lease) return ZR_HOLD_REJECT;
    const auto result = zr_preroll_hold(&c->raw, f, evicted);
    if (result != ZR_HOLD_REJECT) c->last_lease = f.id;
    if (result == ZR_HOLD_REPLACED) c->outstanding_lease = *evicted;
    return result;
}
extern "C" int zr_pre_end(zr_control *c, uint64_t id, zr_pre_action action, uint64_t trigger) {
    if (!owns(c, ZR_PREROLL, id)) return 0;
    if (action == ZR_PRE_DISCARD) zr_preroll_cancel(&c->raw);
    else if (action != ZR_PRE_SAVE || !zr_preroll_trigger(&c->raw, trigger)) return 0;
    drained(*c);
    return 1;
}
extern "C" zr_take_status zr_pre_next(zr_control *c, uint64_t id, zr_lease *out) {
    if (!owns(c, ZR_PREROLL, id) || c->outstanding_lease) return ZR_TAKE_NONE;
    const auto result = zr_preroll_take(&c->raw, out);
    if (result != ZR_TAKE_NONE) c->outstanding_lease = out->id;
    return result;
}
extern "C" int zr_pre_released(zr_control *c, uint64_t id, uint32_t lease) {
    if (!owns(c, ZR_PREROLL, id) || !lease || c->outstanding_lease != lease) return 0;
    c->outstanding_lease = 0;
    drained(*c);
    return 1;
}
