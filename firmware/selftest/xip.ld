ENTRY(_start)
MEMORY {
    APP (rx) : ORIGIN = 0x80003000, LENGTH = 20K
    DLM (rw) : ORIGIN = 0x00200000, LENGTH = 64K
    /* 0x00210000..0x00213fff test, 0x00214000..0x0021ffff stack */
    /* AXI 0x01200000..0x01200fff USB, 0x01210000..0x01213fff test */
}
SECTIONS {
    .image : ALIGN(8) {
        KEEP(*(.start))
        *(.text .text.*)
        *(.rodata .rodata.* .srodata .srodata.*)
        . = ALIGN(16);
        __end_xip = .;
    } > APP
    .data : { *(.data .data.* .sdata .sdata.*) } > DLM
    ASSERT(SIZEOF(.data) == 0, "No writable initializers")
    .bss (NOLOAD) : ALIGN(8) {
        __bss = .;
        *(.bss .bss.* .sbss .sbss.* COMMON)
        . = ALIGN(8);
        __bss_end = .;
    } > DLM
    /DISCARD/ : { *(.comment .eh_frame .riscv.attributes) }
}
