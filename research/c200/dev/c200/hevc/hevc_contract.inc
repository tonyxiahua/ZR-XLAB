// Compile only. The input examples do not imply ZR recording support.
#include "nikon-xlab-hevc.h"

namespace {
constexpr ZrH265Picture fx(unsigned n, unsigned d = 1001)
{
    return {6048, 4032, n, d};
}
static_assert(zr_h265_level(fx(24000), 0) == 60);
static_assert(zr_h265_level(fx(30000), 52) == 60);
static_assert(zr_h265_level(fx(60000), 60) == 61);
static_assert(zr_h265_level(fx(120000), 61) == 62);
static_assert(zr_h265_level(fx(180, 1), 61) == 0);
static_assert(zr_h265_level(fx(24000), 62) == 62);
static_assert(zr_h265_level(fx(24000), 63) == 0);
static_assert(zr_h265_level({5376, 3024, 60000, 1001}, 0) == 60);
static_assert(zr_h265_level({5376, 3024, 60000, 1001}, 61) == 61);
static_assert(zr_h265_level({1920, 1088, 60000, 1001}, 0) == 41);
static_assert(zr_h265_level({1920, 1088, 120000, 1001}, 0) == 50);
static_assert(zr_h265_level({3840, 2160, 30000, 1001}, 0) == 50);
static_assert(zr_h265_level({3840, 2160, 60000, 1001}, 0) == 51);
static_assert(zr_h265_level({3840, 2160, 120000, 1001}, 0) == 52);
// Reach each 6048 by 4032 limit exactly, then cross it by a fraction.
// For the first two, truncating the product to a whole sample hides the excess.
static_assert(zr_h265_level(fx(174080, 3969), 0) == 60);
static_assert(zr_h265_level(fx(850049, 19381), 0) == 61);
static_assert(zr_h265_level(fx(348160, 3969), 0) == 61);
static_assert(zr_h265_level(fx(675969, 7706), 0) == 62);
static_assert(zr_h265_level(fx(696320, 3969), 0) == 62);
static_assert(zr_h265_level(fx(675969, 3853), 0) == 0);

// Exactly the 5.x and 6.x limits. Include fractions just above the limits.
static_assert(zr_h265_level({4096, 2176, 30, 1}, 0) == 50);
static_assert(zr_h265_level({4096, 2176, 300001, 10000}, 0) == 51);
static_assert(zr_h265_level({4096, 2176, 60, 1}, 0) == 51);
static_assert(zr_h265_level({4096, 2176, 600001, 10000}, 0) == 52);
static_assert(zr_h265_level({4096, 2176, 120, 1}, 0) == 52);
static_assert(zr_h265_level({4096, 2176, 120001, 1000}, 0) == 61);
static_assert(zr_h265_level({8192, 4352, 30, 1}, 0) == 60);
static_assert(zr_h265_level({8192, 4352, 30001, 1000}, 0) == 61);
static_assert(zr_h265_level({8192, 4352, 60, 1}, 0) == 61);
static_assert(zr_h265_level({8192, 4352, 60001, 1000}, 0) == 62);
static_assert(zr_h265_level({8192, 4352, 120, 1}, 0) == 62);
static_assert(zr_h265_level({8192, 4352, 120001, 1000}, 0) == 0);
static_assert(zr_h265_level({8192, 4354, 1, 1}, 0) == 0);
static_assert(zr_h265_level({6144, 128, 30, 1}, 0) == 50);
static_assert(zr_h265_level({128, 6144, 30, 1}, 0) == 50);
static_assert(zr_h265_level({8194, 64, 1, 1}, 0) == 0);
static_assert(zr_h265_level({64, 8194, 1, 1}, 0) == 0);
static_assert(zr_h265_level({0, 4032, 1, 1}, 0) == 0);
static_assert(zr_h265_level({6048, 0, 1, 1}, 0) == 0);
static_assert(zr_h265_level({6049, 4032, 1, 1}, 0) == 0);
static_assert(zr_h265_level({6048, 4031, 1, 1}, 0) == 0);
static_assert(zr_h265_level(fx(0), 0) == 0 && zr_h265_level(fx(1, 0), 0) == 0);
static_assert(zr_h265_level(fx(1000000, 1000000), 0) == 60);
static_assert(zr_h265_level(fx(1000001, 1000000), 0) == 0);
static_assert(zr_h265_level(fx(1000000, 1000001), 0) == 0);
static_assert(zr_h265_level(fx(1000000, 1), 0) == 0);
static_assert(zr_h265_extent(6048, 0, 8) == 6048);
static_assert(zr_h265_extent(1080, 0, 16) == 1088);
static_assert(zr_h265_extent(1088, 8, 16) == 1088);
static_assert(zr_h265_extent(1080, 8, 16) == 0);
static_assert(zr_h265_extent(0, 0, 8) == 0);
static_assert(zr_h265_extent(64, 64, 8) == 0);
static_assert(zr_h265_extent(1920, 1, 8) == 0);
static_assert(zr_h265_extent(1919, 0, 8) == 0);
static_assert(zr_h265_extent(1920, 0, 0) == 0);
static_assert(zr_h265_extent(1920, 0, 12) == 0);
static_assert(zr_h265_extent(8194, 0, 16) == 0);
static_assert(zr_h265_equal(fx(30000), fx(60000, 2002)));
static_assert(zr_h265_equal(fx(100000, 200000), fx(50000, 100000)));
static_assert(!zr_h265_equal(fx(30000), fx(30, 1)));
static_assert(!zr_h265_equal(fx(0, 0), fx(1, 0)));
static_assert(!zr_h265_equal(fx(24000), {6048, 3402, 24000, 1001}));
static_assert(!zr_h265_equal(fx(24000), {6046, 4032, 24000, 1001}));

constexpr uint8_t vps[]{0,0,1,64,1,1}, sps[]{0,0,0,1,66,1,1}, pps[]{0,0,1,68,1,1};
constexpr uint8_t wrong_layer[]{0,0,1,65,1,1}, not_first[]{0,0,1,64,2,1};
constexpr uint8_t prefix[]{1,0,1,64,1,1}, wrong_prefix[]{0,0,2,1,64,1,1};
static_assert(zr_h265_prefix(vps, sizeof(vps), 32) == 3);
static_assert(zr_h265_prefix(sps, sizeof(sps), 33) == 4);
static_assert(zr_h265_prefix(pps, sizeof(pps), 34) == 3);
static_assert(!zr_h265_prefix(vps, sizeof(vps), 33));
static_assert(!zr_h265_prefix(sps, sizeof(sps) - 1, 33));
static_assert(!zr_h265_prefix(nullptr, 6, 32));
static_assert(!zr_h265_prefix(wrong_layer, sizeof(wrong_layer), 32));
static_assert(!zr_h265_prefix(not_first, sizeof(not_first), 32));
static_assert(!zr_h265_prefix(prefix, sizeof(prefix), 32));
static_assert(!zr_h265_prefix(wrong_prefix, sizeof(wrong_prefix), 32));
} // namespace
