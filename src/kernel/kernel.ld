/* Linker script for the shared kernel (ROM region "kernel" in layout.json).
 * KERNEL_BASE is passed by tools/build_combined.py with --defsym, from layout.json.
 * The output is flattened with objcopy -O binary and copied into the image at KERNEL_BASE. */
ENTRY(boot_selector)

SECTIONS
{
    . = KERNEL_BASE;
    .text : {
        KEEP(*(.text.boot_selector))   /* must be first: the cartridge entry branch targets KERNEL_BASE */
        *(.text .text.*)
        *(.rodata .rodata.*)
    }
    /DISCARD/ : { *(.ARM.attributes) *(.comment) *(.note*) }
}
