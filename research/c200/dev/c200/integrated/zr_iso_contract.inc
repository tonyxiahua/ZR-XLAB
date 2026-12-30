// Compile-time contract checks only. No camera or executable test harness.
constexpr zr_iso_mode raw_mode{2, 7, ZR_ISO_R3D_NE};
constexpr zr_iso_reading low_sample{raw_mode, 1, ZR_ISO_BASE_READBACK, ZR_ISO_STANDBY,
                                    {800, 6400}, 800, 1600, ZR_ISO_FREE, 1, 1};
constexpr zr_iso_reading high_sample{raw_mode, 2, ZR_ISO_BASE_READBACK, ZR_ISO_STANDBY,
                                     {800, 6400}, 6400, 1600, ZR_ISO_FREE, 1, 1};
constexpr zr_iso_reading held_sample{raw_mode, 3, ZR_ISO_BASE_READBACK, ZR_ISO_STANDBY,
                                     {800, 6400}, 6400, 1600, ZR_ISO_HELD, 1, 1};
constexpr auto choose_high = zr_iso_command{raw_mode, ZR_ISO_SELECT_LOCK, ZR_BASE_HIGH};
constexpr bool exposure_limits() {
    auto a = low_sample;
    auto b = high_sample;
    for (uint32_t ei = 0; ei <= 25601; ++ei) {
        a.working_iso = b.working_iso = ei;
        if (direct(a) != (!ei || (ei >= 200 && ei <= 3200)) ||
            direct(b) != (!ei || (ei >= 1600 && ei <= 25600))) return false;
    }
    return true;
}
constexpr bool origin_cases() {
    auto a = held_sample;
    if (locked(ZR_BASE_HIGH, a, ZR_ISO_ROLLING) || locked(ZR_BASE_LOW, a, ZR_ISO_STANDBY))
        return false;
    a.phase = ZR_ISO_ROLLING;
    if (!locked(ZR_BASE_HIGH, a, ZR_ISO_ROLLING)) return false;
    a.working_iso = 6400;
    a.origin = ZR_ISO_VALUE_OR_MARK;
    if (direct(a)) return false;
    a.mode.codec = ZR_ISO_HEVC10;
    if (locked(ZR_BASE_HIGH, a, ZR_ISO_ROLLING)) return false;
    a.origin = ZR_ISO_BASE_READBACK;
    a.supported = {};
    if (direct(a)) return false;
    a.supported = {400, 1600}; // Hypothetical, never an HEVC default.
    a.observed_base = 1600;
    if (!locked(ZR_BASE_HIGH, a, ZR_ISO_ROLLING)) return false;
    a.mode.codec = ZR_ISO_R3D_NE;
    return !direct(a);
}
struct observations {
    zr_iso_reading samples[3];
    unsigned reads = 0, applies = 0, fail_at = 0;
    constexpr bool read(zr_iso_reading &out) {
        if (reads >= 3) return false;
        out = samples[reads++];
        return true;
    }
    constexpr bool apply(const zr_iso_reading &before, zr_iso_operation op, uint32_t target) {
        ++applies;
        return (target == 800 || target == 6400) && applies == reads && applies != fail_at &&
               ((op == ZR_ISO_SET_BASE && before.observed_base != target) ||
                (op == ZR_ISO_HOLD && before.observed_base == target && before.lock == ZR_ISO_FREE) ||
                (op == ZR_ISO_RELEASE && before.lock == ZR_ISO_HELD));
    }
};
constexpr bool switch_cases() {
    zr_control c{};
    observations a{{low_sample, high_sample, held_sample}};
    auto r = change_base(c, choose_high, a);
    if (r.outcome != ZR_ISO_LOCKED || r.attempted != 3 || r.confirmed != 3 ||
        a.reads != 3 || a.applies != 2 || c.last_iso_serial != 3 ||
        c.activity != ZR_READY || c.generation != 1) return false;
    observations stale{{held_sample}};
    if (change_base(c, choose_high, stale).outcome != ZR_ISO_UNAVAILABLE || stale.applies) return false;
    observations release{{held_sample, high_sample}};
    release.samples[0].serial = 4;
    release.samples[1].serial = 5;
    r = change_base(c, {raw_mode, ZR_ISO_UNLOCK, ZR_BASE_KEEP}, release);
    return r.outcome == ZR_ISO_UNLOCKED && r.attempted == 4 && r.confirmed == 4 &&
           release.applies == 1 && c.last_iso_serial == 5;
}
constexpr bool no_change(zr_iso_reading first, zr_iso_command cmd, zr_iso_outcome expected) {
    observations a{{first}};
    zr_control c{};
    const auto r = change_base(c, cmd, a);
    return !a.applies && !r.attempted && !r.confirmed && r.outcome == expected;
}
constexpr bool refuse_cases() {
    auto a = low_sample;
    a.can_lock = 0;
    if (!no_change(a, choose_high, ZR_ISO_UNAVAILABLE)) return false;
    a = low_sample;
    a.phase = ZR_ISO_ROLLING;
    if (!no_change(a, choose_high, ZR_ISO_UNAVAILABLE)) return false;
    a = low_sample;
    a.serial = UINT64_MAX - 1;
    if (!no_change(a, choose_high, ZR_ISO_UNAVAILABLE)) return false;
    a = low_sample;
    a.origin = ZR_ISO_VALUE_OR_MARK;
    if (!no_change(a, choose_high, ZR_ISO_UNAVAILABLE)) return false;
    a = low_sample;
    a.lock = ZR_ISO_HELD;
    if (!no_change(a, choose_high, ZR_ISO_UNLOCK_FIRST)) return false;
    zr_control c{};
    observations port{{low_sample}};
    c.activity = ZR_RECORDING;
    if (change_base(c, choose_high, port).outcome != ZR_ISO_BUSY) return false;
    c.activity = ZR_ADJUSTING_BASE;
    return change_base(c, choose_high, port).outcome == ZR_ISO_BUSY && !port.reads && !port.applies;
}
constexpr bool interrupted() {
    for (unsigned i = 0; i < 9; ++i) {
        zr_control c{};
        observations a{{low_sample, high_sample, held_sample}};
        switch (i) {
        case 0: ++a.samples[1].mode.epoch; break;
        case 1: a.samples[1].serial = 1; break;
        case 2: a.samples[1].phase = ZR_ISO_ROLLING; break;
        case 3: a.samples[1].observed_base = 800; break;
        case 4: a.samples[1].can_lock = 0; break;
        case 5: a.samples[2].lock = ZR_ISO_FREE; break;
        case 6: a.samples[2].observed_base = 800; break;
        case 7: a.samples[2].origin = ZR_ISO_VALUE_OR_MARK; break;
        default: a.fail_at = 2; break;
        }
        const auto r = change_base(c, choose_high, a);
        if (r.outcome != ZR_ISO_UNCONFIRMED || c.activity != ZR_READY ||
            r.confirmed != (i < 4 ? 0 : 1) || r.attempted != (i < 5 ? 1 : 3) ||
            a.applies != (i < 5 ? 1u : 2u)) return false;
    }
    return true;
}
constexpr bool select_only() {
    zr_control c{};
    observations a{{low_sample, high_sample}};
    for (auto &sample : a.samples) {
        sample.can_lock = 0;
        sample.lock = ZR_ISO_NO_LOCK;
    }
    const auto r = change_base(c, {raw_mode, ZR_ISO_SELECT, ZR_BASE_HIGH}, a);
    return r.outcome == ZR_ISO_SELECTED && r.attempted == 1 && r.confirmed == 1 &&
           a.applies == 1 && !locked(ZR_BASE_HIGH, a.samples[1], ZR_ISO_STANDBY);
}
// Both R3D base settings appear at these working ISO values in Nikon's
// published zebra reference. This is a useful discriminating sequence,
// not a list of allowed values, a device response or an HEVC preset.
constexpr bool overlapping_samples() {
    constexpr uint32_t values[] = {1600, 1800, 2000, 2200, 2500, 2800, 3200};
    for (auto ei : values) {
        for (unsigned direction = 0; direction < 2; ++direction) {
            auto a = direction ? high_sample : low_sample;
            auto b = direction ? low_sample : high_sample;
            const auto target = direction ? ZR_BASE_LOW : ZR_BASE_HIGH;
            const auto other = direction ? ZR_BASE_HIGH : ZR_BASE_LOW;
            a.serial = 1;
            b.serial = 2;
            a.working_iso = b.working_iso = ei;
            auto held = b;
            held.serial = 3;
            held.lock = ZR_ISO_HELD;
            observations trial{{a, b, held}};
            zr_control c{};
            const auto r = change_base(c, {raw_mode, ZR_ISO_SELECT_LOCK, target}, trial);
            if (r.outcome != ZR_ISO_LOCKED || r.confirmed != (ZR_ISO_SET_BASE | ZR_ISO_HOLD) ||
                trial.reads != 3 || trial.applies != 2 || !locked(target, held, ZR_ISO_STANDBY) ||
                locked(other, held, ZR_ISO_STANDBY)) return false;
            held.phase = ZR_ISO_ROLLING;
            if (!locked(target, held, ZR_ISO_ROLLING)) return false;
            held.origin = ZR_ISO_VALUE_OR_MARK;
            if (direct(held) || locked(target, held, ZR_ISO_ROLLING)) return false;
            // Keep the same EI, acknowledge no real switch and never try a hold.
            b.observed_base = a.observed_base;
            observations ignored{{a, b}};
            zr_control another{};
            const auto failed = change_base(another, {raw_mode, ZR_ISO_SELECT_LOCK, target}, ignored);
            if (failed.outcome != ZR_ISO_UNCONFIRMED || failed.attempted != ZR_ISO_SET_BASE ||
                failed.confirmed || ignored.reads != 2 || ignored.applies != 1) return false;
        }
    }
    return true;
}
static_assert(overlapping_samples());
static_assert(exposure_limits());
static_assert(origin_cases());
static_assert(switch_cases());
static_assert(refuse_cases());
static_assert(interrupted());
static_assert(select_only());
static_assert(no_change(held_sample, choose_high, ZR_ISO_LOCKED));
static_assert(no_change(low_sample, {raw_mode, ZR_ISO_UNLOCK, ZR_BASE_HIGH}, ZR_ISO_INVALID));
static_assert(no_change(low_sample, {raw_mode, ZR_ISO_UNLOCK, ZR_BASE_KEEP}, ZR_ISO_UNLOCKED));
