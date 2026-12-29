// Compile-time contracts only. Numbers here are examples, not camera capabilities.
constexpr bool mode_cases() {
    zr_video_request r{ZR_SLOG3_CINE, ZR_BASE_LOW, 1, 1, 7};
    zr_observed a{7, ZR_PATH_H265_10_RECORD, ZR_LINEAR_RWG_Q20,
                  ZR_SLOG3_CINE_420_FULL_CENTER_BT709,
                  {6048, 4032}, {6048, 4032}, {6048, 4032}, {{1, 2}, 1, 1}, 1};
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
    b.simultaneous_taps = 0;
    if (compatible(r, b) || stable(r, a, b)) return false;
    b = a;
    b.iso.lock_confirmed = 0;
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
    if (!compatible(r, b)) return false;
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
    p.integration = a.integration;
    p.exposure_ns = a.exposure_ns;
    p.first_site = ZR_SITE_R;
    for (unsigned j = 0; j < 8; ++j) {
        a.row = j / 2;
        a.column = j % 2;
        a.site = static_cast<zr_site>((j % 4) + 1);
        if (!in_order(p, {6, 4}, a)) return false;
        ++p.merged_planes;
        if (in_order(p, {6, 4}, a)) return false;
    }
    p.merged_planes = 7;
    ++a.integration;
    if (in_order(p, {6, 4}, a)) return false;
    --a.integration;
    a.site = ZR_SITE_GB;
    return !in_order(p, {6, 4}, a);
}
static_assert(mode_cases());
static_assert(frame_cases());
static_assert(plane_cases());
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
    zr_video_request r{ZR_SLOG3_CINE, ZR_BASE_KEEP, 1, 1, 7};
    const zr_observed o{7, ZR_PATH_H265_10_RECORD, ZR_LINEAR_RWG_Q20,
                        ZR_SLOG3_CINE_420_FULL_CENTER_BT709, {6048, 4032},
                        {6048, 4032}, {6048, 4032}, {}, 1};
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
    r.dual_readout = 0;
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
