// Artificial recorder observations, never a device capability declaration.
namespace record10_checks {
using record10::attach;
using record10::written;
using record10::stop;

constexpr zr_frame_rate rate{24000, 1001};
constexpr zr_control running(unsigned variant) {
    zr_control c{};
    c.activity = variant == 2 ? ZR_RECORDING_D65 : ZR_RECORDING;
    c.generation = 6;
    c.route = variant ? ZR_LOG_APPLY_CINE : ZR_LOG_STOCK;
    c.request = {variant ? ZR_SLOG3_CINE : ZR_KEEP_STOCK, ZR_BASE_KEEP, 0, 0, 12, 0, ZR_GAIN_CODES};
    auto &o = c.initial;
    o.format_id = 12;
    o.path = ZR_PATH_H265_10_RECORD;
    o.full_active = {6048, 4032};
    o.sampled = {6048, 3402};
    o.master = {3840, 2160};
    if (variant) {
        o.source = ZR_LINEAR_RWG_Q20;
        o.sink = ZR_SLOG3_CINE_420_FULL_CENTER_BT709;
    }
    return c;
}
constexpr zr_record10_sample sample(unsigned variant, uint64_t frame) {
    return {3, 5, 10 + frame, 6, frame, 12,
            frame ? ZR_REC_MAIN_ACCEPTED : ZR_REC_MAIN_CONFIG,
            ZR_PATH_H265_10_RECORD, variant ? ZR_REC_SLOG3 : ZR_REC_LOG3G10,
            variant ? ZR_REC_CINE : ZR_REC_RWG, {3840, 2160}, {48000, 2002}, 1, 10, 10};
}
constexpr void open(zr_control &c, uint64_t frame) {
    c.frame = frame;
    c.progress.open = 1;
    c.progress.colour_rows = c.route == ZR_LOG_STOCK ? 0U : c.initial.master.h;
}
constexpr bool takes() {
    for (unsigned variant = 0; variant < 3; ++variant) {
        auto c = running(variant);
        zr_record10 s{};
        auto live = sample(variant, 0);
        if (!compatible(c.request, c.initial) || !attach(c, s, 6, live.tone, rate, &live) ||
            s.frames || s.serial != live.serial || s.owner != &c || s.boot != live.boot ||
            s.epoch != live.epoch || s.generation != 6 || s.tone != live.tone ||
            s.rate.numerator != rate.numerator || s.rate.denominator != rate.denominator ||
            attach(c, s, 6, live.tone, rate, &live) ||
            written(c, s, 6, 1, &live)) return false;
        for (unsigned frame = 1; frame <= 3; ++frame) {
            open(c, frame);
            auto v = sample(variant, frame);
            if (written(c, s, 5, frame, &v) || written(c, s, 6, frame + 1, &v) ||
                !c.progress.open || stop(c, s, 5) || !written(c, s, 6, frame, &v) ||
                c.progress.open || s.frames != frame || s.serial != v.serial ||
                written(c, s, 6, frame, &v)) return false;
        }
        if (stop(c, s, 6) != 3 || c.activity != ZR_FLUSHING || stop(c, s, 6)) return false;
    }
    return true;
}
static_assert(takes());

constexpr bool bad_samples() {
    for (unsigned variant = 0; variant < 3; ++variant) {
        for (unsigned phase = 0; phase <= 1; ++phase) {
            for (unsigned reason = 0; reason < 25; ++reason) {
                auto c = running(variant);
                zr_record10 s{};
                auto init = sample(variant, 0);
                auto v = sample(variant, phase);
                auto *provided = &v;
                if (phase) {
                    if (!attach(c, s, 6, init.tone, rate, &init)) return false;
                    open(c, 1);
                }
                switch (reason) {
                case 0: v.boot = 0; break;
                case 1: v.epoch = 0; break;
                case 2: v.serial = phase ? init.serial : 0; break;
                case 3: ++v.generation; break;
                case 4: ++v.frame; break;
                case 5: v.source = ZR_REC_MENU; break;
                case 6: v.source = ZR_REC_MONITOR; break;
                case 7: v.source = ZR_REC_PROXY; break;
                case 8: v.source = phase ? ZR_REC_MAIN_CONFIG : ZR_REC_MAIN_ACCEPTED; break;
                case 9: ++v.format_id; break;
                case 10: v.path = ZR_PATH_HDMI; break;
                case 11: v.path = ZR_PATH_RAW; break;
                case 12: v.mov = 0; break;
                case 13: v.mov = 2; break;
                case 14: v.luma_bits = 8; break;
                case 15: v.chroma_bits = 8; break;
                case 16: v.master.h -= 2; break;
                case 17: v.master.w -= 2; break;
                case 18: v.rate = {24, 1}; break;
                case 19: v.rate = {0, 0}; break;
                case 20: v.tone = ZR_REC_TONE_UNKNOWN; break;
                case 21: v.gamut = variant ? ZR_REC_RWG : ZR_REC_CINE; break;
                case 22: v.tone = variant ? ZR_REC_LOG3G10 : ZR_REC_SLOG3; break;
                case 23: v.gamut = ZR_REC_GAMUT_UNKNOWN; break;
                default: provided = nullptr; break;
                }
                if (phase ? written(c, s, 6, 1, provided) :
                            attach(c, s, 6, init.tone, rate, provided)) return false;
                if (c.activity != ZR_FLUSHING || c.progress.open || s.frames ||
                    s.serial != (phase ? init.serial : 0) || stop(c, s, 6)) return false;
            }
        }
    }
    return true;
}
static_assert(bad_samples());

constexpr bool conflict() {
    for (unsigned variant = 0; variant < 3; ++variant) {
        for (unsigned reason = 0; reason < 14; ++reason) {
            auto c = running(variant);
            zr_record10 s{};
            auto init = sample(variant, 0);
            auto requested = init.tone;
            switch (reason) {
            case 0: c.request.colour = variant ? ZR_KEEP_STOCK : ZR_SLOG3_CINE; break;
            case 1: c.route = variant ? ZR_LOG_STOCK : ZR_LOG_APPLY_CINE; break;
            case 2: c.initial.source = variant ? ZR_LOG3G10_RGB : ZR_SLOG3_CINE_RGB10_FULL; break;
            case 3: c.initial.sink = variant ? ZR_LOG3G10_RGB : ZR_SLOG3_CINE_420_FULL_CENTER_BT709; break;
            case 4: c.initial.path = ZR_PATH_OTHER; break;
            case 5: ++c.initial.format_id; break;
            case 6: ++c.request.format_id; break;
            case 7: c.initial.master.w = init.master.w = 1; break;
            case 8: init.serial = UINT64_MAX; break;
            case 9: requested = variant ? ZR_REC_LOG3G10 : ZR_REC_SLOG3; break;
            case 10: c.request.base = ZR_BASE_LOW; c.request.iso_epoch = init.epoch + 1; break;
            case 11: c.request.format_id = c.initial.format_id = init.format_id = 0; break;
            case 12: requested = init.tone = ZR_REC_OTHER_TONE; break;
            default:
                if (variant) c.initial.sink = ZR_SLOG3_CINE_RGB10_FULL;
                else c.activity = ZR_RECORDING_D65;
                break;
            }
            if (attach(c, s, 6, requested, rate, &init) || c.activity != ZR_FLUSHING || s.owner)
                return false;
        }
    }
    return true;
}
static_assert(conflict());

constexpr bool loss() {
    for (unsigned reason = 0; reason < 9; ++reason) {
        auto c = running(1);
        zr_record10 s{};
        auto init = sample(1, 0);
        if (!attach(c, s, 6, ZR_REC_SLOG3, rate, &init)) return false;
        auto first = sample(1, 1);
        open(c, 1);
        if (!written(c, s, 6, 1, &first)) return false;
        auto next = sample(1, reason == 0 ? 3 : 2);
        open(c, next.frame);
        switch (reason) {
        case 0: break; // Missing ordinal 2.
        case 1: ++next.boot; break;
        case 2: ++next.epoch; break;
        case 3: next.serial = first.serial; break;
        case 4: c.progress.colour_rows -= 2; break;
        case 5: c.progress.colour_column = 4; break;
        case 6: c.request.dual_readout = 1; c.progress.merged_planes = 1; break;
        case 7: next.tone = ZR_REC_LOG3G10; next.gamut = ZR_REC_RWG; break;
        default: next.master = {1920, 1080}; break;
        }
        if (written(c, s, 6, next.frame, &next) || c.activity != ZR_FLUSHING ||
            c.progress.open || s.frames != 1 || s.serial != first.serial || stop(c, s, 6))
            return false;
    }
    return true;
}
static_assert(loss());

constexpr bool close_cases() {
    for (unsigned reason = 0; reason < 3; ++reason) {
        auto c = running(0);
        zr_record10 s{};
        auto init = sample(0, 0);
        if (!attach(c, s, 6, ZR_REC_LOG3G10, rate, &init)) return false;
        if (reason) {
            open(c, 1);
            auto ack = sample(0, 1);
            if (!written(c, s, 6, 1, &ack)) return false;
            open(c, 2);
            if (reason == 2) c.progress.open = 0; // A write outside this protocol.
        }
        if (stop(c, s, 6) || c.activity != ZR_FLUSHING || c.progress.open) return false;
    }
    return true;
}
static_assert(close_cases());

constexpr bool next_take() {
    for (unsigned reason = 0; reason < 4; ++reason) {
        auto c = running(0);
        auto other = running(0);
        auto init = sample(0, 0);
        zr_record10 s{};
        if (attach(c, s, 5, ZR_REC_LOG3G10, rate, &init) ||
            !attach(c, s, 6, ZR_REC_LOG3G10, rate, &init)) return false;
        open(c, 1);
        open(other, 1);
        auto v = sample(0, 1);
        if (written(other, s, 6, 1, &v) || stop(other, s, 6) || !other.progress.open ||
            other.activity != ZR_RECORDING || !written(c, s, 6, 1, &v) || stop(c, s, 6) != 1)
            return false;
        c = running(2);
        ++c.generation;
        other = c;
        auto next = sample(2, 0);
        next.generation = 7;
        next.serial = reason == 0 ? 11 : 20;
        if (reason == 1) ++next.boot;
        next.epoch = reason == 3 ? 5 : 9;
        if (attach(other, s, 7, next.tone, rate, &next) ||
            other.activity != ZR_RECORDING_D65) return false;
        const bool started = attach(c, s, 7, next.tone, rate, &next);
        if (reason != 2) {
            if (started || c.activity != ZR_FLUSHING || s.serial != 11) return false;
            continue;
        }
        if (!started || s.frames || s.generation != 7 || s.serial != 20 ||
            s.epoch != next.epoch || stop(c, s, 6)) return false;
        open(c, 1);
        next.frame = 1;
        next.source = ZR_REC_MAIN_ACCEPTED;
        ++next.serial;
        if (written(c, s, 6, 1, &v) || !written(c, s, 7, 1, &next) ||
            stop(c, s, 7) != 1) return false;
    }
    return true;
}
static_assert(next_take());

constexpr bool shared_epoch() {
    for (unsigned change = 0; change < 8; ++change) {
        auto c = running(1);
        zr_record10 s{};
        auto v = sample(1, 0);
        if (!attach(c, s, 6, v.tone, rate, &v)) return false;
        open(c, 1);
        v = sample(1, 1);
        if (!written(c, s, 6, 1, &v) || stop(c, s, 6) != 1) return false;
        c = running(1);
        v = sample(1, 0);
        c.generation = v.generation = 7;
        v.serial = 12;
        switch (change) {
        case 0: v.rate = {24000, 1001}; break; // Same cadence, different units.
        case 1: c.initial.master = v.master = {1920, 1080}; break;
        case 2: c.request.format_id = c.initial.format_id = v.format_id = 8; break;
        case 3: v.rate = {30, 1}; break;
        case 4: c.activity = ZR_RECORDING_D65; break;
        case 5: --v.epoch; break;
        case 6: v.epoch = 7; v.rate = {25, 1}; break;
        default: c.initial.master = v.master = {1080, 1920}; v.epoch = 31; break;
        }
        const bool pass = change == 0 || change >= 6;
        if (attach(c, s, 7, v.tone, v.rate, &v) != pass ||
            (!pass && (c.activity != ZR_FLUSHING || s.serial != 11))) return false;
    }
    return true;
}
static_assert(shared_epoch());

// Change a single condition at a time, including two matching but
// non-recorder paths, an old tracker on a new take, and a late attachment.
constexpr bool isolated() {
    for (unsigned reason = 0; reason < 8; ++reason) {
        auto c = running(1);
        auto v = sample(1, 0);
        zr_record10 s{};
        if (reason == 0) {
            c.activity = ZR_PLAYBACK;
            if (attach(c, s, 6, v.tone, rate, &v) || s.owner || c.activity != ZR_PLAYBACK)
                return false;
            c.activity = ZR_RECORDING;
            v.path = c.initial.path = ZR_PATH_HDMI;
            if (attach(c, s, 6, v.tone, rate, &v) || c.activity != ZR_FLUSHING) return false;
            continue;
        }
        if (reason == 1 || reason == 2) {
            if (reason == 1) c.frame = 1;
            else c.progress.open = 1;
            if (attach(c, s, 6, v.tone, rate, &v) || c.activity != ZR_RECORDING ||
                s.owner) return false;
            continue;
        }
        if (!attach(c, s, 6, v.tone, rate, &v)) return false;
        open(c, 1);
        auto first = sample(1, 1);
        if (!written(c, s, 6, 1, &first) || stop(c, s, 6) != 1) return false;
        // Next generation. The same normal pipeline can carry a different tone.
        if (reason == 3) {
            c = running(0);
            c.generation = 7;
            v = sample(0, 0);
            v.generation = 7;
            v.serial = 12;
            if (attach(c, s, 7, v.tone, rate, &v) || c.activity != ZR_FLUSHING)
                return false;
            continue;
        }
        c = running(1);
        c.generation = 7;
        if (reason == 4) {
            if (stop(c, s, 7) || c.activity != ZR_RECORDING) return false;
            continue;
        }
        if (reason == 5) {
            open(c, 2);
            v = sample(1, 2);
            v.generation = 7;
            if (written(c, s, 7, 2, &v) || !c.progress.open || s.frames != 1)
                return false;
            continue;
        }
        c.generation = 6;
        c.frame = 1;
        c.activity = reason == 6 ? ZR_READY : ZR_PLAYBACK;
        if (stop(c, s, 6) || c.activity == ZR_FLUSHING) return false;
    }
    return true;
}
static_assert(isolated());

constexpr bool timescales() {
    using record10::cadence;
    return cadence({UINT32_MAX, UINT32_MAX}, {UINT32_MAX, UINT32_MAX}) &&
           cadence({60000, 1001}, {120000, 2002}) &&
           !cadence({65537, 1}, {131073, 65537}) &&
           !cadence({0, 1}, {0, 2}) && !cadence({3, 0}, {3, 0}) &&
           !cadence({0, 0}, {5, 2}) && !cadence({1, 5}, {0, 0}) &&
           !cadence({24000, 1001}, {23976, 1000});
}
static_assert(timescales());
} // namespace record10_checks
