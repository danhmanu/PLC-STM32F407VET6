#ifndef BOARD_H
#define BOARD_H
#include <stdint.h>
#include <stdbool.h>
#include "stm32f4.h"

#define FW_VERSION      0x0100          /* 1.00 */
#define FW_NAME         "PLC-OR STM32F407 Modbus TCP"

#define SYSCLK_HZ       168000000u
#define APB1_HZ         42000000u
#define APB2_HZ         84000000u

#define NUM_COILS       25              /* coil 0..24 theo bang Modbus */
#define NUM_DO_HW       16              /* so ngo ra transistor tren board */
#define NUM_AI          10              /* AI1..AI10 4-20mA */
#define NUM_HR_FLOATS   9               /* holding register 0..17 = 9 float */

extern volatile uint32_t g_ms;
static inline uint32_t millis(void) { return g_ms; }
void delay_ms(uint32_t ms);

void board_init(void);                  /* clock 168MHz, SysTick, GPIO */
bool board_hse_ok(void);
void out_write(int coil, bool on);      /* ghi chan vat ly cua coil */
void led_run(bool on);
void led_err(bool on);
void iwdg_start(void);
void iwdg_kick(void);
void system_reset(void);

#endif
