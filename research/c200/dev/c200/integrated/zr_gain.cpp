#include "zr_gain.h"

namespace {
constexpr uint32_t target(zr_base choice, zr_iso_range range) {
    if (!range.low || range.high <= range.low)
        return 0;
    switch (choice) {
    case ZR_BASE_LOW: return range.low;
    case ZR_BASE_HIGH: return range.high;
    default: return 0;
    }
}

constexpr bool matched(zr_base choice, zr_iso_status status) {
    if (choice == ZR_BASE_KEEP)
        return true;
    const uint32_t value = target(choice, status.supported);
    return value && status.lock_confirmed == 1 && value == status.observed_base;
}

constexpr bool calibrated(const zr_gain_calibration &c) {
    return c.site >= ZR_SITE_R && c.site <= ZR_SITE_B &&
           c.black_low < c.clip_low && c.black_high < c.clip_high &&
           c.start < c.end && c.end <= c.clip_high - c.black_high &&
           c.high_to_low_q16 > 0 && c.high_to_low_q16 < 65536 &&
           uint64_t{c.end} * c.high_to_low_q16 <
               uint64_t{static_cast<uint32_t>(c.clip_low - c.black_low)} * 65536;
}

constexpr bool paired(const zr_readout &a, const zr_readout &b, zr_site site) {
    return a.frame && a.frame == b.frame &&
           a.integration && a.integration == b.integration &&
           a.exposure_ns && a.exposure_ns == b.exposure_ns &&
           a.row == b.row && a.column == b.column && a.samples && a.samples == b.samples &&
           a.site == site && b.site == site && a.tap == ZR_TAP_LOW && b.tap == ZR_TAP_HIGH;
}

struct gain_extent {
    uintptr_t address;
    uint64_t bytes;
    unsigned alignment;
};
constexpr bool gain_valid(gain_extent s) {
    return s.address && s.bytes && s.alignment && !(s.address % s.alignment) &&
           s.bytes <= UINTPTR_MAX - s.address;
}
constexpr bool gain_apart(gain_extent a, gain_extent b) {
    if (!gain_valid(a) || !gain_valid(b)) return false;
    return a.address < b.address ? b.address - a.address >= a.bytes
                                 : a.address - b.address >= b.bytes;
}
template <typename T> gain_extent gain_region(const T *ptr, uint32_t count = 1) {
    return {reinterpret_cast<uintptr_t>(ptr), uint64_t{count} * sizeof(T), alignof(T)};
}
template <unsigned N> constexpr bool gain_disjoint(const gain_extent (&regions)[N]) {
    for (unsigned i = 0; i < N; ++i)
        for (unsigned j = 0; j < i; ++j)
            if (!gain_apart(regions[i], regions[j])) return false;
    return true;
}

struct tap_values {
    uint16_t low, high;
};
// Evaluate directly in the requested scale, with one rounding per result.
// In the mixed region both unweighted terms are < 2^32 and the weights
// sum to at most 65535. The numerator including rounding fits in 49 bits.
template <bool fine = false>
constexpr uint32_t fuse(const zr_gain_calibration &c, tap_values values, zr_gain_counts &stats) {
    constexpr uint32_t unit = fine ? 65536U : 1U;
    constexpr uint32_t divisor = fine ? 1U : 65536U;
    const uint16_t lo = values.low, hi = values.high;
    if (lo >= c.clip_low) {
        ++stats.clipped;
        return unsigned(c.clip_low - c.black_low) * unit;
    }
    const unsigned l = lo > c.black_low ? unsigned(lo) - c.black_low : 0u;
    const unsigned h = hi > c.black_high ? unsigned(hi) - c.black_high : 0u;
    if (h >= c.end) {
        ++stats.low;
        return l * unit;
    }
    const uint64_t scaled = uint64_t{h} * c.high_to_low_q16;
    if (h <= c.start) {
        ++stats.high;
        return static_cast<uint32_t>((scaled + divisor / 2) / divisor);
    }
    ++stats.mixed;
    const uint64_t denom = uint64_t{unsigned(c.end) - c.start} * divisor;
    const uint64_t value = scaled * (c.end - h) + uint64_t{l} * (h - c.start) * 65536;
    return static_cast<uint32_t>((value + denom / 2) / denom);
}

template <typename Word>
constexpr void gain_plane(const zr_gain_calibration &cal, const uint16_t *lo, const uint16_t *hi,
                          Word *out, uint32_t samples, zr_gain_counts &counts) {
    static_assert(sizeof(Word) == 2 || sizeof(Word) == 4);
    zr_gain_counts n{};
    for (uint32_t i = 0; i < samples; ++i)
        out[i] = static_cast<Word>(fuse<sizeof(Word) == 4>(cal, {lo[i], hi[i]}, n));
    counts = n;
}

template <typename Word>
int merge_plane(const zr_gain_calibration *cal, const zr_readout *lo, const zr_readout *hi,
                Word *out, uint32_t capacity, zr_gain_counts *counts) {
    if (!cal || !lo || !hi || !out || !counts || !calibrated(*cal) ||
        !paired(*lo, *hi, cal->site) || lo->samples > capacity)
        return 0;
    const auto size = lo->samples;
    if (!gain_disjoint({gain_region(lo->pixels, size), gain_region(hi->pixels, size),
                        gain_region(out, size), gain_region(cal), gain_region(lo),
                        gain_region(hi), gain_region(counts)}))
        return 0;
    gain_plane(*cal, lo->pixels, hi->pixels, out, size, *counts);
    return 1;
}

#include "zr_gain_contract.inc"

static_assert(target(ZR_BASE_HIGH, {800, 6400}) == 6400);
static_assert(!matched(ZR_BASE_LOW, {{800, 6400}, 6400, 1}));
static_assert(!matched(ZR_BASE_HIGH, {{800, 6400}, 6400, 0}));
static_assert(matched(ZR_BASE_KEEP, {{0, 0}, 0, 0}));
static_assert(!target(ZR_BASE_LOW, {1200, 600}));
constexpr bool sample_cases() {
    // Arithmetic examples only. These are not ZR calibration data.
    constexpr zr_gain_calibration c{ZR_SITE_GR, 64, 4064, 96, 4095, 2000, 3000, 16384};
    zr_gain_counts n{};
    if (!calibrated(c) || fuse(c, {0, 0}, n) || fuse(c, {500, 2096}, n) != 500 ||
        fuse(c, {689, 2596}, n) != 625 || fuse(c, {1064, 3096}, n) != 1000 ||
        fuse(c, {4064, 4095}, n) != 4000)
        return false;
    if (n.high != 2 || n.mixed != 1 || n.low != 1 || n.clipped != 1)
        return false;
    for (uint16_t level = 0; level <= 950; ++level) {
        const auto lo = static_cast<uint16_t>(level + 64);
        const auto hi = static_cast<uint16_t>(4 * level + 96);
        if (fuse(c, {lo, hi}, n) != level)
            return false;
    }
    return true;
}
static_assert(sample_cases());
constexpr bool reject_misaligned() {
    zr_readout a{1, 2, 16000, 3, 4, 8, ZR_TAP_LOW, ZR_SITE_B, nullptr};
    zr_readout b = a;
    b.tap = ZR_TAP_HIGH;
    if (!paired(a, b, ZR_SITE_B) || paired(a, b, ZR_SITE_R))
        return false;
    ++b.integration;
    if (paired(a, b, ZR_SITE_B)) return false;
    --b.integration;
    ++b.row;
    if (paired(a, b, ZR_SITE_B)) return false;
    --b.row;
    ++b.frame;
    return !paired(a, b, ZR_SITE_B);
}
static_assert(reject_misaligned());
static_assert(!calibrated({ZR_SITE_R, 0, 1000, 0, 4095, 3600, 3700, 32768}));
static_assert(!calibrated({ZR_SITE_R, 0, 4095, 0, 1000, 800, 1100, 8192}));
} // namespace

extern "C" uint32_t zr_base_request(zr_base choice, zr_iso_range supported) {
    return target(choice, supported);
}

extern "C" int zr_base_matches(zr_base choice, zr_iso_status status) {
    return matched(choice, status) ? 1 : 0;
}

extern "C" int zr_merge_readouts(const zr_gain_calibration *cal, const zr_readout *lo,
                                  const zr_readout *hi, uint16_t *out, uint32_t capacity,
                                  zr_gain_counts *counts) {
    return merge_plane(cal, lo, hi, out, capacity, counts);
}

extern "C" int zr_merge_readouts_q16(const zr_gain_calibration *cal, const zr_readout *lo,
                                      const zr_readout *hi, uint32_t *out, uint32_t capacity,
                                      zr_gain_counts *counts) {
    return merge_plane(cal, lo, hi, out, capacity, counts);
}
