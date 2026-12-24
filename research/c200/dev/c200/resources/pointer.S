/* Negative control for the public virtual bus. No sensor response is invented.
 * A one-byte read after selecting a bank is deliberately outside the sample
 * window. Never consume missing data or touch the real camera application. */
.section .text
.global _start
_start:
    ldr x0, =VIRTUAL_SENSOR
    mov w6, #6
    mov w7, #0x76
    mov w8, #0x68
    mov w9, #7
    str w6, [x0]
    str w7, [x0,#12]
    str wzr, [x0,#12]
    str w8, [x0,#8]
    str w9, [x0]
    mov w6, #1
    str w6, [x0,#20]
    str w8, [x0,#8]
1:  wfi
    b 1b
    .balign 8
    .ltorg
