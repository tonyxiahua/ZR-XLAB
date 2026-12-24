ENTRY(_start)
SECTIONS {
    . = 0;
    .text : { KEEP(*(.text.entry)) *(.text*) }
    .rodata : { *(.rodata*) }
    .data : { *(.data*) }
    .bss (NOLOAD) : {
        . = ALIGN(16);
        __bss_start = .;
        *(.bss*) *(COMMON)
        . = ALIGN(16);
        __bss_end = .;
        . += 16384;
        __stack_top = .;
    }
    /* Materialize zero fill for a standalone flat image without an OS loader. */
    .end : { BYTE(0) }
    /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
    ASSERT(__stack_top < 0x80000, "Diagnostic must fit the small, self-contained image")
}
