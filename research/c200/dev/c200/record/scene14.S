/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Data only. Synthetic linear Rec.709 primaries, not a camera RAW file. */
.section .rodata,"a",%progbits
chart:
    .ascii "NZ9RAW1\0"
    .long 2048, 1152, 14, 0, 0, 16383

/* 32 x 16 tiles. Each 64 x 48 tile has one distinct expected ten-bit Y. */
.macro row levels:vararg
    .rept 48
        .irp n,\levels
            .fill 64,2,\n
        .endr
    .endr
.endm
#define ZR_LEVELS(...) row __VA_ARGS__
#include "scene14-levels.inc"
#undef ZR_LEVELS

/* Broad neutral patches at black, toe, 9%, 18%, 36%, 72%, 90% and white. */
.rept 192
    .irp n,0,184,1474,2949,5898,11796,14745,16383
        .fill 256,2,\n
    .endr
.endr

/* RG / GB in little-endian words. Red, green, blue, cyan, magenta, yellow,
 * black and white. Measure at the centre of each 256 x 192 tile. */
.macro cell a,b
    .fill 128,4,(\a | (\b << 16))
.endm
.rept 96
    cell 16383,0
    cell 0,16383
    cell 0,0
    cell 0,16383
    cell 16383,0
    cell 16383,16383
    cell 0,0
    cell 16383,16383

    cell 0,0
    cell 16383,0
    cell 0,16383
    cell 16383,16383
    cell 0,16383
    cell 16383,0
    cell 0,0
    cell 16383,16383
.endr

.if (. - chart) != (32 + 2048 * 1152 * 2)
    .error "bad NZ9RAW1 data length"
.endif
