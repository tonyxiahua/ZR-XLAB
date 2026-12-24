/* Isolated ARM fixture. QEMU models only. No firmware or host service calls. */
.section .text
.global _start
_start:
    ldr x0, =VIRTUAL_SENSOR
    bl sample
    adr x2, expected
    mov w3, #6
compare_sample:
    ldr w4, [x0, #12]
    ldrb w5, [x2], #1
    cmp w4, w5
    b.ne done
    subs w3,w3,#1
    b.ne compare_sample
    bl sample
    mov w3, #6
drain:
    ldr w4, [x0, #12]
    subs w3,w3,#1
    b.ne drain
done:
    wfi
    b done
sample:
    mov w6, #6
    mov w7, #0x1f
    mov w8, #0x68
    mov w9, #7
    str w6, [x0]
    str w7, [x0,#12]
    str w8, [x0,#8]
    str w9, [x0]
    str w6, [x0,#20]
    str w8, [x0,#8]
    ret
expected:
    .short 13,17,-21
    .balign 8
    .ltorg
