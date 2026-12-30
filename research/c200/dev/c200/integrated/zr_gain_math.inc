// Shared by plane-at-a-time and in-order two-tap capture. Include inside
// the anonymous namespace of each implementation. Combined arithmetic
// checks build both sources in a single compile-only translation unit.
#ifndef ZR_XLAB_GAIN_MATH_INC
#define ZR_XLAB_GAIN_MATH_INC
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
#endif
