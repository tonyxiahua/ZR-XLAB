/* Fixed, locally generated messages for the public QEMU virtual PIO model.
 * Included from receiver.S. Never sends to a host device; no external input.
 * The order is a test variable, not a recovered D2.5 trace. */
choose:
    mov x17, #0
    ldrb w4, [x9],#1
    cbz w4,next
    cmp w4,#1
    b.ne ask_battery
    adr x7,mode_request
    adr x17,mode_reply
    b start_query
ask_battery:
    cmp w4,#4
    b.ne finish
    adr x7,battery_request
    adr x17,battery_reply
start_query:
    /* Channel 0 is the paired outgoing channel on this virtual board. */
    sub x6,x10,#0x100
    mov w4,#0xf00
    str w4,[x6,#0x10]
tx_wait:
#ifdef EARLY
    /* In the crossed test the other side is inviting a read instead.
     * Poll the model at the same pace as the receiver. A tight MMIO loop
     * would otherwise consume host time with little virtual progress. */
    mov w3,#0x10000
tx_pace:
    subs w3,w3,#1
    b.ne tx_pace
#endif
    ldr w4,[x26]
    tbz w4,#2,tx_wait
    mov w4,#1
    str w4,[x6,#0x3c]
    mov w8,#2
tx_half:
    mov w3,#64
tx_fill:
    ldrh w4,[x7],#2
    str w4,[x6]
    subs w3,w3,#1
    b.ne tx_fill
    mov w3,#64
tx_drain:
    ldr w4,[x6,#0x14]
    tbnz w4,#5,tx_drain
    ldr w4,[x6,#4]
    cbnz w4,finish
    subs w3,w3,#1
    b.ne tx_drain
    subs w8,w8,#1
    b.ne tx_half
    str wzr,[x6,#0x3c]
#ifdef EARLY
    cmp w20,#2
    b.ne next
    mov x28,x17
    mov x17,#0
#endif
    b next
requests:
    .byte FIRST_QUERY, SECOND_QUERY, 0

/* family, channel, size, body[0], body[4]. All other body bytes zero.
 * EXPECT_* can differ only in a negative test, never in a request. */
.balign 8
.macro packet family,channel,length,kind,value
    .byte \family,\channel,\length
    .zero 5
    .byte \kind,0,0,0,\value
    .zero 239
    .byte 1,1,0,255-(\family+\channel+\length+\kind+\value+2)
.endm
mode_request:
    packet 1,2,5,8,9
mode_reply:
    packet 1,1,5,9,EXPECT_MODE
battery_request:
    packet 4,2,8,2,1
battery_reply:
    packet 4,1,112,3,EXPECT_BATTERY
