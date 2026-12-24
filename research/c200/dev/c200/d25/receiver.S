/*
 * Authored AArch64 receiver for the public emulator's virtual PIO channel.
 * No images, RAM inspection, physical device, interrupts or external services.
 * Consume the four built-in model frames and twelve key-down/key-up pairs.
 * The optional DIALOG builds also exercise two virtual request/reply pairs.
 * A virtual sample request is the only progress indicator. A mismatched
 * event must stop progress, including when the key was released too early.
 */
.section .text
.global _start
_start:
    ldr x10, =VIRTUAL_PIO
    ldr x0, =VIRTUAL_SENSOR
    adr x21, expected
    mov w20, #0
#ifdef DIALOG
    adr x9, requests
    mov x17, #0                 /* optional, full-frame reply expectation */
#endif
    mov w11, #0xf00
    str w11, [x10,#0x10]          /* model width 16 */
next:
    /* Only the virtual MCU may invite a new PIO read. */
    ldr x26, =VIRTUAL_LINK
invite:
    mov w27,#0x10000
pace:
    subs w27,w27,#1
    b.ne pace
    ldr w27,[x26]
    tbz w27,#3,invite
    mov w11, #1
    str w11, [x10,#0x3c]
    mov w12, #0
    mov w13, #0
    mov w14, #0
    mov w15, #0
    mov w16, #0
#ifdef DIALOG
    mov w5, #0
#endif
half:
    mov w11, #64
enqueue:
    str wzr, [x10]
    subs w11,w11,#1
    b.ne enqueue
read:
    ldr w11,[x10,#0x14]
    tbz w11,#5,word
    /* Give the TCG virtual clock time to reach its next timer. */
    mov w11, #32768
spin:
    subs w11,w11,#1
    b.ne spin
    b read
word:
    ldr w11,[x10,#4]
#ifdef DIALOG
    cbz x17,ordinary
    ldrh w4,[x17,w12,uxtw #1]
    eor w4,w4,w11
    orr w5,w5,w4
ordinary:
#endif
    cmp w12,#0
    csel w13,w11,w13,eq
    cmp w12,#1
    csel w14,w11,w14,eq
    cmp w12,#4
    csel w22,w11,w22,eq
    cmp w12,#6
    csel w23,w11,w23,eq
    cmp w12,#10
    csel w24,w11,w24,eq
    cmp w12,#18
    csel w25,w11,w25,eq
    cmp w12,#21
    b.ne vertical
    orr w15,w15,w11
vertical:
    cmp w12,#22
    b.ne menu
    orr w15,w15,w11,lsl #1
menu:
    cmp w12,#37
    b.ne selector
    orr w15,w15,w11,lsl #4
selector:
    cmp w12,#47
    csel w16,w11,w16,eq
    add w12,w12,#1
    cmp w12,#64
    b.eq half
    cmp w12,#128
    b.ne read
    str wzr,[x10,#0x3c]
#ifdef DIALOG
    cbz x17,check_input
    cbnz w5,finish              /* consume even an unexpected reply in full */
    b ack
check_input:
#endif
    ldrh w11,[x21]
    cmp w13,w11
    b.ne finish
    ldrh w11,[x21,#2]
    cmp w14,w11
    b.ne finish
    /* Check the model's public seed format, including the two fields
     * where the old host peer and embedded controller disagree. */
    cmp w20,#2
    b.hs clock_or_keys
    cmp w22,#3
    b.ne finish
    cbnz w20,battery
    cmp w25,#2
    b.ne finish
    b ack
battery:
    cbnz w23,finish
    b ack
clock_or_keys:
    cmp w22,#1
    b.ne finish
    cmp w20,#2
    b.ne keys
    cmp w24,#RTC_FLAG
    b.ne finish
    b ack
keys:
    cmp w23,#1
    b.ne finish
    ldrh w11,[x21,#4]
    cmp w15,w11
    b.ne finish
    lsr w16,w16,#8
    cmp w16,#SELECTOR
    b.ne finish
ack:
    mov w1, #0x46
    str w1, [x0]
    mov w2, #0x1f
    str w2, [x0,#12]
    mov w8, #0x68
    str w8, [x0,#8]
    mov w1, #7
    str w1, [x0]
    mov w2, #6
    str w2, [x0,#20]
    str w8, [x0,#8]
    mov w3, #6
drain:
    ldr w4, [x0,#12]
    subs w3,w3,#1
    b.ne drain
#ifdef DIALOG
    cbnz x17,choose
#endif
    add w20,w20,#1
    add x21,x21,#6
#ifdef DIALOG
#ifdef EARLY
    /* After the initial battery frame, wait for one transmit invitation.
     * The clock and keys are queued ahead of the resulting reply. */
    cmp w20,#2
    b.eq choose
    cmp w20,#4
    b.ne next
    mov x17,x28
    b next
#else
    cmp w20,#4
    b.eq choose
#endif
#endif
    cmp w20,#28
    b.eq finish
    b next
finish:
    wfi
    b finish
.balign 4
expected:
    .short 0x101,128,0
    .short 0x104,112,0
    .short 0x107,14,0
    .short 0x102,124,0
    /* Distinct column and row weights for the five menu controls. */
    .irp v,4096,4096,4096,4096,256,512,512,512,512,1,2,1
        .short 0x102,124,\v
        .short 0x102,124,0
    .endr
    .balign 8
    .ltorg
#ifdef DIALOG
#include "dialog.S"
#endif
