/* Self-contained test for empty reset regions and public constants.
 * This program is the entire -kernel in its process. No camera code.
 */
.section .text
.balign 8
    /* The two NOR model timers run at 50 us. Use a deterministic delay. */
    mov x12, #0x2
    lsl x12, x12, #16
1:  subs x12, x12, #1
    b.ne 1b

    adr x12, runs
next_run:
    ldr x9, [x12], #8
    cbz x9, pass
    ldp w10, w11, [x12], #8
2:  ldrb w13, [x9], #1
    cmp w13, w11
    b.ne failed
    subs w10, w10, #1
    b.ne 2b
    b next_run
failed:
    wfi
    b failed
.balign 8
runs:
#include "runs.inc"
    .quad 0
.balign 8
pass:
    /* Signal end of exact comparison using the existing virtual pose test. */
    .incbin "pose.img"
