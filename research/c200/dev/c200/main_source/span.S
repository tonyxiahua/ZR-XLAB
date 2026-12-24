/* Only for the generated length test. Check the private numeric pattern
 * immediately after this header. No external input or system calls.
 */
.section .text
.balign 8
    adr x0, body
    ldr x1, words
    ldr x2, seed
1:  ldr x3, [x0], #8
    cmp x3, x2
    b.ne fail
    add x2, x2, #1
    subs x1, x1, #1
    b.ne 1b
    /* A non-page-aligned short tail is part of the test. */
    mov x1, #5
2:  ldrb w3, [x0], #1
    and w4, w2, #255
    cmp w3, w4
    b.ne fail
    lsr x2, x2, #8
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
