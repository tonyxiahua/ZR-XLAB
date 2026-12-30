#include "zr_sequence10.h"

namespace {
#include "zr_control_storage.inc"
namespace sequence10 {
using bytes = zr_header10_bytes;
using key = zr_header10_key;
using sets = zr_header10_encoder;
using movie = zr_header10_movie;
using track = zr_record10;
constexpr bool fits(bytes a, uint32_t start, uint32_t length) {
    return a.data && start <= a.bytes && length <= a.bytes - start;
}
constexpr bytes cut(bytes a, uint32_t start, uint32_t length) {
    return fits(a, start, length) ? bytes{a.data + start, length} : bytes{};
}
constexpr uint32_t be16(const uint8_t *p) {
    return (uint32_t{p[0]} << 8U) | p[1];
}
constexpr uint32_t be32(const uint8_t *p) {
    return (be16(p) << 16U) | be16(p + 2);
}
constexpr uint64_t be64(const uint8_t *p) {
    return (uint64_t{be32(p)} << 32U) | be32(p + 4);
}
constexpr bool equal(bytes a, bytes b) {
    if (!a.data || !b.data || a.bytes != b.bytes) return false;
    for (uint32_t i = 0; i < a.bytes; ++i) if (a.data[i] != b.data[i]) return false;
    return true;
}
constexpr bool sized(bytes a, uint32_t lo, uint32_t hi) {
    return a.data && a.bytes >= lo && a.bytes <= hi;
}
constexpr bool inputs(const sets &e, const movie &m) {
    return sized(e.vps, 3, 4096) && sized(e.sps, 3, 4096) && sized(e.pps, 3, 4096) &&
           sized(m.moov, 8, 16U << 20U);
}
constexpr bool same(const track &s, key k) {
    return k.boot == s.boot && k.epoch == s.epoch && k.generation == s.generation &&
           k.format_id == s.format_id;
}
constexpr bool closed(const track &s, uint64_t stopped, const sets &e, const movie &m) {
    if (!s.owner || !s.boot || !s.epoch || !s.serial || !s.generation || !s.format_id ||
        !same(s, e.key) || !same(s, m.key) || !stopped || stopped != s.frames ||
        stopped > UINT32_MAX || !s.rate.numerator || !s.rate.denominator ||
        !s.master.w || !s.master.h || ((uint32_t{s.master.w} | s.master.h) & 1U)) return false;
    const auto &c = *s.owner;
    return c.activity == ZR_FLUSHING && c.generation == s.generation &&
           c.frame == stopped && !c.progress.open && c.request.format_id == s.format_id &&
           c.initial.format_id == s.format_id && c.initial.path == ZR_PATH_H265_10_RECORD &&
           c.initial.master.w == s.master.w && c.initial.master.h == s.master.h;
}
constexpr bool experiment(const track &s) {
    const auto &c = *s.owner;
    return s.tone == ZR_REC_SLOG3 && (s.pipeline == ZR_RECORDING || s.pipeline == ZR_RECORDING_D65) &&
           c.request.colour == ZR_SLOG3_CINE && c.route == ZR_LOG_APPLY_CINE &&
           c.initial.source == ZR_LINEAR_RWG_Q20 &&
           c.initial.sink == ZR_SLOG3_CINE_420_FULL_CENTER_BT709;
}

// Read one NAL, on demand. Reject an unescaped start-code prefix, dangling
// prevention byte or prevention before a value greater than 3. No scratch
// array is needed. All callers request at most 32 bits.
struct bits {
    bytes nal;
    unsigned pos = 2, zeros = 0, left = 0, octet = 0;
    bool ok = true;
    constexpr uint32_t take(unsigned count) {
        uint32_t v = 0;
        while (count && ok) {
            --count;
            if (!left) {
                if (pos >= nal.bytes) { ok = false; return 0; }
                octet = nal.data[pos++];
                if (zeros == 2 && octet <= 3) {
                    if (octet != 3 || pos == nal.bytes || nal.data[pos] > 3) {
                        ok = false;
                        return 0;
                    }
                    octet = nal.data[pos++];
                    zeros = 0;
                }
                zeros = octet ? 0U : zeros + 1U;
                left = 8;
            }
            v = (v << 1U) | ((octet >> --left) & 1U);
        }
        return v;
    }
    constexpr unsigned ue() {
        unsigned leading = 0;
        while (ok && take(1) == 0) {
            if (++leading > 15) { ok = false; return 0; }
        }
        return (1U << leading) - 1U + take(leading);
    }
    constexpr bool end() {
        return take(1) == 1 && take(left) == 0 && ok && pos == nal.bytes;
    }
};

// The 12 profile, compatibility, constraint and level bytes in hvcC are
// unescaped. Require the same values in both progressive parameter sets.
constexpr bool profile(bits &r, bytes cfg) {
    for (unsigned i = 1; i <= 12; ++i)
        if (r.take(8) != cfg.data[i]) return false;
    return r.ok;
}
constexpr bool ordering(bits &r) {
    r.take(1); // With a single temporal layer the loop always has one item.
    const unsigned dpb = r.ue();
    const unsigned reorder = r.ue();
    r.ue(); // max_latency_increase_plus1
    return r.ok && dpb < 16 && !reorder;
}
constexpr bool video_parameter_set(bytes a, bytes cfg) {
    bits r{a};
    // Layer 0 only, temporal nesting, VPS id 0, no timing or extension.
    return be16(a.data) == 0x4001 && r.take(32) == 0x0c01ffff && profile(r, cfg) &&
           ordering(r) && !r.take(6) && !r.ue() && !r.take(2) && r.end();
}
constexpr bool picture_parameter_set(bytes a) {
    bits r{a};
    // Single PPS and SPS id 0. No dependent slices or custom header bits.
    if (be16(a.data) != 0x4401 || r.ue() || r.ue() || r.take(5)) return false;
    r.take(2); // sign data hiding and CABAC init
    if (r.ue() > 14 || r.ue() > 14 || r.ue() || r.take(2)) return false;
    if (r.take(1) && r.ue()) return false; // QP delta at depth 0 only
    if (r.ue() || r.ue() || r.take(5)) return false; // no chroma offsets, weighting or tiles
    r.take(2); // entropy coding sync and loop filter across slices
    return !r.take(3) && !r.ue() && !r.take(2) && r.end();
}

// ITU-T H.265 Annex A. Only picture size, dimension, sampling rate and
// tier availability are checked. This is not a full level conformance test.
constexpr bool level_ok(unsigned id, bool high, unsigned w, unsigned h, zr_frame_rate rate) {
    struct limit { unsigned level, area, frequency; };
    constexpr limit table[] = {
        {30,36864,552960}, {60,122880,3686400}, {63,245760,7372800},
        {90,552960,16588800}, {93,983040,33177600}, {120,2228224,66846720},
        {123,2228224,133693440}, {150,8912896,267386880}, {153,8912896,534773760},
        {156,8912896,1069547520}, {180,35651584,1069547520},
        {183,35651584,2139095040U}, {186,35651584,4278190080U}
    };
    if (!w || !h || !rate.numerator || !rate.denominator || (high && id < 120)) return false;
    const uint64_t n = uint64_t{w} * h;
    for (const auto &t : table) if (id == t.level)
        return n <= t.area && uint64_t{w} * w <= 8ULL * t.area &&
               uint64_t{h} * h <= 8ULL * t.area &&
               n * rate.numerator <= uint64_t{t.frequency} * rate.denominator;
    return false;
}

// Narrow single-layer Main 10 subset. Never guess what an omitted VUI
// means. No defaults for range, chroma location or colour description.
constexpr uint32_t sequence_parameter_set(bytes a, bytes cfg, const track &s) {
    bits r{a};
    if (be16(a.data) != 0x4201 || r.take(8) != 1 || !profile(r, cfg) || r.ue())
        return ZR_H10_UNSUPPORTED;
    if (r.ue() != 1) return ZR_H10_PICTURE; // 4:2:0
    const unsigned w = r.ue();
    const unsigned h = r.ue();
    if (!w || !h || w > 8192 || h > 8192 || ((w | h) & 1U)) return ZR_H10_PICTURE;
    unsigned right = 0, bottom = 0;
    if (r.take(1)) {
        if (r.ue()) return ZR_H10_PICTURE;
        right = 2U * r.ue();
        if (r.ue()) return ZR_H10_PICTURE;
        bottom = 2U * r.ue();
    }
    if (right >= w || bottom >= h || w - right != s.master.w || h - bottom != s.master.h ||
        r.ue() != 2 || r.ue() != 2) return ZR_H10_PICTURE;
    if (r.ue() > 12 || !ordering(r)) return ZR_H10_UNSUPPORTED;
    const unsigned min_block = r.ue() + 3;
    const unsigned max_block = r.ue() + min_block;
    const unsigned min_transform = r.ue() + 2;
    const unsigned max_transform = r.ue() + min_transform;
    if (!r.ok || max_block < 4 || max_block > 6 || min_transform >= min_block ||
        max_transform > 5 || max_transform > max_block ||
        r.ue() > max_block - min_transform || r.ue() > max_block - min_transform ||
        (((w | h) & ((1U << min_block) - 1U)) != 0) || r.take(1)) return ZR_H10_UNSUPPORTED;
    r.take(2); // AMP and sample adaptive offset
    if (r.take(1) || r.ue() || r.take(1)) return ZR_H10_UNSUPPORTED; // PCM and reference sets
    r.take(2); // temporal MVP and intra smoothing

    if (!r.take(1)) return ZR_H10_SIGNAL;
    if ((r.take(1) && r.take(8) != 1) || r.take(1)) return ZR_H10_PICTURE;
    if (!r.take(1) || r.take(3) > 5 || !r.take(1) || !r.take(1) ||
        r.take(8) != 2 || r.take(8) != 2 || r.take(8) != 1 || !r.take(1) ||
        r.ue() != 1 || r.ue() != 1) return ZR_H10_SIGNAL;
    if (r.take(4)) return ZR_H10_UNSUPPORTED; // no neutral, field, frame-info or display window
    if (!r.take(1)) return ZR_H10_CLOCK;
    const uint32_t tick = r.take(32);
    const uint32_t timescale = r.take(32);
    if (!r.ok || r.take(4) || !r.end()) return ZR_H10_UNSUPPORTED;
    // No POC factor, HRD, restriction or extension. A clock ratio alone
    // never establishes actual PTS cadence or independent exposures.
    uint32_t issues = 0;
    if (!tick || !timescale || uint64_t{tick} * s.rate.numerator !=
        uint64_t{timescale} * s.rate.denominator) issues |= ZR_H10_CLOCK;
    if (!level_ok(cfg.data[12], (cfg.data[1] & 32U) != 0, w, h, s.rate)) issues |= ZR_H10_LEVEL;
    return issues;
}

constexpr uint32_t configuration(bytes a, const sets &e, const track &s) {
    if (!fits(a, 0, 23)) return ZR_H10_CONTAINER;
    const auto *p = a.data;
    if (p[0] != 1 || (p[1] & 0xdfU) != 2 || be32(p + 2) != 0x20000000 ||
        be32(p + 6) != 0x90000000 || be16(p + 10) ||
        (p[13] & 0xf0U) != 0xf0U || (p[15] & 0xfcU) != 0xfcU ||
        be16(p + 19) || p[21] != 0x0f || p[22] != 3) return ZR_H10_UNSUPPORTED;
    if (p[16] != 0xfd || p[17] != 0xfa || p[18] != 0xfa) return ZR_H10_PICTURE;
    const bytes emitted[] = {e.vps, e.sps, e.pps};
    unsigned pos = 23, seen = 0;
    for (unsigned i = 0; i < 3; ++i) {
        if (!fits(a, pos, 5)) return ZR_H10_CONTAINER;
        const unsigned type = p[pos];
        if (type < 0xa0 || type > 0xa2 || be16(p + pos + 1) != 1) return ZR_H10_UNSUPPORTED;
        const unsigned index = type - 0xa0U;
        if (seen & (1U << index)) return ZR_H10_CONTAINER;
        seen |= 1U << index;
        const unsigned n = be16(p + pos + 3);
        pos += 5;
        if (!fits(a, pos, n) || n < 3) return ZR_H10_CONTAINER;
        if (!equal(cut(a, pos, n), emitted[index])) return ZR_H10_PARAMETERS;
        pos += n;
    }
    if (pos != a.bytes || seen != 7) return ZR_H10_CONTAINER;
    if (!video_parameter_set(e.vps, a) || !picture_parameter_set(e.pps)) return ZR_H10_UNSUPPORTED;
    return sequence_parameter_set(e.sps, a, s);
}

// The adapter supplies the closed moov, never a search result for a fourCC.
// Follow real child boundaries. Only ordinary 32-bit atom sizes are supported.
constexpr bool tag(bytes a, unsigned offset, const char (&name)[5]) {
    if (!fits(a, offset, 4)) return false;
    for (unsigned i = 0; i < 4; ++i)
        if (a.data[offset + i] != static_cast<uint8_t>(name[i])) return false;
    return true;
}
constexpr bool next(bytes a, unsigned &at, bytes &b) {
    if (!fits(a, at, 8)) return false;
    const unsigned n = be32(a.data + at);
    if (n < 8 || !fits(a, at, n)) return false;
    b = cut(a, at, n);
    at += n;
    return true;
}
constexpr bool find(bytes a, const char (&name)[5], bytes &b, unsigned start = 8,
                    bool required = true) {
    b = {};
    if (!fits(a, start, 0)) return false;
    while (start < a.bytes) {
        bytes child{};
        if (!next(a, start, child)) return false;
        if (tag(child, 4, name)) {
            if (b.data) return false;
            b = child;
        }
    }
    return b.data || !required;
}
constexpr bool absent(bytes a, const char (&name)[5], unsigned start = 8) {
    bytes b{};
    return find(a, name, b, start, false) && !b.data;
}
struct primary { bytes trak, mdia; };
constexpr bool video(bytes root, primary &selected) {
    if (!tag(root, 4, "moov") || be32(root.data) != root.bytes) return false;
    unsigned pos = 8;
    while (pos < root.bytes) {
        bytes b{}, media{}, handler{};
        if (!next(root, pos, b) || tag(b, 4, "mvex")) return false;
        if (!tag(b, 4, "trak")) continue;
        if (!find(b, "mdia", media) || !find(media, "hdlr", handler) ||
            !fits(handler, 0, 20)) return false;
        if (!tag(handler, 16, "vide")) continue;
        if (selected.trak.data) return false;
        selected = {b, media};
    }
    return selected.trak.data != nullptr;
}
constexpr uint32_t signal(bytes entry) {
    bytes colr{}, ratio{}, field{};
    if (!find(entry, "colr", colr, 86) ||
        !((tag(colr, 8, "nclc") && colr.bytes == 18) ||
          (tag(colr, 8, "nclx") && colr.bytes == 19 && colr.data[18] == 0x80)) ||
        be32(colr.data + 12) != 0x00020002 || be16(colr.data + 16) != 1)
        return ZR_H10_SIGNAL;
    if (!find(entry, "pasp", ratio, 86, false) ||
        (ratio.data && (ratio.bytes != 16 || !be32(ratio.data + 8) ||
                        be32(ratio.data + 8) != be32(ratio.data + 12))) ||
        !absent(entry, "clap", 86)) return ZR_H10_PICTURE;
    if (!find(entry, "fiel", field, 86, false) ||
        (field.data && (field.bytes != 10 || be16(field.data + 8) != 0x0100)))
        return ZR_H10_UNSUPPORTED;
    return 0;
}
constexpr uint32_t description(bytes table, const sets &e, const track &s) {
    bytes stsd{}, entry{}, hvcc{};
    if (!find(table, "stsd", stsd) || !fits(stsd, 0, 16) || be32(stsd.data + 8) ||
        be32(stsd.data + 12) != 1) return ZR_H10_CONTAINER;
    unsigned off = 16;
    if (!next(stsd, off, entry) || off != stsd.bytes || !tag(entry, 4, "hvc1") ||
        !fits(entry, 0, 86) || be16(entry.data + 16) || be16(entry.data + 48) != 1 ||
        !find(entry, "hvcC", hvcc, 86)) return ZR_H10_CONTAINER;
    uint32_t problems = signal(entry);
    if (be16(entry.data + 32) != s.master.w || be16(entry.data + 34) != s.master.h)
        problems |= ZR_H10_PICTURE;
    return problems | configuration(cut(hvcc, 8, hvcc.bytes - 8), e, s);
}

struct duration { uint64_t ticks; uint32_t scale; };
// FFmpeg rounds the track duration up to whole movie ticks. Do not allow
// that rounding in the media timeline. Split off whole seconds so that the
// product uses only a remainder smaller than the 32-bit media scale.
constexpr bool movie_length(uint64_t ticks, uint32_t scale, duration media) {
    if (!scale || !media.scale || !ticks || !media.ticks) return false;
    const uint64_t fraction = (media.ticks % media.scale) * scale;
    const uint64_t last = fraction / media.scale + (fraction % media.scale != 0);
    return ticks >= last && (ticks - last) % scale == 0 &&
           (ticks - last) / scale == media.ticks / media.scale;
}
constexpr bool clock(bytes b, duration &d) {
    if (!fits(b, 0, 28) || (be32(b.data + 8) & 0xfeffffffU)) return false;
    const bool wide = b.data[8] != 0;
    const unsigned base = tag(b, 4, "mvhd") ? 108U : 32U;
    if (b.bytes != base + (wide ? 12U : 0U)) return false;
    d.scale = be32(b.data + (wide ? 28 : 20));
    d.ticks = wide ? be64(b.data + 32) : be32(b.data + 24);
    return d.scale && d.ticks && d.ticks != (wide ? UINT64_MAX : UINT32_MAX);
}
constexpr bool edits(bytes t, uint64_t ticks) {
    bytes edts{}, elst{};
    if (!find(t, "edts", edts, 8, false)) return false;
    if (!edts.data) return true;
    if (!find(edts, "elst", elst) || edts.bytes != 8 + elst.bytes ||
        !fits(elst, 0, 16) || be32(elst.data + 12) != 1) return false;
    const auto *p = elst.data;
    if (be32(p + 8) == 0)
        return elst.bytes == 28 && be32(p + 16) == ticks &&
               !be32(p + 20) && be32(p + 24) == 65536;
    return be32(p + 8) == 0x01000000 && elst.bytes == 36 &&
           be64(p + 16) == ticks && !be64(p + 24) && be32(p + 32) == 65536;
}
constexpr uint32_t track_header(bytes root, bytes t, duration media, const track &s) {
    bytes mvhd{}, tkhd{};
    duration whole{};
    if (!find(root, "mvhd", mvhd) || !clock(mvhd, whole) ||
        !find(t, "tkhd", tkhd) || !fits(tkhd, 0, 92) || tkhd.data[8] > 1)
        return ZR_H10_CONTAINER;
    const auto *p = tkhd.data;
    const bool wide = p[8] == 1;
    const unsigned extra = wide ? 12U : 0U;
    if (tkhd.bytes != 92U + extra || (p[11] & 3U) != 3) return ZR_H10_UNSUPPORTED;
    for (unsigned i = 0; i < 9; ++i) {
        const uint32_t expected = i == 8 ? 0x40000000U : (i == 0 || i == 4 ? 65536U : 0U);
        if (be32(p + 48 + extra + 4ULL * i) != expected) return ZR_H10_PICTURE;
    }
    const uint64_t ticks = wide ? be64(p + 36) : be32(p + 28);
    uint32_t flaws = 0;
    if (ticks > whole.ticks || !movie_length(ticks, whole.scale, media) ||
        !edits(t, ticks)) flaws |= ZR_H10_TIME;
    if (be32(p + 84 + extra) != (uint32_t{s.master.w} << 16U) ||
        be32(p + 88 + extra) != (uint32_t{s.master.h} << 16U)) flaws |= ZR_H10_PICTURE;
    return flaws;
}
// Check that every chunk uses the one description, and that its sample
// count agrees. This checks table shape, not offsets or the mdat payload.
constexpr bool chunks(bytes table, uint64_t count) {
    bytes sc{}, co{}, wide{};
    if (!find(table, "stsc", sc) || !fits(sc, 0, 28) || be32(sc.data + 8) ||
        16 + 12ULL * be32(sc.data + 12) != sc.bytes || be32(sc.data + 16) != 1 ||
        !find(table, "stco", co, 8, false) || !find(table, "co64", wide, 8, false) ||
        (co.data != nullptr) == (wide.data != nullptr)) return false;
    const bytes offsets = co.data ? co : wide;
    if (!fits(offsets, 0, 16) || be32(offsets.data + 8)) return false;
    const uint32_t n = be32(offsets.data + 12);
    if (!n || (offsets.bytes - 16) / (co.data ? 4U : 8U) != n ||
        (offsets.bytes - 16) % (co.data ? 4U : 8U)) return false;
    uint64_t total = 0;
    for (unsigned i = 16; i < sc.bytes; i += 12) {
        const uint32_t start = be32(sc.data + i);
        const uint32_t per = be32(sc.data + i + 4);
        const uint32_t limit = i + 12 == sc.bytes ? n + 1U : be32(sc.data + i + 12);
        if (!per || start >= limit || limit > n + 1U || be32(sc.data + i + 8) != 1) return false;
        total += uint64_t{limit - start} * per;
        if (total > count) return false;
    }
    return total == count;
}
constexpr bool sizes(bytes table, uint64_t count) {
    bytes a{};
    if (!find(table, "stsz", a) || !absent(table, "stz2") || !fits(a, 0, 20) ||
        be32(a.data + 8) || be32(a.data + 16) != count) return false;
    if (be32(a.data + 12)) return a.bytes == 20;
    if (20 + 4 * count != a.bytes) return false;
    for (unsigned pos = 20; pos < a.bytes; pos += 4)
        if (!be32(a.data + pos)) return false;
    return true;
}
constexpr uint32_t timeline(bytes table, duration d, const track &s) {
    bytes a{};
    if (!find(table, "stts", a) || !fits(a, 0, 16) || be32(a.data + 8) ||
        16U + 8ULL * be32(a.data + 12) != a.bytes) return ZR_H10_CONTAINER;
    if (!absent(table, "ctts") || !absent(table, "cslg")) return ZR_H10_UNSUPPORTED;
    uint32_t faults = 0;
    uint64_t total = 0, ticks = 0;
    for (unsigned pos = 16; pos < a.bytes; pos += 8) {
        const uint32_t count = be32(a.data + pos);
        const uint32_t delta = be32(a.data + pos + 4);
        total += count;
        if (!count || total > s.frames) return faults | ZR_H10_SAMPLES;
        // At most UINT32_MAX samples, each of duration <= UINT32_MAX.
        ticks += uint64_t{count} * delta;
        if (!delta || uint64_t{delta} * s.rate.numerator != uint64_t{d.scale} * s.rate.denominator)
            faults |= ZR_H10_TIME;
    }
    if (total != s.frames) faults |= ZR_H10_SAMPLES;
    if (ticks != d.ticks) faults |= ZR_H10_TIME;
    return faults;
}

constexpr uint32_t inspect(const track &s, uint64_t stopped, const sets &e, const movie &m) {
    if (!inputs(e, m)) return ZR_H10_INPUT;
    if (!closed(s, stopped, e, m)) return ZR_H10_TAKE;
    if (!experiment(s)) return ZR_H10_UNSUPPORTED;
    primary selected{};
    bytes minf{}, table{}, mdhd{};
    duration d{};
    if (!video(m.moov, selected) || !find(selected.mdia, "minf", minf) ||
        !find(minf, "stbl", table) || !find(selected.mdia, "mdhd", mdhd) || !clock(mdhd, d))
        return ZR_H10_CONTAINER;
    uint32_t faults = track_header(m.moov, selected.trak, d, s) | description(table, e, s);
    if (!sizes(table, s.frames) || !chunks(table, s.frames)) faults |= ZR_H10_SAMPLES;
    return faults | timeline(table, d, s);
}
} // namespace sequence10
#include "zr_sequence10_contract.inc"
} // namespace

extern "C" uint32_t zr_record10_headers(const zr_record10 *s, uint64_t stopped,
                                        const zr_header10_encoder *e, const zr_header10_movie *m) {
    if (!disjoint<3>({region(s, 1), region(e, 1), region(m, 1)}) || !sequence10::inputs(*e, *m) ||
        !disjoint<8>({region(s, 1), region(s->owner, 1), region(e, 1), region(m, 1),
                      region(e->vps.data, e->vps.bytes), region(e->sps.data, e->sps.bytes),
                      region(e->pps.data, e->pps.bytes), region(m->moov.data, m->moov.bytes)}))
        return ZR_H10_INPUT;
    return sequence10::inspect(*s, stopped, *e, *m);
}
