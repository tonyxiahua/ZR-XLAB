/* Bare-metal test for QEMU only. All addressing is program-relative. */
.section .text.entry, "ax"
.global _start
_start:
    adr x0, __stack_top
    mov sp, x0
    adr x1, __bss_start
    adr x2, __bss_end
1:  cmp x1, x2
    b.hs 2f
    stp xzr, xzr, [x1], #16
    b 1b
2:  bl test_main
3:  wfi
    b 3b

/* Only SYS_READC and SYS_WRITE0. No file, debug or system operations. */
.global get_char
get_char:
    mov x0, #7
    mov x1, xzr
    hlt #0xf000
    ret

.global put_text
put_text:
    mov x1, x0
    mov x0, #4
    hlt #0xf000
    ret
