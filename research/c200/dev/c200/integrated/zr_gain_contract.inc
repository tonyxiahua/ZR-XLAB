// Synthetic examples below check arithmetic, not a ZR gain ratio or black level.
constexpr bool subcode_ramp() {
    constexpr zr_gain_calibration cc{ZR_SITE_R, 64, 4064, 96, 4095, 2000, 3000, 8192};
    uint16_t lo[512]{}, hi[512]{}, codes[512]{};
    uint32_t precise[512]{};
    for (unsigned i = 0; i < 512; ++i) {
        lo[i] = static_cast<uint16_t>(64 + (i + 4) / 8);
        hi[i] = static_cast<uint16_t>(96 + i);
    }
    zr_gain_counts a{}, b{};
    gain_plane(cc, lo, hi, codes, 512, a);
    gain_plane(cc, lo, hi, precise, 512, b);
    unsigned whole = 0, fine = 0;
    for (unsigned i = 0; i < 512; ++i) {
        if (codes[i] != (i + 4) / 8 || precise[i] != i * 8192U) return false;
        if (!i || codes[i] != codes[i - 1]) ++whole;
        if (!i || precise[i] != precise[i - 1]) ++fine;
    }
    return whole == 65 && fine == 512 && a.high == 512 && b.high == 512;
}
constexpr bool gain_transition() {
    constexpr zr_gain_calibration cc{ZR_SITE_B, 64, 4064, 96, 4095, 2000, 3000, 16384};
    zr_gain_counts a{}, b{};
    // The sample pair is deliberately not perfectly proportional at the join.
    // Combining 625.25 and 626.00 with a 501/1000 weight on LOW
    // yields 625.62575 in low-channel codes.
    constexpr uint16_t low[]  = {0, 64, 301, 690, 1064, 1064, 4064, 65535};
    constexpr uint16_t high[] = {0, 97, 2096, 2597, 3096, 4095, 0, 65535};
    constexpr uint32_t expected[] = {0, 16384, 32768000, 41001009, 65536000,
                                     65536000, 262144000, 262144000};
    constexpr uint16_t original[] = {0, 0, 500, 626, 1000, 1000, 4000, 4000};
    for (unsigned i = 0; i < 8; ++i) {
        if (fuse<true>(cc, {low[i], high[i]}, a) != expected[i] ||
            fuse(cc, {low[i], high[i]}, b) != original[i]) return false;
    }
    return a.high == 3 && a.mixed == 1 && a.low == 2 && a.clipped == 2 &&
           b.high == a.high && b.mixed == a.mixed && b.low == a.low && b.clipped == a.clipped;
}
constexpr bool gain_extremes() {
    constexpr zr_gain_calibration m{ZR_SITE_GB, 0, 65535, 0, 65535, 0, 65535, 65535};
    constexpr zr_gain_calibration d{ZR_SITE_GR, 0, 65535, 0, 65535, 1, 4, 54613};
    zr_gain_counts n{};
    // The exact mixed value is 294911 / 196608. Rounding Q16 again would
    // incorrectly give 2 in the original integer interface.
    return calibrated(m) && calibrated(d) && fuse<true>(d, {1, 3}, n) == 98304 &&
           fuse(d, {1, 3}, n) == 1 &&
           fuse<true>(m, {65535, 65535}, n) == 4294901760U &&
           fuse<true>(m, {65534, 65534}, n) == 4294836223U &&
           fuse<true>(m, {65534, 65535}, n) == 4294836224U &&
           fuse(m, {65534, 65534}, n) == 65534;
}
static_assert(subcode_ramp());
static_assert(gain_transition());
static_assert(gain_extremes());
// A widened three-sample output overlaps the input at +8. An integer
// output in the same location is legal. Check both address orderings.
static_assert(!gain_apart({32, 12, 4}, {40, 6, 2}));
static_assert(!gain_apart({40, 6, 2}, {32, 12, 4}));
static_assert(gain_apart({32, 6, 2}, {40, 6, 2}));
static_assert(gain_apart({32, 12, 4}, {44, 6, 2}));
static_assert(!gain_valid({34, 12, 4}) && !gain_valid({0, 4, 4}));
static_assert(!gain_valid({UINTPTR_MAX - 3, 4, 4}) && !gain_valid({32, 0, 4}));
static_assert(!gain_disjoint({{64, 8, 4}, {48, 8, 4}, {28, 8, 2}, {32, 8, 4}}));
