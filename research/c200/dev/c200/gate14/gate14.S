/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Data only. Let the neutral 14-bit samples address their own positions.
 * A and B share the centre 3456 rows. No firmware or camera data. */
#ifndef GRID14_ALTERNATE
#define GRID14_ALTERNATE 0
#endif
#if GRID14_ALTERNATE != 0 && GRID14_ALTERNATE != 1
#error "Choose 0 for A or 1 for B"
#endif

.section .rodata,"a",%progbits
top:
    .ascii "NZ9RAW1\0"
    .long 6048, 4032, 14, 0, 0, 16383

/* One square is 24x24. Each 96x96 marker contains four rows of bits.
 * The two references stay dark and light, respectively. The next twelve
 * bits are unsigned column and row indices. The final pair is light/dark.
 * Invert the latter fourteen bits only in the top/bottom bands of B. */
.macro bar column, band, bit, flip
    .irp j,0,1,2,3
        .if (((0x4002 | (\column << 2) | (\band << 8)) ^ \flip) >> (\bit + \j)) & 1
            .fill 24, 2, 14745
        .else
            .fill 24, 2, 184
        .endif
    .endr
.endm

.macro strip band, flip
    .irp bit,0,4,8,12
        .rept 24
            bar  0, \band, \bit, \flip
            bar  1, \band, \bit, \flip
            .fill 13*96, 2, 2949
            bar 15, \band, \bit, \flip
            .fill 15*96, 2, 2949
            bar 31, \band, \bit, \flip
            .fill 15*96, 2, 2949
            bar 47, \band, \bit, \flip
            .fill 13*96, 2, 2949
            bar 61, \band, \bit, \flip
            bar 62, \band, \bit, \flip
        .endr
    .endr
.endm

.irp band,0,1,2
    strip \band, (GRID14_ALTERNATE * 0xfffc)
.endr
strip 3, 0
strip 4, 0
.fill 15*96*6048, 2, 2949
strip 20, 0
strip 21, 0
.fill 15*96*6048, 2, 2949
strip 37, 0
strip 38, 0
.irp band,39,40,41
    strip \band, (GRID14_ALTERNATE * 0xfffc)
.endr

.if (. - top) != (32 + 6048 * 4032 * 2)
    .error "unexpected Grid14 byte count"
.endif
