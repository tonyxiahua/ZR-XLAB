#include "zr_frame.h"

namespace {
constexpr bool nonempty(zr_size size) {
    return size.w != 0 && size.h != 0;
}

constexpr zr_photo_plan crop_plan(zr_size s, zr_crop shape, zr_raw_area mode) {
    // Symmetric, even origins preserve the input's 2x2 colour-filter phase.
    if (!nonempty(s) || s.w % 4 || s.h % 4 ||
        (mode != ZR_RAW_CROP && mode != ZR_RAW_RETAIN_INPUT))
        return {};
    unsigned n = 0, d = 0;
    switch (shape) {
    case ZR_CROP_4_3:
        n = 4;
        d = 3;
        break;
    case ZR_CROP_239_100:
        n = 239;
        d = 100;
        break;
    case ZR_CROP_65_24:
        n = 65;
        d = 24;
        break;
    default:
        return {};
    }
    unsigned width = s.w, height = s.h;
    if (width * d > height * n)
        width = 4 * ((height * n + 2 * d) / (4 * d));
    else
        height = 4 * ((width * d + 2 * n) / (4 * n));
    if (!width || !height || width > s.w || height > s.h)
        return {};
    const zr_rect rendered{static_cast<uint16_t>((s.w - width) / 2),
                           static_cast<uint16_t>((s.h - height) / 2),
                           static_cast<uint16_t>(width), static_cast<uint16_t>(height)};
    return {rendered, mode == ZR_RAW_RETAIN_INPUT ? zr_rect{0, 0, s.w, s.h} : rendered};
}

constexpr zr_rect fit(zr_size input, zr_size screen, unsigned lens) {
    if (!nonempty(input) || !nonempty(screen))
        return {};
    switch (lens) {
    case 100:
    case 125:
    case 130:
    case 133:
    case 150:
    case 160:
    case 180:
    case 200:
        break;
    default:
        return {};
    }
    const uint64_t n = uint64_t{input.w} * lens;
    const uint64_t d = uint64_t{input.h} * 100;
    uint16_t width = screen.w, height = screen.h;
    if (screen.w * d > screen.h * n)
        width = static_cast<uint16_t>((screen.h * n + d / 2) / d);
    else
        height = static_cast<uint16_t>((screen.w * d + n / 2) / n);
    if (width == 0 || height == 0)
        return {};
    return {static_cast<uint16_t>((screen.w - width) / 2),
            static_cast<uint16_t>((screen.h - height) / 2), width, height};
}

constexpr zr_gate_fit compare(zr_size available, zr_size target) {
    if (!nonempty(available) || !nonempty(target) || target.w * 2 != target.h * 3 ||
        target.w % 2 || target.h % 2)
        return ZR_GATE_INVALID;
    if (available.w != target.w)
        return ZR_GATE_WRONG_WIDTH;
    if (available.h < target.h)
        return ZR_GATE_MISSING_ROWS;
    return available.h == target.h ? ZR_GATE_EXACT_RASTER : ZR_GATE_INVALID;
}

constexpr zr_size fx{6048, 4032};
constexpr auto four_three = crop_plan(fx, ZR_CROP_4_3, ZR_RAW_RETAIN_INPUT);
constexpr auto wide = crop_plan(fx, ZR_CROP_239_100, ZR_RAW_CROP);
constexpr auto pano = crop_plan(fx, ZR_CROP_65_24, ZR_RAW_RETAIN_INPUT);
static_assert(four_three.rendered.x == 336 && four_three.rendered.w == 5376 &&
              four_three.rendered.h == 4032 && four_three.raw.w == 6048);
static_assert(wide.rendered.y == 750 && wide.rendered.h == 2532 && wide.raw.h == 2532);
static_assert(pano.rendered.y == 900 && pano.rendered.h == 2232 && pano.raw.h == 4032);
static_assert(crop_plan({6048, 3402}, ZR_CROP_65_24, ZR_RAW_CROP).rendered.w == 0);
static_assert(crop_plan({0, 0}, ZR_CROP_4_3, ZR_RAW_CROP).rendered.w == 0);
static_assert(fit({1920, 1080}, {1920, 1080}, 200).y == 270);
static_assert(fit({1920, 1080}, {1920, 1080}, 100).h == 1080);
static_assert(fit(fx, {1920, 1080}, 100).x == 150);
static_assert(fit(fx, {1920, 1080}, 175).w == 0);
static_assert(compare(fx, fx) == ZR_GATE_EXACT_RASTER);
static_assert(compare({6048, 3402}, fx) == ZR_GATE_MISSING_ROWS);
static_assert(compare({4032, 2688}, fx) == ZR_GATE_WRONG_WIDTH);
static_assert(compare({6048, 3402}, {6048, 3402}) == ZR_GATE_INVALID);
} // namespace

extern "C" zr_photo_plan zr_photo_crop(zr_size input, zr_crop crop, zr_raw_area area) {
    return crop_plan(input, crop, area);
}

extern "C" zr_rect zr_monitor_fit(zr_size input, zr_size display, unsigned lens_percent) {
    return fit(input, display, lens_percent);
}

extern "C" zr_gate_fit zr_gate_compare(zr_size available, zr_size target) {
    return compare(available, target);
}
