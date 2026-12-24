/*
 * XLAB independent one-shot screen test for the nikon-zr-lab QEMU model.
 * The interface is the public emulation in kaconAh/zr-gui fb2815b,
 * qemu/nikon-z9-lab.c (engine1548_scanout_fetch / engine1548_scanout_tick).
 * This is only used by our fixed semihosted test. No camera application,
 * command-line pointers, storage, interrupt handlers, or external inputs.
 */
static int screen;
static u32 pairs[32][32];
/* Two dedicated display buffers in the otherwise unused 1 GiB virtual RAM.
 * The simulator consumes a display-bus alias of the same private pages. */
enum { LAB_PLANE = 8 << 20, LAB_MASK = 10 << 20 };
#define LAB_RAM 0xa00000000ul
#define LAB_BUS 0xe00000000ul
#define LAB_SCREEN ((volatile u32 *)0x15484000ul)
#define LAB_WORD(byte_offset) LAB_SCREEN[(byte_offset)/4]
_Static_assert(W*H*2 <= LAB_MASK-LAB_PLANE, "screen allocation");

static int channel(int x) { return x < 0 ? 0 : x > 255 ? 255 : x; }
static void init_screen(void) {
    int y[32], cb[32], cr[32];
    for (int i = 0; i < 32; ++i) {
        int r = colors[i] >> 16, g = (colors[i] >> 8) & 255, b = colors[i] & 255;
        y[i] = (77*r + 150*g + 29*b + 128) >> 8;
        cb[i] = channel(128 + ((-43*r - 85*g + 128*b + 128) >> 8));
        cr[i] = channel(128 + ((128*r - 107*g - 21*b + 128) >> 8));
    }
    for (int i = 0; i < 32; ++i) {
        for (int j = 0; j < 32; ++j) {
            u32 u = (cb[i] + cb[j] + 1) / 2;
            u32 v = (cr[i] + cr[j] + 1) / 2;
            pairs[i][j] = (u32)y[i] | ((u32)y[j] << 8) | (u << 16) | (v << 24);
        }
    }
    volatile u32 *opacity = (volatile u32 *)(LAB_RAM + LAB_MASK);
    for (int i = 0; i < W * H / 4; ++i) opacity[i] = ~0u;
    LAB_WORD(0x2400) = W | (H << 16);
    LAB_WORD(0x2440) = (u32)(LAB_BUS + LAB_PLANE);
    LAB_WORD(0x2444) = (LAB_BUS + LAB_PLANE) >> 32;
    LAB_WORD(0x2500) = (u32)(LAB_BUS + LAB_MASK);
    LAB_WORD(0x2504) = (LAB_BUS + LAB_MASK) >> 32;
    LAB_WORD(0x2580) = 2 * W;
    LAB_WORD(0x25c0) = W;
    LAB_WORD(0x2640) = 1;
    /* The lab's integer graphics transform uses six fraction bits. */
    LAB_WORD(0x2864) = 64 | (90u << 16);
    LAB_WORD(0x2868) = 64 | (234u << 8) | (210u << 16);
    LAB_WORD(0x286c) = 64 | (113u << 8);
    screen = 1;
}

static void copy_screen_row(unsigned y) {
    volatile u32 *dest = (volatile u32 *)(LAB_RAM + LAB_PLANE) + y * (W/2);
    for (int i = 0; i < W; i += 2) dest[i/2] = pairs[row[i]][row[i+1]];
}

static int present_screen(void) {
    /* A bounded wait for a completed fetch. Stop while the chart is idle. */
    __asm__ volatile("dsb sy" ::: "memory");
    LAB_WORD(0x1200) = 1;
    u32 event = 0;
    for (unsigned attempt = 0; attempt < 2000000; ++attempt) {
        event = LAB_WORD(0x1214);
        if (event & 0x10000) break;
        for (int i = 0; i < 64; ++i) __asm__ volatile("nop");
    }
    LAB_WORD(0x1200) = 2;
    LAB_WORD(0x1214) = event;
    return !!(event & 0x10000);
}

/* Render a second, independent source on QEMU's direct video plane.
 * A full 6048 x 4032 source maps to 1152 x 768. Both dimensions are
 * divided by 21/4. The central 3402 rows map to the middle 648 rows.
 * Emit one neutral, centre-sampled NV12 preview while serializing each
 * full-precision 12-bit test chart. This does no encoding or recording.
 */
enum { LAB_Y = 12 << 20, LAB_UV = 14 << 20 };
_Static_assert(SW*SH <= LAB_UV-LAB_Y, "luma plane");
static unsigned next_row, next_sample, source_end;
static volatile u8 *video_row;

static void video_begin(unsigned trim) {
    next_row = 0;
    volatile u32 *opacity = (volatile u32 *)(LAB_RAM + LAB_MASK);
    volatile u32 *neutral = (volatile u32 *)(LAB_RAM + LAB_UV);
    for (int i = 0; i < W*H/4; ++i) opacity[i] = 0;
    for (int i = 0; i < SW*SH/8; ++i) neutral[i] = 0x80808080u;
    LAB_WORD(0x200) = 4;
    LAB_WORD(0x208) = SW | ((SH - 2*trim) << 16);
    LAB_WORD(0x210) = (u32)(LAB_BUS + LAB_Y);
    LAB_WORD(0x214) = (LAB_BUS + LAB_Y) >> 32;
    LAB_WORD(0x230) = (u32)(LAB_BUS + LAB_UV);
    LAB_WORD(0x234) = (LAB_BUS + LAB_UV) >> 32;
    LAB_WORD(0x250) = SW;
    LAB_WORD(0x254) = SW;
    LAB_WORD(0x800) = X | ((Y + trim) << 16);
}

static unsigned centre_sample(unsigned v) {
    return ((v * 2 + 1) * 21) / 8;
}

static void select_line(unsigned source_y) {
    video_row = (volatile u8 *)0;
    if (next_row < SH && source_y == centre_sample(next_row)) {
        video_row = (volatile u8 *)(LAB_RAM + LAB_Y) + next_row * SW;
        ++next_row;
        next_sample = source_end = 0;
    }
}

static void video_run(unsigned length, unsigned sample) {
    if (!video_row) return;
    source_end += length;
    while (next_sample < SW && centre_sample(next_sample) < source_end) {
        video_row[next_sample++] = (u8)(sample >> 4);
    }
}

static int present_video(unsigned trim) {
    if (next_row != SH - trim * 2 || next_sample != SW) return 0;
    LAB_WORD(0x100) = 1;
    int ok = present_screen();
    LAB_WORD(0x100) = 2;
    volatile u32 *opacity = (volatile u32 *)(LAB_RAM + LAB_MASK);
    for (int i = 0; i < W*H/4; ++i) opacity[i] = ~0u;
    return ok;
}
