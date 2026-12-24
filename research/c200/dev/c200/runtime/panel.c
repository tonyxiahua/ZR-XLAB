/*
 * Authored ARM64 diagnostic for the QEMU screen and optional touch fixture.
 * A console byte selects a chart. The guest renders all pixels, clips the
 * viewport, computes Adler-32, and emits a palette plus run-length data.
 */
typedef unsigned char u8;
typedef unsigned int u32;
extern void put_text(const char *);
extern int get_char(void);

enum { W = 1280, H = 800, X = 64, Y = 16, SW = 1152, SH = 768, TRIM = 60 };
enum { BLACK, DARK, SHADE, MID, GRID, LIGHT, PAPER, WHITE, RED, MINT, AMBER,
       SKY, VIOLET, CYAN, GREEN, BLUE, GREY0 };
static const u32 colors[32] = {
    0x06090c, 0x12191e, 0x202a31, 0x344147, 0x46555c, 0x97a7ad, 0xc5d2d5, 0xf2f7f4,
    0xff633e, 0x7fffc3, 0xffc647, 0x63baff, 0xce83ea, 0x35d9dd, 0x5bcc8a, 0x395aff,
    0x000000, 0x111111, 0x222222, 0x333333, 0x444444, 0x555555, 0x666666, 0x777777,
    0x888888, 0x999999, 0xaaaaaa, 0xbbbbbb, 0xcccccc, 0xdddddd, 0xeeeeee, 0xffffff
};
static u8 row[W];
static char out[12288];
static unsigned used;
static int crop, pattern, cx, cy;

static void flush(void) {
    out[used] = 0;
    put_text(out);
    used = 0;
}
static void emit(int c) {
    if (used == sizeof(out) - 1) flush();
    out[used++] = (char)c;
}
static void hex(u32 n, int digits) {
    while (digits > 0) emit("0123456789abcdef"[(n >> (4 * --digits)) & 15u]);
}
static void fill(int left, int right, u8 color) {
    for (int i = left; i < right; ++i) row[i] = color;
}
static int magnitude(int n) { return n < 0 ? -n : n; }

/* Full 3:2 reference has two distinctly coded 60-row margins. The
 * 16:9 view clips exactly these rows without scaling the common area. */
static void margin(int v) {
    int top = v < TRIM, col = top ? AMBER : SKY;
    int edge = top ? v : SH - 1 - v;
    fill(X, X + SW, SHADE);
    if (edge < 3) fill(X, X + SW, col);
    if (edge >= 57) fill(X, X + SW, PAPER);
    if (edge >= 13 && edge < 44) {
        int shift = (edge - 13) / 2;
        for (int i = 0; i < 18; ++i) {
            int left = X + 64 * i + (top ? 36 - shift : 12 + shift);
            fill(left, left + 16, i % 3 ? col : PAPER);
        }
    }
}

static void target(int v) {
    int dy = magnitude(v - 384);
    fill(X, X + SW, DARK);
    if (v % 96 < 2) fill(X, X + SW, MID);
    if (v % 96 >= 2) {
        for (int i = X; i < X + SW; i += 96) fill(i, i + 2, MID);
    }
    /* High-frequency gratings on both sides. */
    for (int side = 0; side < 2; ++side) {
        int l = X + (side ? 872 : 88);
        if (dy < 96) {
            int step = 1 << ((v - 288) / 48);
            for (int i = 0; i < 192; ++i)
                row[l + i] = ((side ? v : i) / step) % 2 ? PAPER : BLACK;
        }
        if (dy >= 152 && dy < 212) {
            for (int i = 0; i < 6; ++i)
                fill(l + i * 32, l + i * 32 + 28, v < 384 ?
                     (u8)(RED + (i + side * 2) % 8) : (u8)(GREY0 + i * 3));
        }
        if (dy >= 232 && dy < 237) fill(l, l + 192, LIGHT);
    }
    /* Integer radial test with 32 sectors and concentric fine registration rings. */
    if (dy <= 248) {
        for (int i = -248; i <= 248; ++i) {
            int dx = magnitude(i);
            int r2 = dx * dx + dy * dy, x = 640 + i;
            if (r2 > 248 * 248) continue;
            int a = dx > dy ? dx : dy, b = dx > dy ? dy : dx;
            int sector = (b * 1000 > a * 199) + (b * 1000 > a * 414)
                       + (b * 1000 > a * 668);
            int swap = (dx > dy) ^ (i < 0) ^ (v < 384);
            row[x] = (sector ^ swap) & 1 ? WHITE : BLACK;
            if (r2 > 205 * 205 || r2 < 51 * 51) row[x] = SHADE;
            if ((r2 > 210 * 210 && r2 < 213 * 213) ||
                (r2 > 243 * 243 && r2 < 246 * 246) ||
                (r2 > 46 * 46 && r2 < 48 * 48)) row[x] = LIGHT;
            if ((dx < 2 || dy < 2) && r2 > 215 * 215) row[x] = WHITE;
        }
    }
}

static void steps(int v) {
    static const u8 bars[8] = {WHITE, AMBER, CYAN, GREEN, VIOLET, RED, BLUE, BLACK};
    if (v < 425) {
        for (int i = 0; i < 8; ++i) fill(X+i*144, X+(i+1)*144, bars[i]);
    } else if (v < 520) {
        for (int i = 0; i < 8; ++i) fill(X+i*144, X+(i+1)*144, bars[7-i]);
    } else {
        for (int i = 0; i < 16; ++i) fill(X+i*72, X+(i+1)*72, GREY0+i);
    }
}

static void geometry(int v) {
    int dy = magnitude(v - 384);
    for (int i = 0; i < SW; ++i) {
        int dx = magnitude(i - 576), d = dx*dx + dy*dy;
        int c = ((i / 72 + v / 72) & 1) ? MID : SHADE;
        if (i % 72 < 2 || v % 72 < 2) c = LIGHT;
        if (dx < 2 || dy < 2) c = WHITE;
        if ((d >= 278*278 && d < 281*281) || (d >= 139*139 && d < 142*142)) c = AMBER;
        if ((dx >= 480 && dx < 484 && dy <= 270) ||
            (dy >= 267 && dy <= 270 && dx <= 480)) c = SKY;
        row[X+i] = (u8)c;
    }
}

static void paint(int y) {
    fill(0, W, BLACK);
    int v = y - Y;
    if (v < 0 || v >= SH) return;
    if (v < TRIM || v >= SH - TRIM) {
        if (!crop) margin(v);
        return;
    }
    if (pattern == 0) target(v);
    if (pattern == 1) steps(v);
    if (pattern == 2) geometry(v);
    /* Edge ticks and burn-in of the actual input position. */
    int len = (v % 48 < 3) ? 23 : 5;
    fill(X, X + len, WHITE);
    fill(X + SW - len, X + SW, WHITE);
    int x = 640 + cx * 96, d = magnitude(y - 400 - cy * 72);
    if (d <= 38) {
        for (int i = -38; i <= 38; ++i) {
            int h = magnitude(i);
            if ((h >= 33 && d >= 16) || (d >= 33 && h >= 16) ||
                (h < 3 && d < 13) || (d < 3 && h < 13))
                row[x + i] = MINT;
        }
    }
}

#include "display.h"
#include "touch.h"

static void pack(u8 col, unsigned n) {
    hex(col, 2);
    hex(n, 4);
}
static void frame(u32 seq, u32 token) {
    emit('F');
    hex(seq, 8); hex(token, 8);
    hex(crop, 1); hex(pattern, 1); hex(cx + 5, 1); hex(cy + 4, 1);
    emit('\n');
    unsigned a = 1, b = 0, count = 0;
    u8 col = 0;
    for (int y = 0; y < H; ++y) {
        paint(y);
        if (screen) copy_screen_row(y);
        for (int i = 0; i < W; ++i) {
            u8 c = row[i];
            a += c;
            b += a;
            if (col != c || count == 65535) {
                if (count) pack(col, count);
                col = c;
                count = 0;
            }
            ++count;
        }
        a %= 65521; b %= 65521;
    }
    if (screen && !present_screen()) {
        put_text("DISPLAY TIMEOUT\n");
        return;
    }
    pack(col, count);
    emit('\n'); emit('Z'); hex((b << 16) | a, 8); emit('\n');
    flush();
}

/* A separate native-size neutral 12-bit test raster. Each run describes
 * literal samples. The panel is never enlarged to create this data.
 * Adler-32 is updated for n repeated little-endian pairs by summing
 * the arithmetic progression in B, independently checked by host zlib. */
static u32 sum_a, sum_b;
static void run16(unsigned n, unsigned value) {
    if (screen) video_run(n, value);
    unsigned long long lo = value & 255, pair = lo + (value >> 8);
    sum_b = (sum_b + 2ull * n * sum_a + n * (n * pair + lo)) % 65521u;
    sum_a = (sum_a + n * pair) % 65521u;
    hex(n, 4); hex(value, 4);
}

static void raster(u32 seq, u32 token, int key) {
    unsigned phase = (key - 'A') % 3;
    int y0 = key >= 'D' ? 315 : 0;
    unsigned trim = y0 ? TRIM : 0;
    if (screen) video_begin(trim);
    sum_a = 1; sum_b = 0;
    emit('R'); hex(seq, 8); hex(token, 8);
    hex(6048, 4); hex(4032 - 2*y0, 4); hex(phase, 1); emit('\n');
    for (int y = y0; y < 4032-y0; ++y) {
        if (screen) select_line(y-y0);
        if (y < 315 || y >= 3717) {
            unsigned left = 672 + phase * 1008;
            if (y >= 3717) left = 6048 - left - 336;
            unsigned level = y < 315 ? 3801 : 3005;
            run16(left, level); run16(336, 302); run16(6048-left-336, level);
        } else {
            run16(384, 500);
            if (y >= 720 && y < 864) {
                unsigned x = 504 + phase * 576;
                run16(x-384, 737); run16(144, 3520); run16(5664-x-144, 737);
            } else if (y >= 1512 && y < 2520) {
                run16(2136, 737); run16(1008, 2048); run16(2136, 737);
            } else {
                run16(5280, 737);
            }
            run16(384, 1800);
        }
    }
    if (screen && !present_video(trim)) {
        put_text("VIDEO TIMEOUT\n");
        return;
    }
    emit('\n'); emit('Z'); hex((sum_b << 16) | sum_a, 8); emit('\n');
    flush();
}

void test_main(void) {
    u32 seq = 0;
    put_text("XLAB-A64-1 1280 800\n");
    emit('P');
    for (int i = 0; i < 32; ++i) hex(colors[i], 6);
    emit('\n'); flush();
    for (;;) {
        int key = get_char();
        if (key < 0) return;
        u32 token = 0;
        for (int i = 0; i < 8; ++i) {
            int c = get_char();
            if (c >= 'a' && c <= 'f') c -= 'a' - 10;
            else if (c >= '0' && c <= '9') c -= '0';
            else return;
            token = (token << 4) | (u32)c;
        }
        if (key == 'T' && !touch_active) {
            start_touch();
            emit('T'); hex(token,8); emit('\n'); flush();
            continue;
        }
        if (key == 'q' && touch_active) {
            sample_touch(token);
            continue;
        }
        if (key >= 'A' && key <= 'F') {
            raster(++seq, token, key);
            continue;
        }
        switch (key) {
            case '3': crop = 0; break;
            case '6': crop = 1; break;
            case 't': pattern = 0; break;
            case 'b': pattern = 1; break;
            case 'g': pattern = 2; break;
            case 'h': if (cx > -5) --cx; break;
            case 'l': if (cx < 5) ++cx; break;
            case 'k': if (cy > -4) --cy; break;
            case 'j': if (cy < 4) ++cy; break;
            case 'o': cx = cy = 0; break;
            case 's': break;
            case 'd': if (!screen) init_screen(); break;
            case 'x': put_text("HALTED\n"); return;
            default: return;
        }
        frame(++seq, token);
    }
}
