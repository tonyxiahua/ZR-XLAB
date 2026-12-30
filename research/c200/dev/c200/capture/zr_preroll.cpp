#include "zr_preroll.h"

namespace {
#include "zr_preroll_core.inc"

constexpr bool lifecycle(unsigned fps, unsigned ms, unsigned count) {
    zr_preroll q{};
    zr_lease frame{};
    uint32_t old = 0;
    if (arm(&q, {fps, ms}, count - 1) || arm(&q, {fps, ms}, count) != count)
        return false;
    for (unsigned i = 1; i <= count + 2; ++i) {
        const bool full = i > count;
        const auto was = hold(&q, {uint64_t{i} * 1000U, i}, &old);
        if (was != (full ? ZR_HOLD_REPLACED : ZR_HOLD_OK) || old != (full ? i - count : 0U))
            return false;
    }
    if (hold(&q, {200000, 3}, &old) != ZR_HOLD_REJECT ||
        hold(&q, {1, 250}, &old) != ZR_HOLD_REJECT || take(&q, &frame) != ZR_TAKE_NONE ||
        freeze(&q, 1) || !freeze(&q, 150000) || arm(&q, {fps, ms}, 120) ||
        hold(&q, {200000, 251}, &old) != ZR_HOLD_REJECT)
        return false;
    for (unsigned i = 3; i <= count + 2; ++i) {
        if (take(&q, &frame) != ZR_TAKE_SAVE || frame.id != i)
            return false;
    }
    if (take(&q, &frame) != ZR_TAKE_NONE || !arm(&q, {fps, ms}, 120))
        return false;
    if (hold(&q, {0, 1}, &old) != ZR_HOLD_OK || hold(&q, {1, 2}, &old) != ZR_HOLD_OK ||
        hold(&q, {2, 3}, &old) != ZR_HOLD_OK || !freeze(&q, ms * 1000 + 1))
        return false;
    if (take(&q, &frame) != ZR_TAKE_RELEASE || frame.id != 1 ||
        take(&q, &frame) != ZR_TAKE_SAVE || frame.id != 2)
        return false;
    cancel(&q);
    return take(&q, &frame) == ZR_TAKE_RELEASE && frame.id == 3 && q.state == ZR_BURST_IDLE &&
           q.count == 0;
}
static_assert(lifecycle(15, 300, 5) && lifecycle(15, 1000, 15));
static_assert(lifecycle(30, 300, 9) && lifecycle(30, 1000, 30));
static_assert(lifecycle(60, 300, 18) && lifecycle(60, 1000, 60));
static_assert(lifecycle(120, 300, 36) && lifecycle(120, 1000, 120));
static_assert(required(24, 300) == 0 && required(120, 0) == 0);
} // namespace

extern "C" unsigned zr_preroll_arm(zr_preroll *q, unsigned fps, unsigned ms, unsigned slots) {
    return arm(q, {fps, ms}, slots);
}
extern "C" zr_hold_status zr_preroll_hold(zr_preroll *q, zr_lease frame, uint32_t *evicted) {
    return hold(q, frame, evicted);
}
extern "C" int zr_preroll_trigger(zr_preroll *q, uint64_t when) {
    return freeze(q, when);
}
extern "C" void zr_preroll_cancel(zr_preroll *q) {
    cancel(q);
}
extern "C" zr_take_status zr_preroll_take(zr_preroll *q, zr_lease *out) {
    return take(q, out);
}
