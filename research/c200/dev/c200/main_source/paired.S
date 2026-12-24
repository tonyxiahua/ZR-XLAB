/* Fixed two-file QEMU test. The companion is a descending counter,
 * independent of any camera file. A failed comparison enters WFI.
 */
.section .text
.balign 8
origin:
    adr x0, body
    ldr x1, words
    ldr x2, seed
1:  ldr x3, [x0], #8
    cmp x3, x2
    b.ne fail
    add x2, x2, #1
    subs x1, x1, #1
    b.ne 1b
    /* Last five bytes of the main test pattern. */
    ldr w3, [x0], #4
    cmp w3, w2
    b.ne fail
    ldrb w3, [x0]
    ubfx x2, x2, #32, #8
    cmp w3, w2
    b.ne fail
    /* Slot location comes from the public virtual board. */
    adr x0, origin
    movz x2, #SLOT_HI, lsl #16
    add x0, x0, x2
    mov x1, #16384
2:  ldr x3, [x0], #8
    cmp x3, x1
    b.ne fail
    subs x1, x1, #1
    b.ne 2b
    b pass
fail:
    wfi
    b fail
.balign 8
words: .quad WORDS
seed:  .quad SEED
.org 128
pass:
    .incbin "pose.img"
.org 256
body:
