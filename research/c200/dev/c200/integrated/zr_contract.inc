// Compile-time contracts only. Numbers here are examples, not camera capabilities.
constexpr bool mode_cases() {
    zr_video_request r{ZR_SLOG3_CINE, ZR_BASE_LOW, 1, 1, 7, 11, ZR_GAIN_CODES};
    zr_observed a{7, ZR_PATH_H265_10_RECORD, ZR_LINEAR_RWG_Q20,
                  ZR_SLOG3_CINE_420_FULL_CENTER_BT709,
                  {6048, 4032}, {6048, 4032}, {6048, 4032},
                  {{11, 7, ZR_ISO_HEVC10}, 42, ZR_ISO_BASE_READBACK, ZR_ISO_STANDBY,
                   {1, 2}, 1, 0, ZR_ISO_HELD, 0, 0}, 1, 0};
    if (!compatible(r, a) || !stable(r, a, a)) return false;
    auto b = a;
    b.sampled.h = 3402;
    if (compatible(r, b) || stable(r, a, b)) return false;
    b.master.h = 3402;
    if (compatible(r, b)) return false;
    r.full_height = 0;
    if (!compatible(r, b) || stable(r, a, b)) return false;
    b = a;
    b.master.w = 6047;
    if (compatible(r, b)) return false;
    b = a;
    r.gain_output = ZR_GAIN_Q16;
    if (compatible(r, b)) return false;
    b.isp_accepts_gain_q16 = 2;
    if (compatible(r, b)) return false;
    b.isp_accepts_gain_q16 = 1;
    if (!compatible(r, b) || stable(r, b, a)) return false;
    r.gain_output = ZR_GAIN_CODES;
    b = a;
    b.simultaneous_taps = 0;
    if (compatible(r, b) || stable(r, a, b)) return false;
    b = a;
    b.iso.lock = ZR_ISO_FREE;
    if (stable(r, a, b)) return false;
    b = a;
    b.format_id = 9;
    if (compatible(r, b) || stable(r, a, b)) return false;
    b = a;
    b.source = ZR_LOG3G10_RGB;
    if (compatible(r, b)) return false;
    b = a;
    b.sink = ZR_SLOG3_CINE_RGB10_FULL;
    if (compatible(r, b)) return false;
    b = a;
    b.path = ZR_PATH_RAW;
    if (compatible(r, b)) return false;
    r.colour = ZR_KEEP_STOCK;
    if (observed_mode(r, b, ZR_ISO_STANDBY)) return false; // stale HEVC caps, now RAW
    b.iso.mode.codec = ZR_ISO_R3D_NE;
    b.iso.supported = {800, 6400};
    b.iso.observed_base = 800;
    if (!observed_mode(r, b, ZR_ISO_STANDBY)) return false;
    b.iso.mode.format_id = 8;
    if (observed_mode(r, b, ZR_ISO_STANDBY)) return false;
    b.iso.mode.format_id = 7;
    ++b.iso.mode.epoch;
    if (observed_mode(r, b, ZR_ISO_STANDBY)) return false;
    r.base = ZR_BASE_KEEP;
    b.iso = {};
    if (!observed_mode(r, b, ZR_ISO_STANDBY)) return false;
    b.path = ZR_PATH_HDMI;
    if (compatible(r, b)) return false;
    b.path = ZR_PATH_VIEWFINDER;
    if (compatible(r, b)) return false;
    b.path = ZR_PATH_UNVERIFIED;
    return !compatible(r, b);
}
constexpr bool frame_cases() {
    zr_control c{};
    c.activity = ZR_RECORDING;
    c.generation = 4;
    c.frame = 9;
    c.progress.open = 1;
    c.initial.master = {6, 4};
    c.initial.sampled = {6, 4};
    c.request.dual_readout = 1;
    c.route = ZR_LOG_APPLY_CINE;
    if (review(c, 1) || ready(&c, 4, 9)) return false;
    c.progress.colour_rows = 4;
    if (ready(&c, 4, 9)) return false;
    c.progress.merged_planes = 8;
    c.progress.colour_rows = 2;
    if (ready(&c, 4, 9)) return false;
    c.progress.colour_rows = 4;
    if (ready(&c, 3, 9) || ready(&c, 4, 8) || !ready(&c, 4, 9)) return false;
    flush(c);
    if (ready(&c, 4, 9) || available(&c, ZR_READY) || review(c, 1)) return false;
    c.activity = ZR_PREROLL;
    c.outstanding_lease = 5;
    drained(c);
    if (available(&c, ZR_READY) || review(c, 1)) return false;
    c.outstanding_lease = 0;
    drained(c);
    if (!review(c, 1) || !available(&c, ZR_PLAYBACK) || review(c, 1)) return false;
    c.activity = ZR_SHARING;
    if (review(c, 0) || available(&c, ZR_READY) || available(&c, ZR_PLAYBACK)) return false;
    c.generation = UINT64_MAX;
    c.activity = ZR_READY;
    return !available(&c, ZR_READY);
}
constexpr bool plane_cases() {
    zr_frame_progress p{};
    zr_readout a{9, 100, 1000, 0, 0, 3, ZR_TAP_LOW, ZR_SITE_R, nullptr};
    // The first accepted plane establishes the exposure and Bayer order.
    for (unsigned j = 0; j < 8; ++j) {
        a.row = j / 2;
        a.column = j % 2;
        a.site = static_cast<zr_site>((j % 4) + 1);
        if (!in_order(p, {6, 4}, a)) return false;
        accept_plane(p, a);
        if (in_order(p, {6, 4}, a)) return false;
    }
    p.merged_planes = 7;
    ++a.integration;
    if (in_order(p, {6, 4}, a)) return false;
    --a.integration;
    a.site = ZR_SITE_GB;
    return !in_order(p, {6, 4}, a);
}
constexpr bool serial_cases() {
    zr_control c{};
    c.last_iso_serial = 2;
    zr_video_request r{};
    r.base = ZR_BASE_HIGH;
    zr_observed o{};
    for (uint64_t i = 0; i < 4; ++i) {
        o.iso.serial = i;
        if (newer(c, r, o) != (i > 2)) return false;
    }
    r.base = ZR_BASE_KEEP;
    o.iso.serial = 0;
    return newer(c, r, o);
}
constexpr bool movie_base_cases() {
    constexpr zr_video_request r{ZR_SLOG3_CINE, ZR_BASE_HIGH, 0, 0, 9, 5, ZR_GAIN_CODES};
    constexpr zr_observed a{9, ZR_PATH_H265_10_RECORD, ZR_LINEAR_RWG_Q20,
                            ZR_SLOG3_CINE_420_FULL_CENTER_BT709,
                            {12, 8}, {12, 6}, {12, 6},
                            {{5, 9, ZR_ISO_HEVC10}, 6, ZR_ISO_BASE_READBACK, ZR_ISO_STANDBY,
                             {1, 2}, 2, 0, ZR_ISO_HELD, 0, 0}, 0, 0};
    auto b = a;
    if (!observed_mode(r, a, ZR_ISO_STANDBY) || observed_mode(r, a, ZR_ISO_ROLLING)) return false;
    ++b.iso.serial;
    b.iso.phase = ZR_ISO_ROLLING;
    if (!stable(r, a, b) || !observed_mode(r, b, ZR_ISO_ROLLING)) return false;
    b.iso.origin = ZR_ISO_VALUE_OR_MARK;
    if (observed_mode(r, b, ZR_ISO_ROLLING)) return false;
    b.iso.origin = ZR_ISO_BASE_READBACK;
    b.iso.lock = ZR_ISO_FREE;
    if (observed_mode(r, b, ZR_ISO_ROLLING)) return false;
    b.iso.lock = ZR_ISO_HELD;
    ++b.iso.mode.epoch;
    if (observed_mode(r, b, ZR_ISO_ROLLING) || stable(r, a, b)) return false;
    --b.iso.mode.epoch;
    b.iso.observed_base = b.iso.supported.low;
    return !observed_mode(r, b, ZR_ISO_ROLLING) && !stable(r, a, b);
}
constexpr bool view_epoch_cases() {
    zr_control c{};
    if (!preview_allowed(c) || c.generation != 1 || !review(c, 1) || c.generation != 2 ||
        !preview_allowed(c) || c.generation != 3 || !review(c, 0) || c.generation != 4 ||
        review(c, 0) || c.generation != 4) return false;
    c.activity = ZR_SHARING;
    if (preview_allowed(c) || c.generation != 4) return false;
    c.generation = UINT64_MAX;
    c.activity = ZR_PLAYBACK;
    return preview_allowed(c) && review(c, 0) && c.generation == UINT64_MAX;
}
static_assert(view_epoch_cases());
static_assert(movie_base_cases());
static_assert(serial_cases());
constexpr bool settings_change_cases() {
    zr_words draft{};
    for (unsigned i = 0; i <= ZR_RECORDING_D65; ++i) {
        zr_control c{};
        c.activity = static_cast<zr_activity>(i);
        c.generation = 71;
        c.words = &draft;
        const bool idle = c.activity == ZR_READY || c.activity == ZR_PLAYBACK;
        if (discard_language(c) != idle || c.activity != static_cast<zr_activity>(i) ||
            c.words != (idle ? nullptr : &draft) || c.generation != (idle ? 72 : 71))
            return false;
    }
    zr_control c{};
    c.generation = UINT64_MAX;
    c.words = &draft;
    return discard_language(c) && !c.words && c.generation == UINT64_MAX;
}
static_assert(settings_change_cases());
static_assert(mode_cases());
static_assert(frame_cases());
static_assert(plane_cases());
constexpr bool gain_route_cases() {
    zr_control c{};
    c.activity = ZR_RECORDING;
    c.generation = 4;
    c.frame = 7;
    c.progress.open = 1;
    c.initial.sampled = {6, 2};
    c.route = ZR_LOG_STOCK;
    c.request.dual_readout = 1;
    c.request.gain_output = ZR_GAIN_Q16;
    zr_readout a{7, 30, 10000, 0, 0, 3, ZR_TAP_LOW, ZR_SITE_B, nullptr};
    if (admit_plane(&c, 3, a, ZR_GAIN_Q16) || admit_plane(&c, 4, a, ZR_GAIN_CODES) ||
        admit_plane(nullptr, 4, a, ZR_GAIN_Q16)) return false;
    for (unsigned i = 0; i < 4; ++i) {
        a.row = i / 2;
        a.column = i % 2;
        a.site = static_cast<zr_site>(4U - i);
        if (!admit_plane(&c, 4, a, ZR_GAIN_Q16) || admit_plane(&c, 4, a, ZR_GAIN_CODES) ||
            ready(&c, 4, 7)) return false;
        accept_plane(c.progress, a);
        if (admit_plane(&c, 4, a, ZR_GAIN_Q16)) return false;
    }
    if (!ready(&c, 4, 7) || c.progress.integration != 30 || c.progress.first_site != ZR_SITE_B)
        return false;
    c.progress.merged_planes = 0;
    ++c.frame;
    a.row = a.column = 0;
    a.site = ZR_SITE_B;
    ++a.frame;
    if (admit_plane(&c, 4, a, ZR_GAIN_Q16)) return false; // same exposure as last frame
    a.integration = 0;
    if (admit_plane(&c, 4, a, ZR_GAIN_Q16)) return false;
    a.integration = 31;
    a.site = ZR_SITE_R;
    if (admit_plane(&c, 4, a, ZR_GAIN_Q16)) return false; // changed phase
    a.site = ZR_SITE_B;
    if (!admit_plane(&c, 4, a, ZR_GAIN_Q16)) return false;
    c.request.gain_output = ZR_GAIN_CODES;
    if (admit_plane(&c, 4, a, ZR_GAIN_Q16) || !admit_plane(&c, 4, a, ZR_GAIN_CODES))
        return false;
    c.request.dual_readout = 0;
    return !admit_plane(&c, 4, a, ZR_GAIN_CODES);
}
static_assert(gain_route_cases());
static_assert(room({nullptr, nullptr, nullptr, nullptr, 12, 12, 3, 3, 0}, 6));
static_assert(!room({nullptr, nullptr, nullptr, nullptr, 12, 12, 3, 2, 0}, 6));
static_assert(separate({{4, 4, 4}, {8, 8, 2}, {16, 2, 2}, {18, 2, 2}}));
static_assert(!separate({{4, 4, 4}, {8, 8, 2}, {16, 2, 2}, {16, 2, 2}}));
static_assert(!separate({{4, 4, 4}, {8, 8, 2}, {16, 2, 2}, {17, 2, 2}}));
static_assert(!valid({UINTPTR_MAX - 1, 2, 2}));

constexpr bool tile_cases() {
    zr_control c{};
    c.activity = ZR_RECORDING;
    c.generation = 1;
    c.frame = 2;
    c.progress.open = 1;
    c.route = ZR_LOG_APPLY_CINE;
    c.initial.master = {6048, 4};
    c.initial.sampled = c.initial.master;
    c.request.dual_readout = 1;
    c.progress.merged_planes = 3;
    if (next_tile(c, {0, 0, 64})) return false;
    c.progress.merged_planes = 4;
    if (next_tile(c, {0, 0, 63}) || next_tile(c, {0, 0, 0}) ||
        next_tile(c, {0, 2, 64}) || next_tile(c, {2, 0, 64}) ||
        next_tile(c, {0, 0, 65534})) return false;
    for (uint16_t col = 0; col < 6016; col += 64) {
        if (!next_tile(c, {0, col, 64})) return false;
        advance(c, 64);
        if (next_tile(c, {0, col, 64}) || ready(&c, 1, 2)) return false;
    }
    if (next_tile(c, {0, 6016, 64}) || !next_tile(c, {0, 6016, 32})) return false;
    advance(c, 32);
    if (c.progress.colour_rows != 2 || c.progress.colour_column ||
        next_tile(c, {2, 0, 6048}) || ready(&c, 1, 2)) return false;
    c.progress.merged_planes = 8;
    if (!next_tile(c, {2, 0, 6048})) return false;
    advance(c, 6048);
    if (!ready(&c, 1, 2) || next_tile(c, {4, 0, 2})) return false;
    c.progress.colour_rows = 0;
    c.initial.sampled = {6048, 6};
    if (next_tile(c, {0, 0, 64})) return false;
    c.progress.merged_planes = 12;
    if (!next_tile(c, {0, 0, 64})) return false;
    c.request.dual_readout = 0;
    c.progress.merged_planes = 0;
    return next_tile(c, {0, 0, 64});
}
constexpr bool cost_cases() {
    zr_video_request r{ZR_SLOG3_CINE, ZR_BASE_KEEP, 1, 1, 7, 0, ZR_GAIN_CODES};
    const zr_observed o{7, ZR_PATH_H265_10_RECORD, ZR_LINEAR_RWG_Q20,
                        ZR_SLOG3_CINE_420_FULL_CENTER_BT709, {6048, 4032},
                        {6048, 4032}, {6048, 4032}, {}, 1, 1};
    zr_movie_footprint v{};
    if (!footprint(r, o, {24, 1}, 64, v) ||
        v.tap_bytes != 97542144 || v.merged_bytes != 48771072 ||
        v.linear_bytes != 292626432 || v.planar_bytes != 73156608 ||
        v.bytes_per_frame != 512096256 || v.bytes_per_second != 12290310144ULL ||
        v.gain_plane_bytes != 18144 || v.colour_tile_bytes != 1920)
        return false;
    if (footprint(r, o, {0, 1}, 64, v) || footprint(r, o, {1, 0}, 64, v) ||
        footprint(r, o, {30, 1}, 0, v) || footprint(r, o, {30, 1}, 65, v) ||
        footprint(r, o, {30, 1}, 6050, v) || v.bytes_per_second != 12290310144ULL)
        return false;
    if (!footprint(r, o, {24000, 1001}, 6048, v) || v.colour_tile_bytes != 181440 ||
        v.bytes_per_second != 12278032112ULL) return false;
    r.gain_output = ZR_GAIN_Q16;
    if (!footprint(r, o, {24, 1}, 64, v) || v.gain_plane_bytes != 24192 ||
        v.tap_bytes != 97542144 || v.merged_bytes != 97542144 ||
        v.bytes_per_frame != 560867328 || v.bytes_per_second != 13460815872ULL ||
        !footprint(r, o, {24000, 1001}, 64, v) || v.bytes_per_second != 13447368504ULL)
        return false;
    r.gain_output = 2;
    if (footprint(r, o, {24, 1}, 2, v)) return false;
    r.gain_output = ZR_GAIN_Q16;
    r.dual_readout = 0;
    if (footprint(r, o, {24, 1}, 2, v) || v.bytes_per_second != 13447368504ULL)
        return false;
    r.gain_output = ZR_GAIN_CODES;
    if (!footprint(r, o, {24, 1}, 2, v) || v.gain_plane_bytes || v.tap_bytes ||
        v.merged_bytes || v.colour_tile_bytes != 60) return false;
    r.colour = ZR_KEEP_STOCK;
    if (footprint(r, o, {24, 1}, 2, v) || !footprint(r, o, {24, 1}, 0, v) ||
        v.bytes_per_frame || v.bytes_per_second || v.colour_tile_bytes) return false;
    uint64_t check = 3;
    if (byte_rate(UINT64_MAX, {2, 1}, check) || check != 3 ||
        !byte_rate(UINT64_MAX, {UINT32_MAX, UINT32_MAX}, check) || check != UINT64_MAX)
        return false;
    return byte_rate(1, {1, 3}, check) && check == 1;
}
static_assert(tile_cases());
static_assert(cost_cases());
