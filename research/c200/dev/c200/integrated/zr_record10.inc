// Included by zr_control.cpp. No ownership transfer and no buffer writes.
namespace record10 {
constexpr bool cadence(zr_frame_rate a, zr_frame_rate b) {
    return a.numerator && a.denominator && b.numerator && b.denominator &&
           static_cast<uint64_t>(a.numerator) * b.denominator ==
           static_cast<uint64_t>(b.numerator) * a.denominator;
}
constexpr bool colour(const zr_control &c, const zr_record10_sample &v) {
    const auto &o = c.initial;
    if (v.tone == ZR_REC_LOG3G10)
        return v.gamut == ZR_REC_RWG && c.activity == ZR_RECORDING &&
               c.request.colour == ZR_KEEP_STOCK && c.route == ZR_LOG_STOCK &&
               (o.source == ZR_SIGNAL_UNKNOWN || o.source == ZR_LINEAR_RWG_Q20 ||
                o.source == ZR_LOG3G10_RGB) &&
               (o.sink == ZR_SIGNAL_UNKNOWN || o.sink == ZR_LOG3G10_RGB);
    return v.tone == ZR_REC_SLOG3 && v.gamut == ZR_REC_CINE &&
           c.request.colour == ZR_SLOG3_CINE && c.route == ZR_LOG_APPLY_CINE &&
           o.source == ZR_LINEAR_RWG_Q20 && o.sink == ZR_SLOG3_CINE_420_FULL_CENTER_BT709;
}
constexpr bool same_mode(const zr_control &c, const zr_record10 &s, const zr_record10_sample &v) {
    return c.activity == s.pipeline && s.tone == v.tone && s.format_id == v.format_id &&
           equal(s.master, v.master) && cadence(s.rate, v.rate);
}
constexpr bool observed(const zr_control &c, const zr_record10 &s,
                        const zr_record10_sample &v, zr_record10_tone intended,
                        zr_frame_rate rate, uint64_t frame) {
    const auto &o = c.initial;
    return v.boot && (!s.owner || v.boot == s.boot) && v.epoch &&
           (!s.owner || (v.epoch == s.epoch && same_mode(c, s, v)) ||
            (!frame && v.epoch > s.epoch)) && v.serial > s.serial &&
           v.generation == c.generation && v.frame == frame &&
           v.source == (frame ? ZR_REC_MAIN_ACCEPTED : ZR_REC_MAIN_CONFIG) &&
           v.format_id && v.format_id == c.request.format_id && v.format_id == o.format_id &&
           (c.request.base == ZR_BASE_KEEP || v.epoch == c.request.iso_epoch) &&
           v.path == ZR_PATH_H265_10_RECORD && o.path == v.path &&
           v.mov == 1 && v.luma_bits == 10 && v.chroma_bits == 10 &&
           even(v.master) && equal(v.master, o.master) && cadence(rate, v.rate) &&
           v.tone == intended && colour(c, v);
}
constexpr bool attach(zr_control &c, zr_record10 &s, uint64_t id, zr_record10_tone tone,
                      zr_frame_rate rate, const zr_record10_sample *v) {
    if (!recording(&c, id) || (s.owner && s.owner != &c) ||
        s.generation >= id || c.frame || c.progress.open) return false;
    if (!v || v->serial == UINT64_MAX || !observed(c, s, *v, tone, rate, 0)) {
        flush(c);
        return false;
    }
    s.owner = &c;
    s.boot = v->boot;
    s.epoch = v->epoch;
    s.serial = v->serial;
    s.generation = id;
    s.frames = 0;
    s.rate = rate;
    s.tone = tone;
    s.pipeline = c.activity;
    s.master = v->master;
    s.format_id = v->format_id;
    return true;
}
constexpr bool bound(const zr_control &c, const zr_record10 &s, uint64_t id) {
    return recording(&c, id) && s.owner == &c && s.generation == id;
}
constexpr bool written(zr_control &c, zr_record10 &s, uint64_t id,
                       uint64_t frame, const zr_record10_sample *v) {
    if (!bound(c, s, id) || !current(&c, id, frame)) return false;
    if (s.frames == UINT64_MAX || frame != s.frames + 1 || !v ||
        !observed(c, s, *v, s.tone, s.rate, frame) || !ready(&c, id, frame)) {
        flush(c);
        return false;
    }
    s.frames = frame;
    s.serial = v->serial;
    c.progress.open = 0;
    return true;
}
constexpr uint64_t stop(zr_control &c, const zr_record10 &s, uint64_t id) {
    if (!bound(c, s, id)) return 0;
    const bool complete = !c.progress.open && c.frame == s.frames;
    flush(c);
    return complete ? s.frames : 0;
}
inline bool separate(const zr_control *c, const zr_record10 *s, const zr_record10_sample *v) {
    return v ? disjoint<3>({region(c, 1), region(s, 1), region(v, 1)})
             : disjoint<2>({region(c, 1), region(s, 1)});
}
} // namespace record10
