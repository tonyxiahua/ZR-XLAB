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

bool separate(const uint16_t *a, const uint16_t *b, uint32_t samples) {
    const uintptr_t first = reinterpret_cast<uintptr_t>(a);
    const uintptr_t second = reinterpret_cast<uintptr_t>(b);
    const uint64_t bytes = uint64_t{samples} * sizeof(uint16_t);
    return a && b && (first % alignof(uint16_t)) == 0 && (second % alignof(uint16_t)) == 0 &&
           bytes <= UINTPTR_MAX - first && bytes <= UINTPTR_MAX - second &&
           (first > second ? first - second : second - first) >= bytes;
}

struct tap_values {
    uint16_t low, high;
};
constexpr uint16_t fuse(const zr_gain_calibration &c, tap_values values, zr_gain_counts &stats) {
    const uint16_t lo = values.low, hi = values.high;
    if (lo >= c.clip_low) {
        ++stats.clipped;
        return static_cast<uint16_t>(c.clip_low - c.black_low);
    }
    const unsigned l = lo > c.black_low ? unsigned(lo) - c.black_low : 0u;
    const unsigned h = hi > c.black_high ? unsigned(hi) - c.black_high : 0u;
    if (h >= c.end) {
        ++stats.low;
        return static_cast<uint16_t>(l);
    }
    const uint64_t scaled = uint64_t{h} * c.high_to_low_q16;
    if (h <= c.start) {
        ++stats.high;
        return static_cast<uint16_t>((scaled + 32768) / 65536);
    }
    ++stats.mixed;
    // Crossfade in a single linear scale. Keep the fractional bits until the end.
    const uint64_t denom = uint64_t{unsigned(c.end) - c.start} * 65536;
    const uint64_t value = scaled * (c.end - h) + uint64_t{l} * (h - c.start) * 65536;
    return static_cast<uint16_t>((value + denom / 2) / denom);
}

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
    if (!cal || !lo || !hi || !counts || !calibrated(*cal) || !paired(*lo, *hi, cal->site) ||
        lo->samples > capacity || !separate(lo->pixels, hi->pixels, lo->samples) ||
        !separate(out, lo->pixels, lo->samples) || !separate(out, hi->pixels, lo->samples))
        return 0;
    zr_gain_counts n{};
    for (uint32_t i = 0; i < lo->samples; ++i)
        out[i] = fuse(*cal, {lo->pixels[i], hi->pixels[i]}, n);
    *counts = n;
    return 1;
}
