#include "zr_control.h"

namespace {
#include "zr_iso_policy.inc"
using iso_policy::valid_mode;
using iso_policy::direct;
using iso_policy::locked;
constexpr bool same_mode(const zr_iso_mode &a, const zr_iso_mode &b) {
    return a.epoch == b.epoch && a.codec == b.codec && a.format_id == b.format_id;
}
constexpr bool valid_command(const zr_iso_command &cmd) {
    if (!valid_mode(cmd.mode)) return false;
    if (cmd.intent == ZR_ISO_UNLOCK) return cmd.base == ZR_BASE_KEEP;
    return (cmd.intent == ZR_ISO_SELECT || cmd.intent == ZR_ISO_SELECT_LOCK) &&
           (cmd.base == ZR_BASE_LOW || cmd.base == ZR_BASE_HIGH);
}
constexpr bool consume(uint64_t &serial, const zr_iso_mode &mode, const zr_iso_reading &r) {
    if (r.serial <= serial) return false;
    serial = r.serial;
    return same_mode(r.mode, mode) && direct(r) && r.phase == ZR_ISO_STANDBY;
}
constexpr bool acknowledged(const zr_iso_reading &before, const zr_iso_reading &after,
                             zr_iso_operation op, uint32_t target) {
    if (before.supported.low != after.supported.low ||
        before.supported.high != after.supported.high || after.observed_base != target)
        return false;
    if (op == ZR_ISO_SET_BASE) return after.lock == before.lock;
    return after.lock == (op == ZR_ISO_HOLD ? ZR_ISO_HELD : ZR_ISO_FREE);
}

template<class Port>
constexpr bool issue(Port &port, uint64_t &serial, zr_iso_reading &current, zr_iso_result &result,
                     zr_iso_operation op, uint32_t target) {
    if (current.serial == UINT64_MAX) return false;
    result.attempted |= static_cast<uint8_t>(op);
    if (!port.apply(current, op, target)) return false;
    zr_iso_reading next{};
    if (!port.read(next) || !consume(serial, current.mode, next) ||
        !acknowledged(current, next, op, target)) return false;
    result.confirmed |= static_cast<uint8_t>(op);
    current = next;
    return true;
}

template<class Port>
constexpr zr_iso_outcome act(Port &port, uint64_t &serial, const zr_iso_command &cmd,
                              zr_iso_result &result) {
    zr_iso_reading r{};
    if (!port.read(r) || !consume(serial, cmd.mode, r)) return ZR_ISO_UNAVAILABLE;
    if (cmd.intent == ZR_ISO_UNLOCK) {
        if (r.lock == ZR_ISO_FREE) return ZR_ISO_UNLOCKED;
        if (r.lock != ZR_ISO_HELD || !r.can_lock) return ZR_ISO_UNAVAILABLE;
        return issue(port, serial, r, result, ZR_ISO_RELEASE, r.observed_base)
                   ? ZR_ISO_UNLOCKED : ZR_ISO_UNCONFIRMED;
    }
    const auto target = cmd.base == ZR_BASE_LOW ? r.supported.low : r.supported.high;
    if (r.lock == ZR_ISO_HELD)
        return target == r.observed_base ? ZR_ISO_LOCKED : ZR_ISO_UNLOCK_FIRST;
    const bool hold = cmd.intent == ZR_ISO_SELECT_LOCK;
    const bool change = target != r.observed_base;
    // Preflight both operations. Don't change the base for an impossible lock.
    if ((change && !r.can_select) || (hold && !r.can_lock) ||
        UINT64_MAX - r.serial < unsigned(change) + unsigned(hold)) return ZR_ISO_UNAVAILABLE;
    if (change && !issue(port, serial, r, result, ZR_ISO_SET_BASE, target))
        return ZR_ISO_UNCONFIRMED;
    if (!hold) return ZR_ISO_SELECTED;
    if (!r.can_lock || !issue(port, serial, r, result, ZR_ISO_HOLD, target))
        return ZR_ISO_UNCONFIRMED;
    return ZR_ISO_LOCKED;
}

template<class Port>
constexpr zr_iso_result change_base(zr_control &c, const zr_iso_command &cmd, Port &port) {
    if (!valid_command(cmd)) return {ZR_ISO_INVALID, 0, 0};
    if (c.activity != ZR_READY || c.generation == UINT64_MAX) return {ZR_ISO_BUSY, 0, 0};
    c.activity = ZR_ADJUSTING_BASE;
    ++c.generation;
    zr_iso_result result{};
    result.outcome = act(port, c.last_iso_serial, cmd, result);
    c.activity = ZR_READY;
    return result;
}
struct adapter {
    const zr_iso_io &io;
    bool read(zr_iso_reading &r) const { return io.read(io.context, &r) == 1; }
    bool apply(const zr_iso_reading &r, zr_iso_operation op, uint32_t target) const {
        return io.compare_apply(io.context, &r, op, target) == 1;
    }
};
#include "zr_iso_contract.inc"
} // namespace

extern "C" zr_iso_result zr_iso_change(zr_control *c, zr_iso_command cmd, const zr_iso_io *io) {
    if (!c || !io || !io->read || !io->compare_apply) return {ZR_ISO_INVALID, 0, 0};
    adapter port{*io};
    return change_base(*c, cmd, port);
}
extern "C" int zr_iso_locked(zr_base base, const zr_iso_reading *sample, zr_iso_phase phase) {
    return sample && locked(base, *sample, phase);
}
