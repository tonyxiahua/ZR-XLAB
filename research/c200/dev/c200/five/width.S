/* Check multi-byte loads across adjacent public device regions.
 * Runs only as the complete self-test kernel and never in a camera guest. */
.section .text
.balign 8
    adr x12, cases
step:
    ldr x9, [x12], #8
    cbz x9, finish
    ldr x10, [x9]
    ldr x11, [x9]
    ldrh w13, [x9]
    ldr w14, [x9]
    ldrb w15, [x9]
    b step
.balign 8
cases:
#include "spans.inc"
    .quad 0
finish:
    .incbin "pose.img"
