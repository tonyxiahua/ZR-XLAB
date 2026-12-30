// Synthetic descriptor arithmetic and bitstream examples only. Not a camera trace.
namespace sequence10_checks {
using namespace sequence10;
constexpr key ref{3, 5, 7, 11};
constexpr zr_control recording_done(zr_size size, uint32_t frames) {
    zr_control c{};
    c.activity = ZR_FLUSHING;
    c.generation = ref.generation;
    c.frame = frames;
    c.request.format_id = c.initial.format_id = ref.format_id;
    c.request.colour = ZR_SLOG3_CINE;
    c.route = ZR_LOG_APPLY_CINE;
    c.initial.path = ZR_PATH_H265_10_RECORD;
    c.initial.source = ZR_LINEAR_RWG_Q20;
    c.initial.sink = ZR_SLOG3_CINE_420_FULL_CENTER_BT709;
    c.initial.master = size;
    return c;
}
constexpr track recorded(zr_control &c, zr_frame_rate rate) {
    return {&c, ref.boot, ref.epoch, 100, ref.generation, c.frame, rate,
            ZR_REC_SLOG3, ZR_RECORDING, c.initial.master, ref.format_id};
}

template<unsigned N>
constexpr bytes view(const uint8_t (&b)[N]) { return {b, N}; }

// Build independent examples from individual H.265 syntax fields. All
// writes below are evaluated at compile time. No sample payloads or files.
constexpr uint32_t width = 1920, coded_height = 1088, height = 1080;
constexpr uint32_t depth = 10, level_idc = 123;
constexpr zr_frame_rate rate{60000, 1001};
struct parameter {
    uint8_t data[128]{};
    unsigned n = 2, zeros = 0, pending = 0, value = 0;
    explicit constexpr parameter(unsigned type) {
        data[0] = static_cast<uint8_t>(type << 1U);
        data[1] = 1; // layer 0, temporal_id_plus1
    }
    constexpr void put(unsigned count, uint32_t field) {
        while (count) {
            --count;
            value = (value << 1U) | ((field >> count) & 1U);
            if (++pending != 8) continue;
            if (zeros == 2 && value <= 3) {
                data[n++] = 3;
                zeros = 0;
            }
            data[n++] = static_cast<uint8_t>(value);
            zeros = value ? 0U : zeros + 1U;
            pending = 0;
            value = 0;
        }
    }
    constexpr void code(unsigned field) {
        unsigned leading = 0;
        for (unsigned k = field + 1; k > 1; k >>= 1U) ++leading;
        put(leading, 0);
        put(leading + 1, field + 1);
    }
    constexpr void end() {
        put(1, 1);
        if (pending) put(8 - pending, 0);
    }
    constexpr void profile(unsigned level) {
        put(2, 0); put(1, 1); put(5, 2); // high tier Main 10
        put(32, 1U << 29U);                // compatibility flag 2
        put(4, 9);                         // progressive, frame-only
        put(32, 0); put(12, 0);
        put(8, level);
    }
    constexpr void buffer() {
        put(1, 1); code(2); code(0); code(1); // DPB 3, no reordering
    }
    constexpr bytes read() const { return {data, n}; }
};
constexpr parameter make_vps(unsigned level) {
    parameter v{32};
    v.put(4, 0); v.put(2, 3); // id, base layer
    v.put(6, 0); v.put(3, 0); v.put(1, 1); // single nested layer
    v.put(16, 65535);
    v.profile(level);
    v.buffer();
    v.put(6, 0); v.code(0); // max layer id, num_layer_sets_minus1
    v.put(2, 0);             // no VPS timing or extension
    v.end();
    return v;
}
constexpr parameter make_sps(zr_size coded, unsigned crop, zr_frame_rate fps,
                             unsigned level) {
    parameter s{33};
    s.put(4, 0); s.put(3, 0); s.put(1, 1); // VPS, layer count, nesting
    s.profile(level);
    s.code(0); s.code(1); // SPS id, 4:2:0
    s.code(coded.w); s.code(coded.h); s.put(1, crop != 0);
    if (crop) {
        s.code(0); s.code(0); s.code(0); s.code(crop);
    }
    s.code(depth - 8); s.code(depth - 8); s.code(4); // luma, chroma, POC
    s.buffer();
    s.code(1); s.code(1); // coding block 16 to 32
    s.code(0); s.code(3); // transform block 4 to 32
    s.code(0); s.code(0); // transform hierarchy
    s.put(4, 0); // scaling lists, AMP, SAO, PCM
    s.code(0); s.put(1, 0); // reference sets
    s.put(2, 3); // temporal MVP and strong intra smoothing
    s.put(1, 1); s.put(2, 0); // VUI, no aspect or overscan
    s.put(1, 1); s.put(3, 5); s.put(1, 1); s.put(1, 1); // video, full, colour
    s.put(8, 2); s.put(8, 2); s.put(8, 1); // unspecified, unspecified, BT.709
    s.put(1, 1); s.code(1); s.code(1); // centred chroma in both fields
    s.put(4, 0); // no field signalling or display window
    s.put(1, 1); s.put(32, fps.denominator); s.put(32, fps.numerator);
    s.put(4, 0); // POC factor, HRD, restriction, SPS extension
    s.end();
    return s;
}
constexpr parameter make_pps(bool wavefront) {
    parameter p{34};
    p.code(0); p.code(0); // PPS and SPS id
    p.put(5, 0); p.put(2, 0); // header, sign data and CABAC options
    p.code(0); p.code(0); p.code(0); // reference lists, initial QP
    p.put(2, 0); p.put(1, 1); p.code(0); // QP delta at depth zero
    p.code(0); p.code(0); p.put(5, 0); // chroma, weighting, bypass, tiles
    p.put(1, wavefront); p.put(1, 1); // entropy sync, filter across slices
    p.put(3, 0); p.code(0); p.put(2, 0); // default deblocking, merge, no extensions
    p.end();
    return p;
}
constexpr auto vps = make_vps(level_idc);
constexpr auto sps = make_sps({width, coded_height}, (coded_height - height) / 2, rate, level_idc);
constexpr auto pps = make_pps(true);
constexpr sets emitted{ref, vps.read(), sps.read(), pps.read()};

// Build only the boxes read by the comparator. No media, decoder or file.
struct sample {
    uint8_t b[896]{};
    unsigned pos = 0, tk = 0, st = 0, times = 0, sizes_at = 0, offset_at = 0, chunks_at = 0;
    unsigned desc = 0, colour = 0, config = 0, hdr = 0, sps_at = 0, pps_at = 0, edit = 0;
    constexpr void put(unsigned i, uint32_t v) {
        for (unsigned j = 0; j < 4; ++j) b[i + j] = static_cast<uint8_t>(v >> (24U - 8U * j));
    }
    constexpr unsigned open(const char (&t)[5], unsigned length = 8) {
        const unsigned i = pos;
        put(i, length);
        for (unsigned j = 0; j < 4; ++j) b[i + 4 + j] = static_cast<uint8_t>(t[j]);
        pos += length;
        return i;
    }
    constexpr void close(unsigned i) { put(i, pos - i); }
    constexpr unsigned add(unsigned kind, bytes unit) {
        b[pos++] = static_cast<uint8_t>(0x80U | kind);
        put(pos, 65536U + unit.bytes);
        pos += 4;
        const unsigned start = pos;
        for (unsigned i = 0; i < unit.bytes; ++i) b[pos++] = unit.data[i];
        return start;
    }
    constexpr void headers(bool extended) {
        desc = open("hvc1", 86);
        put(desc + 32, (1920U << 16U) + 1080);
        b[desc + 49] = 1;
        config = open("hvcC");
        hdr = pos;
        b[pos++] = 1; // configuration version
        b[pos++] = (1U << 5U) | 2U; // high tier, Main 10
        put(pos, 1U << 29U); pos += 4;
        b[pos] = (1U << 7U) | (1U << 4U); pos += 6; // progressive frame
        b[pos++] = level_idc;
        b[pos] = 0xf0; pos += 2; // spatial segmentation
        b[pos++] = 0xfc; // parallelism unspecified
        b[pos++] = 0xfcU | 1U; // 4:2:0
        b[pos++] = 0xf8U | (depth - 8);
        b[pos++] = 0xf8U | (depth - 8);
        pos += 2; // average frame rate unspecified
        b[pos++] = (1U << 3U) | (1U << 2U) | 3U; // one layer, nesting, 4-byte lengths
        b[pos++] = 3; // one array per parameter set
        add(32, emitted.vps);
        sps_at = add(33, emitted.sps);
        pps_at = add(34, emitted.pps);
        close(config);
        colour = open("colr", extended ? 19U : 18U);
        put(colour + 8, extended ? 0x6e636c78U : 0x6e636c63U); // nclx or nclc
        if (extended) b[colour + 18] = 0x80;
        put(colour + 12, 0x00020002);
        b[colour + 17] = 1;
        close(desc);
    }
    constexpr void clock_fields(unsigned i) {
        put(i + 20, 60000);
        put(i + 24, 2002);
    }
    explicit constexpr sample(bool extended = false) {
        open("moov");
        clock_fields(open("mvhd", 108));
        const unsigned t = open("trak");
        tk = open("tkhd", 92);
        b[tk + 11] = 3;
        put(tk + 28, 2002);
        put(tk + 48, 65536);
        put(tk + 64, 65536);
        put(tk + 80, 1U << 30U);
        put(tk + 84, 1920U << 16U);
        put(tk + 88, 1080U << 16U);
        open("edts", 8);
        edit = open("elst", 28);
        put(edit + 12, 1);
        put(edit + 16, 2002);
        put(edit + 24, 65536);
        close(edit - 8);
        const unsigned media = open("mdia");
        clock_fields(open("mdhd", 32));
        const auto handler = open("hdlr", 32);
        put(handler + 16, 0x76696465); // vide
        const unsigned info = open("minf");
        st = open("stbl");
        const unsigned sd = open("stsd", 16);
        put(sd + 12, 1);
        headers(extended);
        close(sd);
        times = open("stts", 32);
        put(times + 12, 2);
        put(times + 16, 1);
        put(times + 20, 1001);
        put(times + 24, 1);
        put(times + 28, 1001);
        sizes_at = open("stsz", 28);
        put(sizes_at + 16, 2);
        put(sizes_at + 20, 200);
        put(sizes_at + 24, 300);
        chunks_at = open("stsc", 28);
        put(chunks_at + 12, 1);
        put(chunks_at + 16, 1);
        put(chunks_at + 20, 2);
        put(chunks_at + 24, 1);
        offset_at = open("stco", 20);
        put(offset_at + 12, 1);
        put(offset_at + 16, 32);
        close(st);
        close(info);
        close(media);
        close(t);
        close(0);
    }
};
constexpr sample example{};
constexpr movie clip(const sample &a) { return {ref, {a.b, a.pos}}; }
constexpr uint32_t check(const sample &a, const sets &e = emitted) {
    auto c = recording_done({1920, 1080}, 2);
    return inspect(recorded(c, rate), 2, e, clip(a));
}
static_assert(check(example) == 0);
constexpr bool different_pps() {
    const auto alternate = make_pps(false);
    sets e = emitted;
    e.pps = alternate.read();
    sample a = example;
    if (check(a, e) != ZR_H10_PARAMETERS || alternate.n != pps.n) return false;
    for (unsigned i = 0; i < alternate.n; ++i) a.b[a.pps_at + i] = alternate.data[i];
    return check(a, e) == 0;
}
static_assert(different_pps());
constexpr uint32_t full_height(unsigned level) {
    constexpr zr_size full{6048, 4032};
    const auto seq = make_sps(full, 0, rate, level);
    auto c = recording_done(full, 2);
    sample a = example;
    a.b[a.hdr + 12] = static_cast<uint8_t>(level);
    const auto cfg = cut(clip(a).moov, a.hdr, be32(a.b + a.config) - 8);
    return sequence_parameter_set(seq.read(), cfg, recorded(c, rate));
}
static_assert(full_height(180) == ZR_H10_LEVEL && full_height(183) == 0);
constexpr bool colour_range() {
    sample a{true};
    if (check(a)) return false;
    a.b[a.colour + 18] = 0;
    if (check(a) != ZR_H10_SIGNAL) return false;
    a.b[a.colour + 18] = 0x81;
    return check(a) == ZR_H10_SIGNAL;
}
static_assert(colour_range());
constexpr bool incomplete_headers() {
    auto c = recording_done({1920, 1080}, 2);
    const auto s = recorded(c, rate);
    const auto a = clip(example).moov;
    const auto cfg = cut(a, example.hdr, be32(a.data + example.config) - 8);
    for (unsigned i = 0; i < cfg.bytes; ++i)
        if (configuration(cut(cfg, 0, i), emitted, s) == 0) return false;
    for (unsigned i = 3; i < emitted.sps.bytes; ++i)
        if (sequence_parameter_set(cut(emitted.sps, 0, i), cfg, s) == 0) return false;
    return true;
}
static_assert(incomplete_headers());
static_assert(movie_length(47, 1000, {512, 11008}));
static_assert(!movie_length(46, 1000, {512, 11008}));
static_assert(!movie_length(48, 1000, {512, 11008}));
static_assert(!movie_length(81, 1000, {1024, 12800}));
static_assert(movie_length(1000, 1000, {99999, 100000}));
static_assert(movie_length(UINT64_MAX - 1, UINT32_MAX, {UINT64_MAX - 1, UINT32_MAX}));
static_assert(!movie_length(UINT64_MAX, UINT32_MAX, {UINT64_MAX - 1, UINT32_MAX}));
static_assert(level_ok(180, true, 6048, 4032, {174080, 3969}));
static_assert(!level_ok(180, true, 6048, 4032, {850049, 19381}));
static_assert(level_ok(183, false, 6048, 4032, {348160, 3969}));
static_assert(!level_ok(183, true, 6048, 4032, {675969, 7706}));
static_assert(level_ok(186, true, 6048, 4032, {696320, 3969}));
static_assert(!level_ok(93, true, 640, 480, {25, 1}));

constexpr bool mismatched_inputs() {
    for (unsigned i = 0; i < 19; ++i) {
        auto c = recording_done({1920, 1080}, 2);
        auto s = recorded(c, rate);
        sets e = emitted;
        movie m = clip(example);
        uint64_t stopped = 2;
        uint32_t expected = ZR_H10_TAKE;
        switch (i) {
        case 0: stopped = 0; break;
        case 1: stopped = 1; break;
        case 2: ++e.key.boot; break;
        case 3: ++m.key.epoch; break;
        case 4: ++e.key.generation; break;
        case 5: ++m.key.format_id; break;
        case 6: ++c.generation; break;
        case 7: c.progress.open = 1; break;
        case 8: c.activity = ZR_RECORDING; break;
        case 9: c.activity = ZR_READY; break;
        case 10: s.rate.denominator = 0; break;
        case 11: s.tone = ZR_REC_LOG3G10; expected = ZR_H10_UNSUPPORTED; break;
        case 12: c.initial.source = ZR_LOG3G10_RGB; expected = ZR_H10_UNSUPPORTED; break;
        case 13: c.initial.path = ZR_PATH_HDMI; break;
        case 14: e.sps.bytes = 4097; expected = ZR_H10_INPUT; break;
        case 15: m.moov.bytes = (16U << 20U) + 1; expected = ZR_H10_INPUT; break;
        case 16: s.rate = {60000, 1002}; expected = ZR_H10_CLOCK | ZR_H10_TIME; break;
        case 17: ++s.frames; break;
        default: s.rate = {120000, 2002}; s.pipeline = ZR_RECORDING_D65; expected = 0;
        }
        if (inspect(s, stopped, e, m) != expected) return false;
    }
    return true;
}
static_assert(mismatched_inputs());

constexpr bool bad_movie() {
    for (unsigned i = 0; i < 29; ++i) {
        sample a = example;
        uint32_t want = ZR_H10_CONTAINER;
        switch (i) {
        case 0: --a.pos; break;
        case 1: a.put(a.st, 0); break;
        case 2: a.put(a.config, 1); break;
        case 3: a.put(a.colour, UINT32_MAX); break;
        case 4: a.put(a.times + 12, UINT32_MAX); break;
        case 5: a.b[a.hdr + 23] = 0xa1; want = ZR_H10_PARAMETERS; break;
        case 6: a.b[a.hdr + 18] = 0xf8; want = ZR_H10_PICTURE; break;
        case 7: a.b[a.hdr + 17] = 0xf8; want = ZR_H10_PICTURE; break;
        case 8: a.b[a.hdr + 16] = 0xfe; want = ZR_H10_PICTURE; break;
        case 9: a.b[a.sps_at + 30] ^= 1U; want = ZR_H10_PARAMETERS; break;
        case 10: a.b[a.pps_at + 4] ^= 1U; want = ZR_H10_PARAMETERS; break;
        case 11: a.b[a.hdr + 29] ^= 1U; want = ZR_H10_PARAMETERS; break;
        case 12: a.b[a.colour + 17] = 9; want = ZR_H10_SIGNAL; break;
        case 13: a.b[a.colour + 11] = 'x'; want = ZR_H10_SIGNAL; break;
        case 14: a.put(a.times + 20, 1000); a.put(a.times + 28, 1002); want = ZR_H10_TIME; break;
        case 15: a.put(a.times + 28, 1000); want = ZR_H10_TIME; break;
        case 16: a.put(a.times + 16, 0); want = ZR_H10_SAMPLES; break;
        case 17: a.put(a.times + 24, UINT32_MAX); want = ZR_H10_SAMPLES; break;
        case 18: a.put(a.sizes_at + 16, 3); want = ZR_H10_SAMPLES; break;
        case 19: a.put(a.sizes_at + 24, 0); want = ZR_H10_SAMPLES; break;
        case 20: a.put(a.chunks_at + 24, 2); want = ZR_H10_SAMPLES; break;
        case 21: a.put(a.offset_at + 12, UINT32_MAX); want = ZR_H10_SAMPLES; break;
        case 22: a.put(a.desc + 32, 1920U << 16U | 1088U); want = ZR_H10_PICTURE; break;
        case 23: a.put(a.tk + 48, 0); want = ZR_H10_PICTURE; break;
        case 24: a.put(a.tk + 88, 1088U << 16U); want = ZR_H10_PICTURE; break;
        case 25: a.put(a.edit + 20, 1); want = ZR_H10_TIME; break;
        case 26: a.put(a.edit + 12, 2); want = ZR_H10_TIME; break;
        case 27: a.put(a.tk + 28, 2001); want = ZR_H10_TIME; break;
        default: a.b[a.hdr + 21] = 0x0e; want = ZR_H10_UNSUPPORTED;
        }
        if (check(a) != want) return false;
    }
    return true;
}
static_assert(bad_movie());

// Change BOTH sources. An equality check alone would miss these errors.
constexpr uint32_t changed(unsigned index, uint8_t mask) {
    sample a = example;
    uint8_t alt[sps.n]{};
    for (unsigned j = 0; j < sps.n; ++j) alt[j] = sps.data[j];
    alt[index] ^= mask;
    a.b[a.sps_at + index] ^= mask;
    sets e = emitted;
    e.sps = view(alt);
    return check(a, e);
}
constexpr bool prevention() {
    for (unsigned n = 0; n < 5; ++n) {
        const uint8_t input[] = {0x42, 1, 0, 0, 3, static_cast<uint8_t>(n)};
        bits r{view(input)};
        const auto value = r.take(24);
        if (r.ok != (n < 4) || (r.ok && value != n)) return false;
    }
    const uint8_t prefix[] = {0x42, 1, 0, 0, 3};
    bits short_read{view(prefix)};
    short_read.take(24);
    return !short_read.ok;
}
static_assert(prevention());
static_assert(changed(7, 3) == ZR_H10_UNSUPPORTED); // removed prevention before 00
static_assert(changed(8, 4) == ZR_H10_UNSUPPORTED); // prevention before 04
static_assert(changed(24, 2) == ZR_H10_PICTURE); // wrong crop
static_assert(changed(25, 64) == ZR_H10_PICTURE); // luma depth
static_assert(changed(25, 8) == ZR_H10_PICTURE); // chroma depth
static_assert(changed(30, 1) == ZR_H10_SIGNAL); // video range
static_assert(changed(31, 1) == ZR_H10_SIGNAL); // primaries
static_assert(changed(32, 1) == ZR_H10_SIGNAL); // transfer
static_assert(changed(33, 1) == ZR_H10_SIGNAL); // matrix 3
static_assert(changed(34, 128) == ZR_H10_SIGNAL); // matrix 0
static_assert(changed(34, 8) == ZR_H10_SIGNAL); // chroma location
static_assert(changed(39, 8) == ZR_H10_CLOCK); // tick length
static_assert(changed(44, 1) == ZR_H10_UNSUPPORTED); // trailing bits
} // namespace sequence10_checks
