/*
 * Self-contained I2C negative/positive control for the virtual QEMU ZR board.
 * No application, storage, IRQ shortcuts, debug service or host service calls.
 * A second sample proves the program checked the preceding data and statuses.
 */
.section .text
.global _start
_start:
    ldr x0, =VIRTUAL_SENSOR
    mov w8, #0x68
    mov w1, #6
    str w1, [x0]
    mov w2, #FIRST
    str w2, [x0, #12]
#if FIRST == 0x76
    mov w2, #BANK
    str w2, [x0, #12]
#endif
    str w8, [x0, #8]
    ldr w3, [x0, #16]
    cmp w3, #1
    b.ne finish
    str w3, [x0, #16]
    mov w9, #TRIES
retry:
    mov w1, #7
    str w1, [x0]
    mov w2, #REQUEST
    str w2, [x0, #20]
    str w8, [x0, #8]
    /* Require NACK alone, no RX data, then verify the write-one-to-clear. */
    ldr w3, [x0, #16]
    cmp w3, #4
    b.ne finish
    ldr w4, [x0, #4]
    tbnz w4, #5, finish
    str w3, [x0, #16]
    ldr w4, [x0, #16]
    cbnz w4, finish
    subs w9, w9, #1
    b.ne retry
    /* A new, in-range sample request must still work after that failure. */
    bl sample
    adr x2, expected
    mov w3, #6
check:
    ldr w4, [x0, #12]
    ldrb w5, [x2], #1
    cmp w4, w5
    b.ne finish
    subs w3, w3, #1
    b.ne check
    bl sample
    mov w3, #6
drain:
    ldr w4, [x0, #12]
    subs w3, w3, #1
    b.ne drain
finish:
    wfi
    b finish
sample:
    mov w1, #0x46
    str w1, [x0]
    mov w2, #0x1f
    str w2, [x0, #12]
    str w8, [x0, #8]
    mov w1, #7
    str w1, [x0]
    mov w2, #6
    str w2, [x0, #20]
    str w8, [x0, #8]
    ret
expected:
    .short 13,17,-21
    .balign 8
    .ltorg
