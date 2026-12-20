ENTRY(_start)
MEMORY {
    APP (rx) : ORIGIN = 0x80003000, LENGTH = 4K
}
SECTIONS {
    .image : ALIGN(8) {
        KEEP(*(.start))
        *(.text .text.*)
        *(.rodata .rodata.* .srodata .srodata.*)
        . = ALIGN(16);
    } > APP
    .ram : { *(.data .data.* .sdata .sdata.* .bss .bss.* .sbss .sbss.* COMMON) } > APP
    ASSERT(SIZEOF(.ram) == 0, "No initialized or zero-initialized RAM allowed")
    /DISCARD/ : { *(.comment .eh_frame .riscv.attributes) }
}
