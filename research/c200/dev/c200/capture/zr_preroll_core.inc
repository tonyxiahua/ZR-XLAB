// Shared pre-release queue. Include inside a private namespace after zr_preroll.h.
constexpr unsigned required(unsigned fps, unsigned ms) {
    if ((fps != 15 && fps != 30 && fps != 60 && fps != 120) || (ms != 300 && ms != 1000))
        return 0;
    return (fps * ms + 999) / 1000;
}

struct cadence {
    unsigned fps, ms;
};
constexpr unsigned arm(zr_preroll *q, cadence rate, unsigned free_slots) {
    const auto capacity = required(rate.fps, rate.ms);
    if (!q || !capacity || capacity > free_slots || q->state != ZR_BURST_IDLE || q->count != 0)
        return 0;
    q->limit = static_cast<uint16_t>(capacity);
    q->first = 0;
    q->window_us = rate.ms * 1000;
    q->state = ZR_BURST_ARMED;
    return capacity;
}

constexpr bool valid(const zr_preroll *q) {
    return q && q->limit && q->limit <= 120 && q->first < q->limit && q->count <= q->limit;
}

constexpr unsigned slot(const zr_preroll &q, unsigned offset) {
    const unsigned i = q.first + offset;
    return i < q.limit ? i : i - q.limit;
}

constexpr zr_hold_status hold(zr_preroll *q, zr_lease in, uint32_t *evicted) {
    if (!valid(q) || q->state != ZR_BURST_ARMED || !in.id || !evicted)
        return ZR_HOLD_REJECT;
    if (q->count && in.time_us <= q->items[slot(*q, q->count - 1U)].time_us)
        return ZR_HOLD_REJECT;
    for (unsigned j = 0; j < q->count; ++j) {
        if (q->items[slot(*q, j)].id == in.id)
            return ZR_HOLD_REJECT;
    }
    const bool full = q->count == q->limit;
    const auto index = slot(*q, q->count);
    *evicted = full ? q->items[index].id : 0U;
    q->items[index] = in;
    if (full)
        q->first = static_cast<uint16_t>(slot(*q, 1));
    else
        ++q->count;
    return full ? ZR_HOLD_REPLACED : ZR_HOLD_OK;
}

constexpr bool freeze(zr_preroll *q, uint64_t when) {
    if (!valid(q) || q->state != ZR_BURST_ARMED)
        return false;
    if (q->count && when < q->items[slot(*q, q->count - 1U)].time_us)
        return false;
    q->trigger_us = when;
    q->state = q->count ? ZR_BURST_FROZEN : ZR_BURST_IDLE;
    return true;
}

constexpr void cancel(zr_preroll *q) {
    if (valid(q))
        q->state = q->count ? ZR_BURST_CANCEL : ZR_BURST_IDLE;
}

constexpr zr_take_status take(zr_preroll *q, zr_lease *out) {
    if (!out || !valid(q) || !q->count ||
        (q->state != ZR_BURST_FROZEN && q->state != ZR_BURST_CANCEL))
        return ZR_TAKE_NONE;
    *out = q->items[q->first];
    const bool keep = q->state == ZR_BURST_FROZEN && out->time_us <= q->trigger_us &&
                      q->trigger_us - out->time_us <= q->window_us;
    q->first = static_cast<uint16_t>(slot(*q, 1));
    if (--q->count == 0)
        q->state = ZR_BURST_IDLE;
    return keep ? ZR_TAKE_SAVE : ZR_TAKE_RELEASE;
}
