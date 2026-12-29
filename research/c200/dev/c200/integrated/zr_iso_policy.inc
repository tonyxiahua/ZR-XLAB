// Internal, shared by the controller and the independent ISO interface.
namespace iso_policy {
constexpr bool valid_mode(const zr_iso_mode &m) {
    return m.epoch && m.format_id && (m.codec == ZR_ISO_R3D_NE || m.codec == ZR_ISO_HEVC10);
}
constexpr bool direct(const zr_iso_reading &r) {
    if (!valid_mode(r.mode) || !r.serial || r.origin != ZR_ISO_BASE_READBACK ||
        (r.phase != ZR_ISO_STANDBY && r.phase != ZR_ISO_ROLLING) ||
        r.can_select > 1 || r.can_lock > 1 ||
        (r.lock != ZR_ISO_FREE && r.lock != ZR_ISO_HELD &&
         !(r.lock == ZR_ISO_NO_LOCK && !r.can_lock)) ||
        !r.supported.low || r.supported.high <= r.supported.low ||
        (r.observed_base != r.supported.low && r.observed_base != r.supported.high))
        return false;
    if (r.mode.codec != ZR_ISO_R3D_NE) return true;
    // Only R3D NE has this documented mapping. EI is never a selector.
    if (r.supported.low != 800 || r.supported.high != 6400) return false;
    if (!r.working_iso) return true;
    return r.observed_base == 800 ? (r.working_iso >= 200 && r.working_iso <= 3200)
                                  : (r.working_iso >= 1600 && r.working_iso <= 25600);
}
constexpr bool locked(zr_base base, const zr_iso_reading &r, zr_iso_phase phase) {
    return direct(r) && r.phase == phase && r.lock == ZR_ISO_HELD &&
           ((base == ZR_BASE_LOW && r.observed_base == r.supported.low) ||
            (base == ZR_BASE_HIGH && r.observed_base == r.supported.high));
}
} // namespace iso_policy
