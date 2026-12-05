/* Bang vector + Reset_Handler cho STM32F407 (viet bang C, khong can file .s) */
#include <stdint.h>
#include "stm32f4.h"

extern uint32_t _sidata, _sdata, _edata, _sbss, _ebss, _estack;
int main(void);

void Reset_Handler(void);
void Default_Handler(void);
void HardFault_Handler(void);
void SysTick_Handler(void);
void USART1_IRQHandler(void);

__attribute__((section(".isr_vector"), used))
void (*const vectors[16 + 82])(void) = {
    [0]  = (void (*)(void))&_estack,
    [1]  = Reset_Handler,
    [2]  = Default_Handler,             /* NMI */
    [3]  = HardFault_Handler,
    [4]  = Default_Handler,             /* MemManage */
    [5]  = Default_Handler,             /* BusFault */
    [6]  = Default_Handler,             /* UsageFault */
    [11] = Default_Handler,             /* SVC */
    [12] = Default_Handler,             /* DebugMon */
    [14] = Default_Handler,             /* PendSV */
    [15] = SysTick_Handler,
    [16 + USART1_IRQn] = USART1_IRQHandler,
};

void Reset_Handler(void)
{
    SCB_CPACR |= 0xFu << 20;            /* bat FPU (CP10, CP11) truoc moi phep tinh float */
    __asm volatile("dsb\n isb");

    uint32_t *src = &_sidata, *dst = &_sdata;
    while (dst < &_edata) *dst++ = *src++;
    for (dst = &_sbss; dst < &_ebss;) *dst++ = 0;

    main();
    for (;;) {}
}

/* Loi nghiem trong: reset ngay (sau reset moi chan la input -> opto tat, ngo ra ve OFF) */
void HardFault_Handler(void)
{
    SCB_AIRCR = 0x05FA0004u;
    for (;;) {}
}
void Default_Handler(void) { HardFault_Handler(); }
