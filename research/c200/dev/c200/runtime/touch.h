/* Only the virtual, optional zr-touch-model, no host input device access.
 * Interface: kaconAh/zr-gui fb2815b, i2c_read, i2c_write, zr_touch_transfer.
 * No position arrives via the console. The model is the only data source.
 */
static int touch_active;

static void start_touch(void) {
    volatile u32 *bus = (volatile u32 *)0x0e005800ul;
    *(volatile u32 *)0x0d151224ul = 0x00800080u;
    bus[0] = 0x42;
    bus[3] = 0;
    bus[3] = 1;
    bus[2] = 0x48;
    touch_active = 1;
}

static int snap(unsigned value, int center, int step, int bound) {
    int zero = (int)value + bound * step - center + step/2;
    int result = zero < 0 ? -bound : zero / step - bound;
    return result < -bound ? -bound : result > bound ? bound : result;
}

static void sample_touch(u32 token) {
    volatile u32 *bus = (volatile u32 *)0x0e005800ul;
    u8 sample[13];
    bus[0] = 0x42;
    bus[3] = 0x30;
    bus[2] = 0x48;
    bus[0] = 3;
    bus[5] = 13;
    bus[2] = 0x48;
    for (unsigned i = 0; i < sizeof(sample); ++i) sample[i] = (u8)bus[3];
    unsigned x = (sample[0] << 8) | sample[1];
    unsigned y = (sample[2] << 8) | sample[3];
    unsigned contact = sample[12] == 1 && x < W && y < H;
    if (contact) {
        cx = snap(x, 640, 96, 5);
        cy = snap(y, 400, 72, 4);
    }
    emit('Q'); hex(token,8); hex(contact,1);
    hex(x,4); hex(y,4); hex(cx+5,1); hex(cy+4,1); emit('\n'); flush();
}
