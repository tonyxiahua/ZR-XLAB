#include "zr_burst.h"

namespace {
#include "zr_control_storage.inc"
namespace history {
#include "../capture/zr_preroll_core.inc"
}

constexpr bool same_size(zr_size a, zr_size b) {
    return a.w == b.w && a.h == b.h;
}
#include "zr_burst_nef.inc"
#include "zr_burst_jpeg.inc"
constexpr bool enough(const zr_burst_plan &p, const zr_burst_limits &l) {
    return p.per_frame[0] <= l.free_bytes[0] && p.per_frame[1] <= l.free_bytes[1];
}
constexpr bool estimate(const zr_burst_request &r, const zr_burst_limits &l, zr_burst_plan &p) {
    if ((r.area != ZR_BURST_FX && r.area != ZR_BURST_DX) ||
        (r.fps == 120 && r.area != ZR_BURST_DX) ||
        (r.nef != ZR_NEF_NONE && r.nef != ZR_NEF_HE && r.nef != ZR_NEF_HE_STAR) ||
        (r.primary != ZR_CF_XQD && r.primary != ZR_MICRO_SD) ||
        (r.route != ZR_ONE_CARD && r.route != ZR_TWO_COPIES && r.route != ZR_RAW_PRIMARY) ||
        r.jpeg > 1 || (!r.jpeg && !r.nef) || r.post_seconds > 3 ||
        !l.lease_bytes || bool(l.nef_bytes) != bool(r.nef) || bool(l.jpeg_bytes) != bool(r.jpeg))
        return false;
    // Check the cadence even with pre-release disabled.
    if (!history::required(r.fps, 1000)) return false;
    const unsigned pre = history::required(r.fps, r.pre_ms);
    if ((r.pre_ms && !pre) || l.slots <= pre || l.slots > pre + ZR_BURST_POST_SLOTS)
        return false;
    const uint64_t pool = (uint64_t{l.slots} + 1) * l.lease_bytes;
    if (pool > l.pool_bytes) return false;
    const uint8_t wanted = static_cast<uint8_t>((r.nef ? unsigned{ZR_FILE_NEF} : 0U) |
                                                 (r.jpeg ? unsigned{ZR_FILE_JPEG} : 0U));
    const bool split = r.route == ZR_RAW_PRIMARY && r.nef && r.jpeg;
    zr_burst_plan result{};
    result.large = r.area == ZR_BURST_FX ? zr_size{6048, 4032} : zr_size{3984, 2656};
    result.history = static_cast<uint16_t>(pre);
    result.needed_pool = pool;
    for (unsigned i = 0; i < 2; ++i) {
        const bool primary = i == static_cast<unsigned>(r.primary);
        if (split) result.files[i] = primary ? ZR_FILE_NEF : ZR_FILE_JPEG;
        else if (primary || r.route != ZR_ONE_CARD) result.files[i] = wanted;
        if (result.files[i] & ZR_FILE_NEF) result.per_frame[i] += l.nef_bytes;
        if (result.files[i] & ZR_FILE_JPEG) result.per_frame[i] += l.jpeg_bytes;
    }
    if (!enough(result, l)) return false;
    p = result;
    return true;
}

constexpr bool matches(const zr_burst_request &r, const zr_burst_plan &p, const zr_burst_seen &o) {
    return o.epoch && same_size(o.active, p.large) && o.sdr == 1 &&
           o.fps == r.fps && o.nef == r.nef && o.jpeg == r.jpeg &&
           (!p.files[0] || o.media[0]) && (!p.files[1] || o.media[1]) &&
           o.media[0] != o.media[1];
}
constexpr bool stable(const zr_burst &b, const zr_burst_seen &o) {
    return matches(b.request, b.plan, o) && o.epoch == b.initial.epoch &&
           o.media[0] == b.initial.media[0] && o.media[1] == b.initial.media[1];
}
constexpr bool valid_session(const zr_burst &b, uint64_t id) {
    return b.self == &b && b.generation == id && owns(b.owner, ZR_FAST_STILLS, id);
}
constexpr uint64_t begin(zr_control &c, zr_burst &b, const zr_burst_request &r,
                         const zr_burst_limits &l, const zr_burst_seen &o, uint64_t now) {
    zr_burst_plan p{};
    if (!available(&c, ZR_READY) || c.raw.state != ZR_BURST_IDLE || c.raw.count ||
        c.outstanding_lease ||
        (b.self && (b.self != &b || b.owner != &c || b.phase != ZR_FINISHED)) ||
        !estimate(r, l, p) || !matches(r, p, o))
        return 0;
    if (p.history && !history::arm(&c.raw, {r.fps, r.pre_ms}, l.slots)) return 0;
    c.activity = ZR_FAST_STILLS;
    c.last_lease = 0;
    b.owner = &c;
    b.self = &b;
    b.generation = ++c.generation;
    b.half_us = b.clock_us = now;
    b.trigger_us = b.last_frame_us = 0;
    b.request = r;
    b.limits = l;
    b.plan = p;
    b.initial = o;
    b.first = b.count = 0;
    b.evicted.id = b.current.id = 0;
    b.action = ZR_TAKE_NONE;
    b.phase = ZR_HALF_PRESS;
    b.end = ZR_RUNNING;
    b.before = 0;
    b.accepted = b.saved_pre = b.saved_post = b.discarded = b.failed = b.last_saved = 0;
    for (unsigned i = 0; i < 2; ++i) {
        b.jpeg_handle[i] = 0;
        b.jpeg_bytes[i] = 0;
    }
    return b.generation;
}
constexpr unsigned held(const zr_burst &b) {
    return unsigned{b.owner->raw.count} + b.count + (b.evicted.id ? 1U : 0U) +
           (b.current.id ? 1U : 0U);
}
constexpr void close_if_empty(zr_burst &b) {
    if ((b.phase == ZR_DRAINING || b.phase == ZR_ABORTING) && !held(b)) {
        b.phase = ZR_FINISHED;
        b.owner->activity = ZR_READY;
    }
}
constexpr void stop(zr_burst &b, zr_burst_end why, bool discard) {
    b.end = why;
    b.phase = discard ? ZR_ABORTING : ZR_DRAINING;
    if (discard) history::cancel(&b.owner->raw);
    close_if_empty(b);
}
constexpr bool half(const zr_burst &b) {
    return b.phase == ZR_HALF_PRESS || b.phase == ZR_HALF_WARNING || b.phase == ZR_HALF_EXPIRED;
}
constexpr void advance(zr_burst &b, uint64_t now) {
    b.clock_us = now;
    if (b.phase == ZR_PRESSED) {
        const uint64_t duration = uint64_t{b.request.post_seconds} * 1000000;
        if (duration && now - b.trigger_us >= duration) stop(b, ZR_POST_LIMIT, false);
    } else if (b.plan.history && half(b)) {
        const uint64_t elapsed = now - b.half_us;
        if (elapsed >= 90000000) {
            b.phase = ZR_HALF_EXPIRED;
            history::cancel(&b.owner->raw);
        } else if (elapsed >= 60000000) {
            b.phase = ZR_HALF_WARNING;
        }
    }
}
constexpr bool event(zr_burst &b, uint64_t id, zr_burst_input key, uint64_t now) {
    if (!valid_session(b, id) || now < b.clock_us) return false;
    if (key == ZR_CANCEL) {
        b.clock_us = now;
        if (b.phase != ZR_ABORTING) stop(b, ZR_CANCELLED, true);
        return true;
    }
    if ((!half(b) && b.phase != ZR_PRESSED) ||
        (key != ZR_TICK && key != ZR_LIFT && key != ZR_FULL_PRESS) ||
        (key == ZR_FULL_PRESS && !half(b))) return false;
    advance(b, now);
    if (key == ZR_FULL_PRESS) {
        if (b.plan.history && b.phase != ZR_HALF_EXPIRED &&
            !history::freeze(&b.owner->raw, now)) return false;
        b.trigger_us = now;
        b.phase = ZR_PRESSED;
    } else if (key == ZR_LIFT && b.end == ZR_RUNNING) {
        stop(b, ZR_LIFTED, half(b));
    }
    return true;
}

constexpr bool offer(zr_burst &b, uint64_t id, zr_lease f, uint32_t bytes, const zr_burst_seen &o) {
    if (!valid_session(b, id) || (!half(b) && b.phase != ZR_PRESSED) ||
        f.time_us < b.clock_us || f.id <= b.owner->last_lease ||
        (b.accepted && f.time_us <= b.last_frame_us)) return false;
    advance(b, f.time_us);
    if (b.end != ZR_RUNNING || b.phase == ZR_HALF_EXPIRED ||
        (half(b) && !b.plan.history)) return false;
    if (!bytes || bytes > b.limits.lease_bytes || !stable(b, o)) {
        stop(b, ZR_MODE_CHANGED, true);
        return false;
    }
    if (half(b)) {
        if (b.evicted.id || b.current.id) return false;
        auto &q = b.owner->raw;
        const auto oldest = q.items[q.first];
        uint32_t previous = 0;
        const auto result = history::hold(&q, f, &previous);
        if (result == ZR_HOLD_REJECT) return false;
        if (result == ZR_HOLD_REPLACED) b.evicted = oldest;
    } else {
        if (held(b) >= b.limits.slots || b.count >= ZR_BURST_POST_SLOTS) {
            stop(b, ZR_BUFFER_LIMIT, false);
            return false;
        }
        const unsigned pos = (unsigned{b.first} + b.count) % ZR_BURST_POST_SLOTS;
        b.post[pos] = f;
        ++b.count;
        if (held(b) == b.limits.slots || b.count == ZR_BURST_POST_SLOTS)
            stop(b, ZR_BUFFER_LIMIT, false);
    }
    b.owner->last_lease = f.id;
    b.last_frame_us = f.time_us;
    ++b.accepted;
    return true;
}

constexpr zr_take_status next(zr_burst &b, uint64_t id, const zr_burst_seen *fresh,
                              zr_burst_job &out) {
    if (!valid_session(b, id) || b.current.id) return ZR_TAKE_NONE;
    b.before = 1;
    if (b.evicted.id) {
        b.current = b.evicted;
        b.evicted.id = 0;
        b.action = ZR_TAKE_RELEASE;
    } else {
        b.action = history::take(&b.owner->raw, &b.current);
        if (b.action == ZR_TAKE_NONE) {
            if (!b.count) return ZR_TAKE_NONE;
            b.before = 0;
            b.current = b.post[b.first];
            b.first = static_cast<uint16_t>((unsigned{b.first} + 1) % ZR_BURST_POST_SLOTS);
            --b.count;
            b.action = b.phase == ZR_ABORTING ? ZR_TAKE_RELEASE : ZR_TAKE_SAVE;
        }
    }
    if (b.action == ZR_TAKE_SAVE && (!fresh || !stable(b, *fresh))) {
        stop(b, ZR_MODE_CHANGED, true);
        b.action = ZR_TAKE_RELEASE;
    }
    b.owner->outstanding_lease = b.current.id;
    out.frame = b.current;
    out.before = b.before;
    for (unsigned i = 0; i < 2; ++i) {
        out.files[i] = b.action == ZR_TAKE_SAVE ? b.plan.files[i] : 0;
        out.media[i] = out.files[i] ? b.initial.media[i] : 0;
    }
    return b.action;
}

constexpr bool lengths(bool required, uint32_t written, uint32_t readback, uint32_t limit) {
    return written == readback && bool(written) == required && written <= limit;
}
constexpr bool complete(const zr_burst &b, const zr_burst_written &w) {
    if (w.committed != 1 || w.session != b.generation || w.captured_us != b.current.time_us ||
        w.epoch != b.initial.epoch || w.frame != b.current.id ||
        !same_size(w.active, b.plan.large) || w.nef != b.request.nef || w.jpeg != b.request.jpeg)
        return false;
    for (unsigned i = 0; i < 2; ++i) {
        const auto &f = w.copy[i];
        const auto mask = b.plan.files[i];
        if (mask & ZR_FILE_NEF) {
            if (!raw_file::acceptable(f.raw, f.nef_read, b.request)) return false;
        } else if (f.raw.data || f.raw.size) return false;
        const auto &jpg = f.jpeg;
        if (mask & ZR_FILE_JPEG) {
            if (jpg.handle == b.jpeg_handle[i] ||
                !jpeg_file::acceptable(jpg, f.jpeg_read, b.plan.large)) return false;
        } else if (jpg.handle || jpg.standalone || jpg.decoded || jpg.prefix.data || jpg.prefix.size)
            return false;
        if (f.media != (mask ? b.initial.media[i] : 0) ||
            !lengths((mask & ZR_FILE_NEF) != 0, f.nef_written, f.nef_read, b.limits.nef_bytes) ||
            !lengths((mask & ZR_FILE_JPEG) != 0, f.jpeg_written, f.jpeg_read, b.limits.jpeg_bytes))
            return false;
    }
    return true;
}
constexpr bool finish(zr_burst &b, uint64_t id, uint32_t lease, const zr_burst_written *w) {
    if (!valid_session(b, id) || !lease || lease != b.current.id ||
        lease != b.owner->outstanding_lease || (b.action == ZR_TAKE_RELEASE && w)) return false;
    if (b.action == ZR_TAKE_SAVE) {
        if (w && complete(b, *w)) {
            b.last_saved = lease;
            for (unsigned i = 0; i < 2; ++i) {
                const auto &f = w->copy[i];
                b.limits.free_bytes[i] -= uint64_t{f.nef_written} + f.jpeg_written;
                b.jpeg_handle[i] = f.jpeg.handle;
                b.jpeg_bytes[i] = f.jpeg_read;
            }
            if (b.before) ++b.saved_pre;
            else ++b.saved_post;
            if (b.phase != ZR_ABORTING && (b.phase == ZR_PRESSED || held(b) > 1) &&
                !enough(b.plan, b.limits))
                stop(b, ZR_MEDIA_LIMIT, true);
        } else {
            ++b.failed;
            stop(b, ZR_WRITE_FAILED, true);
        }
    } else {
        ++b.discarded;
    }
    b.action = ZR_TAKE_NONE;
    b.owner->outstanding_lease = b.current.id = 0;
    close_if_empty(b);
    return true;
}

// The handoff is deliberately narrow. A later playback visit or an
// intervening action needs a fresh selection via the ordinary share API.
constexpr bool selected(const zr_burst &b, uint64_t id, uint32_t lease, const zr_photo &p) {
    if (!id || b.self != &b || b.generation != id || id == UINT64_MAX ||
        !available(b.owner, ZR_PLAYBACK) || b.owner->generation != id + 1 ||
        b.phase != ZR_FINISHED || b.failed || !b.request.jpeg || !lease || b.last_saved != lease ||
        (b.end != ZR_LIFTED && b.end != ZR_POST_LIMIT && b.end != ZR_BUFFER_LIMIT) ||
        p.kind != (b.request.nef ? ZR_NEF_JPEG : ZR_JPEG) || !p.volume_epoch ||
        p.file_closed != 1 || p.jpeg_verified != 1 || !p.jpeg_handle || !p.jpeg_bytes)
        return false;
    for (unsigned i = 0; i < 2; ++i) {
        if ((b.plan.files[i] & ZR_FILE_JPEG) && b.initial.media[i] == p.volume_epoch &&
            b.jpeg_handle[i] == p.jpeg_handle && b.jpeg_bytes[i] == p.jpeg_bytes) return true;
    }
    return false;
}
#include "zr_burst_contract.inc"
} // namespace

extern "C" int zr_burst_inspect(zr_burst_header prefix, uint32_t bytes, zr_burst_raw_info *out) {
    return disjoint({region(prefix.data, prefix.size), region(out, 1)}) &&
           raw_file::inspect(prefix, bytes, *out);
}
extern "C" int zr_burst_estimate(const zr_burst_request *request, const zr_burst_limits *limits,
                                 zr_burst_plan *plan) {
    return disjoint({region(request, 1), region(limits, 1), region(plan, 1)}) &&
           estimate(*request, *limits, *plan);
}
extern "C" uint64_t zr_burst_begin(zr_control *c, zr_burst *b, const zr_burst_request *r,
                                   const zr_burst_limits *l, const zr_burst_seen *o, uint64_t now) {
    if (!disjoint({region(c, 1), region(b, 1), region(r, 1), region(l, 1), region(o, 1)})) return 0;
    return begin(*c, *b, *r, *l, *o, now);
}
extern "C" int zr_burst_event(zr_burst *b, uint64_t id, zr_burst_input key, uint64_t now) {
    return valid(region(b, 1)) && event(*b, id, key, now);
}
extern "C" int zr_burst_offer(zr_burst *b, uint64_t id, zr_lease f, uint32_t bytes,
                              const zr_burst_seen *o) {
    return valid(region(b, 1)) && disjoint({region(b, 1), region(b->owner, 1), region(o, 1)}) &&
           offer(*b, id, f, bytes, *o);
}
extern "C" zr_take_status zr_burst_next(zr_burst *b, uint64_t id,
                                         const zr_burst_seen *fresh, zr_burst_job *out) {
    if (!valid(region(b, 1)) || !disjoint({region(b, 1), region(b->owner, 1), region(out, 1)}))
        return ZR_TAKE_NONE;
    if (fresh && !disjoint({region(b, 1), region(b->owner, 1), region(fresh, 1), region(out, 1)}))
        return ZR_TAKE_NONE;
    return next(*b, id, fresh, *out);
}
extern "C" int zr_burst_finish(zr_burst *b, uint64_t id, uint32_t lease, const zr_burst_written *w) {
    if (!valid(region(b, 1))) return 0;
    if (w) {
        if (!disjoint({region(b, 1), region(b->owner, 1), region(w, 1)})) return 0;
        for (const auto &copy : w->copy) {
            if (copy.raw.data && copy.raw.size &&
                !disjoint({region(b, 1), region(b->owner, 1), region(w, 1),
                           region(copy.raw.data, copy.raw.size)})) return 0;
            const auto &jpg = copy.jpeg.prefix;
            if (jpg.data && jpg.size &&
                !disjoint({region(b, 1), region(b->owner, 1), region(w, 1),
                           region(jpg.data, jpg.size)})) return 0;
        }
    }
    return finish(*b, id, lease, w);
}
extern "C" uint64_t zr_burst_send_open_checked(const zr_burst *b, uint64_t id, uint32_t lease,
                                                const zr_photo *file, uint64_t now, uint64_t end) {
    if (!valid(region(b, 1)) || !disjoint({region(b, 1), region(b->owner, 1), region(file, 1)}) ||
        !selected(*b, id, lease, *file)) return 0;
    return zr_send_open_checked(b->owner, file, now, end);
}
