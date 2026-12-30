// Only at compilation, with integer IDs standing in for ownership transfers.
namespace burst_checks {
// Deliberately small directory fixtures. They have no image strip, file or
// camera identity outside the example and cannot show a real capture.
struct prefix {
    uint8_t data[336]{};
    constexpr void little(unsigned at, uint32_t value) {
        for (unsigned k = 0; k < 4; ++k)
            data[at + k] = static_cast<uint8_t>(value >> (8 * k));
    }
    constexpr void entry(unsigned at, raw_file::field spec, uint32_t value) {
        little(at, spec.name | (spec.type << 16U));
        little(at + 4, spec.count);
        little(at + 8, value);
    }
    template <unsigned N> constexpr void label(unsigned at, const char (&s)[N]) {
        for (unsigned k = 0; k < N - 1; ++k) data[at + k] = static_cast<uint8_t>(s[k]);
    }
    struct fields { bool dx; uint32_t codec, bytes; };
    constexpr explicit prefix(fields example) {
        const auto [dx, codec, bytes] = example;
        label(0, "II*");
        little(4, 8);
        little(8, 4);
        entry(10, {0x110, 2, 9}, 64);
        entry(22, {0x131, 2, 13}, 74);
        entry(34, {0x14a, 4, 6}, 88);
        entry(46, {0x8769, 4, 1}, 240);
        label(64, "NIKON ZR");
        label(74, "Ver.02.00");
        little(92, 112);
        little(112, 10);
        entry(114, {0xfe, 4, 1}, 0);
        entry(126, {0x100, 4, 1}, dx ? 4000U : 6064U);
        entry(138, {0x101, 4, 1}, dx ? 2672U : 4040U);
        entry(150, {0x102, 3, 1}, 14);
        entry(162, {0x103, 3, 1}, 34713);
        entry(174, {0x106, 3, 1}, 32803);
        entry(186, {0x111, 4, 1}, 336);
        entry(198, {0x115, 3, 1}, 1);
        entry(210, {0x116, 4, 1}, dx ? 2672U : 4040U);
        entry(222, {0x117, 4, 1}, bytes - 336);
        little(240, 1);
        entry(242, {0x927c, 7, 76}, 260);
        label(260, "Nikon\0\x02\x11\0\0II*");
        little(274, 8);
        little(278, 2);
        entry(280, {0x1e, 3, 1}, 1);
        entry(292, {0x51, 7, 24}, 38);
        label(308, "01020501");
        little(318, codec);
    }
    constexpr zr_burst_header view() const { return {data, sizeof(data)}; }
};
constexpr prefix light({false, 13, 675}), star({false, 14, 675}), crop({true, 13, 675});
constexpr prefix wide({false, 13, UINT32_MAX});

// Metadata-only JPEG segment layout. No scan data or complete JPEG.
struct jpeg_layout {
    uint8_t bytes[193]{};
    constexpr explicit jpeg_layout(bool dx) {
        const prefix p({dx, 13, 675});
        bytes[0] = 0xff;
        bytes[1] = 0xd8;
        bytes[2] = 0xff;
        bytes[3] = 0xe1;
        bytes[5] = 156;
        bytes[6] = 'E';
        bytes[7] = 'x';
        bytes[8] = 'i';
        bytes[9] = 'f';
        prefix j = p;
        j.little(8, 3);
        j.entry(10, {0x110, 2, 9}, 50);
        j.entry(22, {0x131, 2, 13}, 60);
        j.entry(34, {0x8769, 4, 1}, 74);
        for (unsigned i = 46; i < 148; ++i) j.data[i] = 0;
        j.label(50, "NIKON ZR");
        j.label(60, "Ver.02.00");
        j.little(74, 1);
        j.entry(76, {0x927c, 7, 56}, 92);
        j.label(92, "Nikon\0\x02\x11\0\0II*");
        j.little(106, 8);
        j.little(110, 2);
        j.entry(112, {4, 2, 8}, 38);
        j.entry(124, {0x1e, 3, 1}, 1);
        j.label(140, "NORMAL ");
        for (unsigned i = 0; i < 148; ++i) bytes[12 + i] = j.data[i];
        bytes[160] = bytes[179] = 0xff;
        bytes[161] = 0xc0;
        bytes[163] = 17;
        bytes[164] = 8;
        bytes[165] = dx ? 10 : 15;
        bytes[166] = dx ? 96 : 192;
        bytes[167] = dx ? 15 : 23;
        bytes[168] = dx ? 144 : 160;
        bytes[169] = bytes[183] = 3;
        bytes[180] = 0xda;
        bytes[182] = 12;
    }
    constexpr zr_burst_header view() const { return {bytes, sizeof(bytes)}; }
};
constexpr jpeg_layout full_jpg(false), small_jpg(true);

struct rig {
    zr_control c{};
    zr_burst b{};
    zr_burst_request r{ZR_BURST_FX, ZR_NEF_HE, ZR_CF_XQD, ZR_RAW_PRIMARY, 30, 300, 1, 1};
    zr_burst_limits l{UINT64_MAX, {UINT64_MAX, UINT64_MAX}, 1024, 700, 300, 30};
    zr_burst_seen o{5, {17, 19}, {6048, 4032}, ZR_NEF_HE, 30, 1, 1};
    zr_burst_job job{};
    constexpr uint64_t arm(uint64_t now = 0) { return begin(c, b, r, l, o, now); }
    constexpr bool key(zr_burst_input e, uint64_t us) { return event(b, b.generation, e, us); }
    constexpr bool push(uint32_t id, uint64_t us, uint32_t bytes = 1024) {
        return offer(b, b.generation, {us, id}, bytes, o);
    }
    constexpr bool take(uint32_t id, bool saving, bool before) {
        const auto result = next(b, b.generation, &o, job);
        if (result != (saving ? ZR_TAKE_SAVE : ZR_TAKE_RELEASE) ||
            job.before != before || job.frame.id != id || c.outstanding_lease != id ||
            next(b, b.generation, &o, job) != ZR_TAKE_NONE) return false;
        for (unsigned i = 0; i < 2; ++i) {
            if (job.files[i] != (saving ? b.plan.files[i] : 0) ||
                job.media[i] != (job.files[i] ? b.initial.media[i] : 0)) return false;
        }
        return true;
    }
    constexpr zr_burst_written receipt() const {
        zr_burst_written w{b.initial.epoch, b.generation, job.frame.time_us, job.frame.id,
                           b.initial.active, b.initial.nef, b.initial.jpeg, 1, {}};
        for (unsigned i = 0; i < 2; ++i) {
            auto &f = w.copy[i];
            f.media = job.media[i];
            if (job.files[i] & ZR_FILE_NEF) {
                f.nef_written = f.nef_read = 675;
                f.raw = (b.request.area == ZR_BURST_DX ? crop :
                         b.initial.nef == ZR_NEF_HE_STAR ? star : light).view();
            }
            if (job.files[i] & ZR_FILE_JPEG) {
                f.jpeg_written = f.jpeg_read = 278;
                f.jpeg.prefix = (b.request.area == ZR_BURST_FX ? full_jpg : small_jpg).view();
                f.jpeg.handle = uint64_t{job.frame.id} * 2 + i;
                f.jpeg.standalone = f.jpeg.decoded = 1;
            }
        }
        return w;
    }
    constexpr bool ack(const zr_burst_written *w = nullptr) {
        return finish(b, b.generation, job.frame.id, w) && !c.outstanding_lease;
    }
    constexpr bool save(uint32_t id, bool before) {
        if (!take(id, true, before)) return false;
        const auto w = receipt();
        return ack(&w);
    }
    constexpr bool drop(uint32_t id, bool before) {
        return take(id, false, before) && ack();
    }
    constexpr bool ended(zr_burst_end reason, unsigned pre, unsigned post, unsigned released,
                         unsigned failed = 0) const {
        return b.phase == ZR_FINISHED && b.end == reason && b.saved_pre == pre &&
               b.saved_post == post && b.discarded == released && b.failed == failed &&
               b.accepted == pre + post + released + failed && !held(b) &&
               c.activity == ZR_READY && !c.outstanding_lease && c.raw.state == ZR_BURST_IDLE;
    }
};

// Compare every route with independently supplied file masks and sample lengths.
constexpr bool layouts(zr_burst_nef raw, uint8_t jpeg, zr_burst_route mode,
                       uint8_t main_files, uint8_t other_files) {
    for (unsigned primary = 0; primary < 2; ++primary) {
        rig t{};
        t.r.primary = primary ? ZR_MICRO_SD : ZR_CF_XQD;
        t.r.route = mode;
        t.r.nef = t.o.nef = raw;
        t.r.jpeg = t.o.jpeg = jpeg;
        if (!jpeg) t.l.jpeg_bytes = 0;
        if (!raw) t.l.nef_bytes = 0;
        if (mode == ZR_ONE_CARD) t.o.media[1 - primary] = 0;
        if (!t.arm() || !t.push(1, 0) || !t.key(ZR_FULL_PRESS, 1) ||
            !t.push(2, 1) || !t.key(ZR_LIFT, 2) || !t.save(1, true) || !t.save(2, false) ||
            !t.ended(ZR_LIFTED, 1, 1, 0)) return false;
        for (unsigned i = 0; i < 2; ++i) {
            const unsigned mask = primary == i ? main_files : other_files;
            const unsigned budget[] = {0, 700, 300, 1000};
            const unsigned used[] = {0, 1350, 556, 1906};
            if (t.b.plan.files[i] != mask || t.b.plan.per_frame[i] != budget[mask] ||
                t.b.limits.free_bytes[i] != UINT64_MAX - used[mask]) return false;
        }
    }
    return true;
}
static_assert(layouts(ZR_NEF_NONE,    1, ZR_ONE_CARD,    2, 0));
static_assert(layouts(ZR_NEF_NONE,    1, ZR_TWO_COPIES,  2, 2));
static_assert(layouts(ZR_NEF_NONE,    1, ZR_RAW_PRIMARY, 2, 2));
static_assert(layouts(ZR_NEF_HE,      0, ZR_ONE_CARD,    1, 0));
static_assert(layouts(ZR_NEF_HE,      0, ZR_TWO_COPIES,  1, 1));
static_assert(layouts(ZR_NEF_HE,      0, ZR_RAW_PRIMARY, 1, 1));
static_assert(layouts(ZR_NEF_HE_STAR, 0, ZR_ONE_CARD,    1, 0));
static_assert(layouts(ZR_NEF_HE_STAR, 0, ZR_TWO_COPIES,  1, 1));
static_assert(layouts(ZR_NEF_HE_STAR, 0, ZR_RAW_PRIMARY, 1, 1));
static_assert(layouts(ZR_NEF_HE,      1, ZR_ONE_CARD,    3, 0));
static_assert(layouts(ZR_NEF_HE,      1, ZR_TWO_COPIES,  3, 3));
static_assert(layouts(ZR_NEF_HE,      1, ZR_RAW_PRIMARY, 1, 2));
static_assert(layouts(ZR_NEF_HE_STAR, 1, ZR_ONE_CARD,    3, 0));
static_assert(layouts(ZR_NEF_HE_STAR, 1, ZR_TWO_COPIES,  3, 3));
static_assert(layouts(ZR_NEF_HE_STAR, 1, ZR_RAW_PRIMARY, 1, 2));

struct rate_case { uint16_t fps, ms, pre; };
constexpr bool cadence(rate_case sample) {
    const auto [fps, ms, pre] = sample;
    for (unsigned dx = 0; dx < 2; ++dx) {
        rig t{};
        t.r.nef = t.o.nef = ZR_NEF_NONE;
        t.l.nef_bytes = 0;
        t.r.area = dx ? ZR_BURST_DX : ZR_BURST_FX;
        t.r.fps = t.o.fps = fps;
        t.r.pre_ms = ms;
        t.o.active = dx ? zr_size{3984, 2656} : zr_size{6048, 4032};
        t.l.slots = static_cast<uint16_t>(pre + 2);
        if (!dx && fps == 120) {
            if (t.arm()) return false;
            continue;
        }
        if (t.arm() != 1 || t.b.plan.history != pre ||
            t.b.plan.needed_pool != (uint64_t{pre} + 3U) * 1024U) return false;
        for (unsigned i = 1; i <= pre; ++i)
            if (!t.push(i, uint64_t{i} * 100U)) return false;
        if (pre) {
            if (!t.push(pre + 1U, 13000) || t.push(130, 13001) || !t.take(1, false, true) ||
                t.job.frame.time_us != 100 || t.push(131, 13002) || !t.ack()) return false;
        } else if (t.push(1, 500)) return false;
        if (!t.key(ZR_FULL_PRESS, 14000) || !t.push(140, 14000) ||
            !t.push(141, 14001) || t.push(142, 14002)) return false;
        for (unsigned i = 2; i <= pre + 1U; ++i)
            if (!t.save(i, true)) return false;
        if (!t.save(140, false) || !t.save(141, false) ||
            !t.ended(ZR_BUFFER_LIMIT, pre, 2, pre ? 1U : 0U)) return false;
    }
    return true;
}
static_assert(cadence({15, 0, 0}) && cadence({30, 0, 0}) && cadence({60, 0, 0}) && cadence({120, 0, 0}));
static_assert(cadence({15, 300, 5}) && cadence({15, 1000, 15}));
static_assert(cadence({30, 300, 9}) && cadence({30, 1000, 30}));
static_assert(cadence({60, 300, 18}) && cadence({60, 1000, 60}));
static_assert(cadence({120, 300, 36}) && cadence({120, 1000, 120}));

constexpr bool standby(uint64_t origin) {
    rig t{};
    if (!t.arm(origin) || !t.key(ZR_TICK, origin + 59999999) || t.b.phase != ZR_HALF_PRESS ||
        !t.key(ZR_TICK, origin + 60000000) || t.b.phase != ZR_HALF_WARNING ||
        !t.push(1, origin + 89999998) || !t.push(2, origin + 89999999) ||
        !t.key(ZR_TICK, origin + 90000000) || t.b.phase != ZR_HALF_EXPIRED ||
        t.push(3, origin + 90000001) || t.arm(origin + 90000002) ||
        !t.drop(1, true) || !t.key(ZR_FULL_PRESS, origin + 90000002) ||
        !t.push(4, origin + 90000002) || !t.drop(2, true) ||
        !t.key(ZR_LIFT, origin + 90000003) || !t.save(4, false) ||
        !t.ended(ZR_LIFTED, 0, 1, 2)) return false;
    return t.arm(origin + 90000004) == 2 && t.b.phase == ZR_HALF_PRESS &&
           t.push(1, origin + 90000005) && t.key(ZR_LIFT, origin + 90000006) &&
           t.drop(1, true) && t.ended(ZR_LIFTED, 0, 0, 1);
}
static_assert(standby(0) && standby(UINT64_MAX - 90000006));
constexpr bool trigger_boundary(bool expires) {
    rig t{};
    const uint64_t time = expires ? 90000000 : 89999999;
    // No ticks between half-press and the full press.
    if (!t.arm() || !t.push(1, time - 300001) || !t.push(2, time - 300000) ||
        !t.push(3, time - 1) || !t.key(ZR_FULL_PRESS, time) ||
        t.key(ZR_FULL_PRESS, time) || !t.push(4, time) || !t.key(ZR_LIFT, time) ||
        !t.drop(1, true)) return false;
    if (expires) {
        if (!t.drop(2, true) || !t.drop(3, true)) return false;
    } else if (!t.save(2, true) || !t.save(3, true)) return false;
    return t.save(4, false) && t.ended(ZR_LIFTED, expires ? 0U : 2U, 1, expires ? 3U : 1U);
}
static_assert(trigger_boundary(false) && trigger_boundary(true));
constexpr bool post_time(uint8_t seconds, bool ticks) {
    rig t{};
    const uint64_t trigger = UINT64_MAX - uint64_t{seconds} * 1000000;
    t.r.post_seconds = seconds;
    t.r.pre_ms = 0;
    if (!t.arm() || !t.key(ZR_TICK, trigger) || t.b.phase != ZR_HALF_PRESS ||
        !t.key(ZR_FULL_PRESS, trigger) || !t.push(1, trigger) ||
        !t.push(2, UINT64_MAX - 1) || !t.take(1, true, false)) return false;
    const auto w = t.receipt();
    if (ticks && !t.key(ZR_TICK, UINT64_MAX)) return false;
    return !t.push(3, UINT64_MAX) && t.b.phase == ZR_DRAINING && t.ack(&w) &&
           t.save(2, false) && t.ended(ZR_POST_LIMIT, 0, 2, 0);
}
static_assert(post_time(1, false) && post_time(1, true));
static_assert(post_time(2, false) && post_time(2, true));
static_assert(post_time(3, false) && post_time(3, true));

constexpr bool wrap() {
    rig t{};
    t.r.nef = t.o.nef = ZR_NEF_NONE;
    t.l.nef_bytes = 0;
    t.r.post_seconds = 0;
    t.r.pre_ms = 0;
    t.l.slots = 360;
    if (!t.arm() || !t.key(ZR_FULL_PRESS, 1)) return false;
    // Max allows a moving queue beyond three seconds. Advance its head
    // before filling to the physical end and wrapping to the first slot.
    for (unsigned i = 1; i <= 377; ++i) {
        if (!t.push(i, uint64_t{i} * 33333U)) return false;
        if (i <= 17 && !t.save(i, false)) return false;
        if ((i < 377) != (t.b.phase == ZR_PRESSED)) return false;
    }
    if (t.b.count != 360 || t.b.first != 17 || t.push(378, 13000000)) return false;
    for (unsigned i = 18; i <= 377; ++i)
        if (!t.save(i, false)) return false;
    return t.ended(ZR_BUFFER_LIMIT, 0, 377, 0);
}
static_assert(wrap());

constexpr bool during_eviction() {
    rig t{};
    t.r.fps = t.o.fps = 15;
    t.l.slots = 7;
    if (!t.arm()) return false;
    for (unsigned i = 1; i <= 6; ++i)
        if (!t.push(i, i)) return false;
    if (!t.take(1, false, true) || !t.key(ZR_FULL_PRESS, 7) ||
        !t.push(7, 7) || t.push(8, 8) || t.b.end != ZR_BUFFER_LIMIT ||
        !t.ack() || !t.take(2, true, true)) return false;
    const auto w = t.receipt();
    if (!t.key(ZR_CANCEL, 8) || !t.ack(&w) || t.c.activity != ZR_FAST_STILLS) return false;
    for (unsigned i = 3; i <= 7; ++i)
        if (!t.drop(i, i != 7)) return false;
    return t.ended(ZR_CANCELLED, 1, 0, 6);
}
static_assert(during_eviction());

constexpr bool capacity() {
    rig t{};
    zr_burst_plan p{};
    t.l.slots = 9;
    if (estimate(t.r, t.l, p)) return false;
    t.l.slots = 370;
    if (estimate(t.r, t.l, p)) return false;
    t.l.slots = 10;
    t.l.pool_bytes = 11263;
    if (estimate(t.r, t.l, p)) return false;
    t.l.pool_bytes = 11264;
    if (!estimate(t.r, t.l, p) || p.needed_pool != 11264) return false;
    t.l.lease_bytes = t.l.nef_bytes = t.l.jpeg_bytes = UINT32_MAX;
    t.r.route = ZR_TWO_COPIES;
    t.l.pool_bytes = UINT64_MAX;
    if (!estimate(t.r, t.l, p) || p.needed_pool != 47244640245ULL ||
        p.per_frame[0] != 8589934590ULL || p.per_frame[1] != 8589934590ULL) return false;
    t.l.free_bytes[0] = 8589934589ULL;
    if (estimate(t.r, t.l, p)) return false;
    t.l.free_bytes[0] = 8589934590ULL;
    t.l.free_bytes[1] = 8589934589ULL;
    if (estimate(t.r, t.l, p)) return false;
    t.l.free_bytes[1] = 8589934590ULL;
    if (!t.arm() || !t.key(ZR_FULL_PRESS, 1) || !t.push(1, 1, UINT32_MAX) ||
        !t.push(2, 2) || !t.take(1, true, false)) return false;
    auto w = t.receipt();
    for (auto &f : w.copy) {
        f.raw = wide.view();
        f.nef_written = f.nef_read = UINT32_MAX;
        f.jpeg_written = f.jpeg_read = UINT32_MAX;
    }
    return t.ack(&w) && !t.b.limits.free_bytes[0] && !t.b.limits.free_bytes[1] &&
           t.drop(2, false) && t.ended(ZR_MEDIA_LIMIT, 0, 1, 1);
}
static_assert(capacity());

constexpr bool card_budget(bool second, bool exactly, bool lifted) {
    rig t{};
    const unsigned i = second ? 1U : 0U;
    t.l.free_bytes[i] = (second ? 578U : 1375U) - (exactly ? 0U : 1U);
    if (!t.arm() || !t.push(1, 1) || !t.key(ZR_FULL_PRESS, 2) ||
        !t.push(2, 2) || (lifted && !t.key(ZR_LIFT, 3)) || !t.save(1, true)) return false;
    if (exactly)
        return t.save(2, false) && t.ended(lifted ? ZR_LIFTED : ZR_MEDIA_LIMIT, 1, 1, 0);
    return t.drop(2, false) && t.ended(ZR_MEDIA_LIMIT, 1, 0, 1);
}
static_assert(card_budget(true, true, true) && card_budget(true, false, true));
static_assert(card_budget(true, true, false) && card_budget(true, false, false));
static_assert(card_budget(false, true, true) && card_budget(false, false, true));
static_assert(card_budget(false, true, false) && card_budget(false, false, false));

constexpr bool config_rejects() {
    rig a{};
    const auto mode = a.r;
    const auto limits = a.l;
    zr_burst_plan untouched{};
    untouched.history = 321;
    auto refuse = [&]() constexpr {
        const bool ok = !estimate(a.r, a.l, untouched) && untouched.history == 321 && !a.arm() &&
                        !a.c.generation && !a.b.self && a.c.activity == ZR_READY;
        a.r = mode;
        a.l = limits;
        return ok;
    };
    a.r.area = static_cast<zr_burst_area>(0);
    if (!refuse()) return false;
    a.r.nef = static_cast<zr_burst_nef>(3);
    if (!refuse()) return false;
    a.r.route = static_cast<zr_burst_route>(0);
    if (!refuse()) return false;
    a.r.jpeg = 2;
    if (!refuse()) return false;
    a.r.jpeg = 0;
    a.r.nef = ZR_NEF_NONE;
    a.l.jpeg_bytes = a.l.nef_bytes = 0;
    if (!refuse()) return false;
    a.r.fps = 24;
    a.r.pre_ms = 0;
    if (!refuse()) return false;
    a.r.pre_ms = 500;
    if (!refuse()) return false;
    a.r.post_seconds = 4;
    if (!refuse()) return false;
    a.l.lease_bytes = 0;
    if (!refuse()) return false;
    a.l.nef_bytes = 0;
    if (!refuse()) return false;
    a.l.jpeg_bytes = 0;
    if (!refuse()) return false;
    a.r.jpeg = 0;
    if (!refuse()) return false;
    a.r.nef = ZR_NEF_NONE;
    return refuse();
}
static_assert(config_rejects());

constexpr bool lifetime() {
    rig a{};
    for (unsigned n = 1; n <= ZR_RECORDING_D65; ++n) {
        a.c.activity = static_cast<zr_activity>(n);
        if (a.arm()) return false;
    }
    a.c.activity = ZR_READY;
    a.c.outstanding_lease = 4;
    if (a.arm()) return false;
    a.c.outstanding_lease = 0;
    a.c.raw.state = ZR_BURST_FROZEN;
    if (a.arm()) return false;
    a.c.raw.state = ZR_BURST_IDLE;
    a.c.raw.count = 1;
    if (a.arm()) return false;
    a.c.raw.count = 0;
    zr_control other{};
    if (a.arm(10) != 1 || a.arm(11) || a.push(1, 9) || a.push(0, 10) ||
        !a.push(2, 10) || a.push(2, 11) || a.push(1, 11) || a.push(3, 10) ||
        a.key(ZR_FULL_PRESS, 9) || a.key(static_cast<zr_burst_input>(0), 10) ||
        !a.key(ZR_TICK, 13) || a.push(3, 12) || !a.key(ZR_FULL_PRESS, 13)) return false;
    auto copy = a.b;
    if (valid_session(copy, 1) || begin(other, a.b, a.r, a.l, a.o, 0) ||
        !a.take(2, true, true)) return false;
    auto file = a.receipt();
    if (finish(a.b, 2, 2, &file) || finish(a.b, 1, 1, &file) ||
        !a.key(ZR_LIFT, 13) || !a.ack(&file) || a.ack(&file) ||
        !a.ended(ZR_LIFTED, 1, 0, 0) || begin(other, a.b, a.r, a.l, a.o, 0)) return false;
    if (a.arm(14) != 2 || !a.push(2, 15) || event(a.b, 1, ZR_LIFT, 16) ||
        offer(a.b, 1, {16, 3}, 1024, a.o) || !a.key(ZR_FULL_PRESS, 16) ||
        next(a.b, 1, &a.o, a.job) != ZR_TAKE_NONE || !a.take(2, true, true) ||
        finish(a.b, 1, 2, &file) || complete(a.b, file)) return false;
    file = a.receipt();
    if (!a.ack(&file) ||
        !a.key(ZR_LIFT, 17) || !a.ended(ZR_LIFTED, 1, 0, 0)) return false;
    a.c.generation = UINT64_MAX - 1;
    return a.arm(18) == UINT64_MAX && a.push(UINT32_MAX, 19) && !a.push(1, 20) &&
           a.key(ZR_CANCEL, 21) && a.drop(UINT32_MAX, true) && !a.arm(22);
}
static_assert(lifetime());

constexpr bool lost_ack(unsigned fault) {
    rig t{};
    if (!t.arm(23) || !t.push(1, 28) || !t.push(2, 29) || !t.key(ZR_FULL_PRESS, 30) ||
        !t.push(3, 31) || !t.push(4, 32) || !t.save(1, true) || !t.take(2, true, true)) return false;
    auto w = t.receipt();
    switch (fault) {
    case 0: w.epoch++; break;
    case 1: w.session++; break;
    case 2: w.captured_us++; break;
    case 3: w.frame++; break;
    case 4: w.active.h--; break;
    case 5: w.active.w--; break;
    case 6: w.nef = ZR_NEF_HE_STAR; break;
    case 7: w.jpeg = 0; break;
    case 8: w.committed = 2; break;
    case 9: w.copy[0].media++; break;
    case 10: w.copy[1].media++; break;
    case 11: w.copy[0].nef_written++; break;
    case 12: w.copy[1].jpeg_read--; break;
    case 13: w.copy[1].jpeg_written = w.copy[1].jpeg_read = 301; break;
    case 14: w.copy[1].jpeg_written = w.copy[1].jpeg_read = 0; break;
    case 15: w.copy[0].raw = {}; break;
    case 16: w.copy[0].raw = star.view(); break;
    case 17: w.copy[0].raw = crop.view(); break;
    case 18: w.copy[0].raw.size = 91; break;
    case 19: w.copy[0].raw.data = nullptr; break;
    case 20: w.copy[1].raw = light.view(); break;
    case 21: w.copy[0].jpeg = w.copy[1].jpeg; break;
    case 22: w.copy[1].jpeg.prefix = small_jpg.view(); break;
    case 23: w.copy[1].jpeg.prefix.size--; break;
    case 24: w.copy[1].jpeg.prefix.data = nullptr; break;
    case 25: w.copy[1].jpeg.handle = 0; break;
    case 26: w.copy[1].jpeg.standalone = 0; break;
    case 27: w.copy[1].jpeg.decoded = 0; break;
    case 28: w.copy[0].jpeg_read = w.copy[0].jpeg_written = 231; break;
    case 29: w.copy[1].nef_written = w.copy[1].nef_read = 675; break;
    case 30: w.copy[0].nef_written = w.copy[0].nef_read = 676; break;
    case 31: w.copy[1].jpeg.handle = 3; break;
    case 32: w.copy[0].raw.size = 676; break;
    case 33: w.copy[0].nef_read = w.copy[0].nef_written = 0; break;
    default: break;
    }
    if (!t.ack(fault == 34 ? nullptr : &w) || t.b.end != ZR_WRITE_FAILED ||
        t.push(5, 33) || !t.take(3, false, false) || t.ack(&w) ||
        !t.ack() || !t.drop(4, false)) return false;
    return t.ended(ZR_WRITE_FAILED, 1, 0, 2, 1) && t.b.last_saved == 1;
}
constexpr bool failures() {
    for (unsigned i = 0; i <= 34; ++i)
        if (!lost_ack(i)) return false;
    return true;
}
static_assert(failures());

constexpr bool changed_mode(unsigned what) {
    rig t{};
    const auto original = t.o;
    auto &o = t.o;
    switch (what) {
    case 0: o.epoch++; break;
    case 1: o.media[0]++; break;
    case 2: o.media[1]++; break;
    case 3: o.active.w--; break;
    case 4: o.active.h--; break;
    case 5: o.nef = ZR_NEF_HE_STAR; break;
    case 6: o.fps = 60; break;
    case 7: o.jpeg = 0; break;
    case 8: o.sdr = 0; break;
    case 9: o.media[1] = o.media[0]; break;
    case 10: o.epoch = 0; break;
    case 11: o.media[0] = 0; break;
    case 12: o.media[1] = 0; break;
    default: return false;
    }
    const auto changed = o;
    if (what >= 3 && t.arm()) return false;
    o = original;
    if (!t.arm() || !t.push(1, 1)) return false;
    o = changed;
    if (t.push(2, 2) || !t.drop(1, true) || !t.ended(ZR_MODE_CHANGED, 0, 0, 1)) return false;
    o = original;
    if (!t.arm() || !t.push(1, 1) || !t.key(ZR_FULL_PRESS, 2) ||
        !t.push(2, 2) || !t.key(ZR_LIFT, 3)) return false;
    o = changed;
    return t.drop(1, true) && t.drop(2, false) && t.ended(ZR_MODE_CHANGED, 0, 0, 2);
}
constexpr bool drift() {
    for (unsigned i = 0; i < 13; ++i)
        if (!changed_mode(i)) return false;
    rig t{};
    if (!t.arm() || t.push(1, 1, 0) || !t.ended(ZR_MODE_CHANGED, 0, 0, 0) ||
        !t.arm() || t.push(1, 1, 1025) || !t.ended(ZR_MODE_CHANGED, 0, 0, 0)) return false;
    return t.arm() && t.key(ZR_FULL_PRESS, 1) && t.push(1, 1) &&
           next(t.b, t.b.generation, nullptr, t.job) == ZR_TAKE_RELEASE &&
           t.ack() && t.ended(ZR_MODE_CHANGED, 0, 0, 1);
}
static_assert(drift());

constexpr bool pick() {
    rig t{};
    t.r.area = ZR_BURST_DX;
    t.o.active = {3984, 2656};
    if (!t.arm() || !t.push(1, 0) || !t.key(ZR_FULL_PRESS, 1) || !t.push(2, 2) ||
        !t.key(ZR_LIFT, 2) || !t.save(1, true) || !t.save(2, false) ||
        !t.ended(ZR_LIFTED, 1, 1, 0)) return false;
    const zr_photo p{ZR_NEF_JPEG, 19, 5, 278, 1, 1};
    if (selected(t.b, 1, 2, p)) return false;
    t.c.activity = ZR_PLAYBACK;
    if (selected(t.b, 1, 2, p)) return false;
    ++t.c.generation;
    if (!selected(t.b, 1, 2, p) || selected(t.b, 1, 1, p) || selected(t.b, 2, 2, p))
        return false;
    auto reject = [&](zr_photo other) constexpr { return !selected(t.b, 1, 2, other); };
    if (!reject({ZR_JPEG, 19, 5, 278, 1, 1}) || !reject({ZR_NEF_JPEG, 17, 5, 278, 1, 1}) ||
        !reject({ZR_NEF_JPEG, 19, 3, 278, 1, 1}) || !reject({ZR_NEF_JPEG, 19, 5, 279, 1, 1}) ||
        !reject({ZR_NEF_JPEG, 19, 5, 278, 0, 1}) || !reject({ZR_NEF_JPEG, 19, 5, 278, 1, 0}))
        return false;
    t.b.end = ZR_CANCELLED;
    if (!reject(p)) return false;
    t.b.end = ZR_MEDIA_LIMIT;
    if (!reject(p)) return false;
    t.b.end = ZR_WRITE_FAILED;
    if (!reject(p)) return false;
    t.b.end = ZR_POST_LIMIT;
    if (!selected(t.b, 1, 2, p)) return false;
    t.b.end = ZR_BUFFER_LIMIT;
    if (!selected(t.b, 1, 2, p)) return false;
    ++t.c.generation;
    return reject(p);
}
static_assert(pick());

constexpr bool raw_guards() {
    const zr_burst_request r{ZR_BURST_FX, ZR_NEF_HE, ZR_CF_XQD, ZR_ONE_CARD, 30, 300, 1, 0};
    auto ok = [&](const prefix &h) constexpr { return raw_file::acceptable(h.view(), 675, r); };
    zr_burst_raw_info info{};
    if (!ok(light) || ok(star) || ok(crop) || raw_file::inspect({nullptr, 336}, 675, info) ||
        raw_file::inspect(light.view(), 335, info) || raw_file::inspect(light.view(), 674, info) ||
        raw_file::inspect(light.view(), 676, info)) return false;
    auto h = light;
    h.little(288, 2);
    if (!ok(h)) return false;
    // Every field below is necessary for the subset understood here.
    constexpr unsigned checked[] = {
        0, 4, 8, 10, 12, 14, 18, 22, 24, 26, 30, 34, 36, 38, 42, 46, 48, 50, 54,
        64, 72, 74, 78, 79, 80, 81, 82, 83, 92, 112, 114, 122, 134, 146, 158, 170,
        182, 194, 206, 218, 230, 240, 242, 244, 246, 250, 260, 270, 274, 278, 280,
        288, 292, 296, 300, 308, 318
    };
    for (const auto off : checked) {
        h = light;
        h.data[off] = 255;
        if (ok(h)) return false;
    }
    constexpr unsigned offsets[] = {4, 18, 30, 42, 54, 92, 134, 146, 194, 230, 246, 250, 274, 300};
    for (const auto off : offsets) {
        h = light;
        h.little(off, UINT32_MAX);
        if (ok(h)) return false;
    }
    h = light;
    h.little(300, 0);
    if (ok(h)) return false;
    h = light;
    h.little(194, 326);
    h.little(230, 349);
    if (ok(h)) return false;
    h = light;
    h.little(92, 80);
    if (ok(h)) return false;
    h = light;
    h.entry(46, {0x110, 2, 9}, 64);
    uint32_t model = 0;
    return !raw_file::tag(h.view(), 8, {0x110, 2, 9}, model);
}
static_assert(raw_guards());
constexpr bool header_lengths() {
    for (unsigned i = 0; i < sizeof(light.data); ++i) {
        zr_burst_raw_info info{};
        if (raw_file::inspect({light.data, i}, 675, info)) return false;
    }
    for (unsigned i = 0; i < sizeof(full_jpg.bytes); ++i) {
        jpeg_file::frame info{};
        if (jpeg_file::scan({full_jpg.bytes, i}, 278, info)) return false;
    }
    return true;
}
static_assert(header_lengths());
constexpr bool jpeg_guards() {
    auto ok = [](const jpeg_layout &h) constexpr {
        return jpeg_file::acceptable({h.view(), 1, 1, 1}, 278, {6048, 4032});
    };
    if (!ok(full_jpg) || ok(small_jpg)) return false;
    constexpr unsigned checked[] = {
        0, 1, 2, 3, 4, 5, 6, 12, 16, 20, 22, 30, 34, 42, 46, 54, 62, 72, 77,
        86, 88, 96, 104, 114, 118, 122, 124, 132, 136, 152,
        160, 161, 163, 164, 165, 166, 167, 168, 169, 179, 180, 182, 183
    };
    auto j = full_jpg;
    for (const auto at : checked) {
        j = full_jpg;
        ++j.bytes[at];
        if (ok(j)) return false;
    }
    j = full_jpg;
    j.bytes[144] = 2;
    if (!ok(j)) return false;
    j.bytes[144] = 4;
    if (ok(j)) return false;
    j = full_jpg;
    j.bytes[5] = 1;
    if (ok(j)) return false;
    jpeg_file::frame info{};
    return !jpeg_file::scan(full_jpg.view(), 195, info) &&
           !jpeg_file::scan(full_jpg.view(), 192, info) &&
           !jpeg_file::scan({nullptr, 193}, 278, info);
}
static_assert(jpeg_guards());

constexpr bool post_sequence() {
    rig t{};
    if (!t.arm() || !t.push(3, 28) || !t.key(ZR_FULL_PRESS, 28) ||
        t.push(4, 28) || t.push(3, 29) || !t.push(4, 29) ||
        t.push(4, 30) || t.push(5, 29) || !t.push(5, 30)) return false;
    return t.key(ZR_LIFT, 30) && t.save(3, true) && t.save(4, false) && t.save(5, false) &&
           t.ended(ZR_LIFTED, 1, 2, 0);
}
static_assert(post_sequence());
static_assert(lengths(true, 42, 42, 42) && lengths(false, 0, 0, 42) &&
              !lengths(true, 0, 0, 42) && !lengths(false, 4, 4, 42) &&
              !lengths(true, 4, 5, 42) && !lengths(true, 5, 4, 42) &&
              !lengths(true, 43, 43, 42));
constexpr bool old_or_invalid() {
    const zr_burst_request r{ZR_BURST_FX, ZR_NEF_HE, ZR_CF_XQD, ZR_ONE_CARD, 30, 300, 1, 0};
    auto h = light;
    h.label(74, "Ver.01.11");
    zr_burst_raw_info note{};
    if (!raw_file::inspect(h.view(), 675, note) || note.software != 111 ||
        raw_file::acceptable(h.view(), 675, r)) return false;
    auto j = full_jpg;
    j.bytes[77] = '1';
    if (jpeg_file::acceptable({j.view(), 1, 1, 1}, 278, {6048, 4032})) return false;
    uint8_t extra[194]{};
    for (unsigned i = 0; i < 193; ++i) extra[i] = full_jpg.bytes[i];
    extra[182] = 13;
    jpeg_file::frame info{};
    return !jpeg_file::scan({extra, sizeof(extra)}, 278, info);
}
static_assert(old_or_invalid());
} // namespace burst_checks
