/* STM32F407VET6: 512KB flash, 128KB SRAM (+64KB CCM khong dung).
 * Sector 7 (0x08060000, 128KB) danh cho luu cau hinh -> chuong trinh chi dung 384KB dau. */
MEMORY
{
    FLASH (rx)  : ORIGIN = 0x08000000, LENGTH = 384K
    RAM   (rwx) : ORIGIN = 0x20000000, LENGTH = 128K
}

_estack = ORIGIN(RAM) + LENGTH(RAM);

SECTIONS
{
    .isr_vector : { KEEP(*(.isr_vector)) } > FLASH

    .text : {
        *(.text*)
        *(.rodata*)
        . = ALIGN(4);
    } > FLASH

    .ARM.exidx : { *(.ARM.exidx*) } > FLASH

    _sidata = LOADADDR(.data);
    .data : {
        . = ALIGN(4);
        _sdata = .;
        *(.data*)
        . = ALIGN(4);
        _edata = .;
    } > RAM AT > FLASH

    .bss (NOLOAD) : {
        . = ALIGN(4);
        _sbss = .;
        *(.bss*)
        *(COMMON)
        . = ALIGN(4);
        _ebss = .;
    } > RAM

    /* chua toi thieu 4KB cho stack */
    ASSERT(_ebss + 4096 <= _estack, "Het RAM cho stack")
}
