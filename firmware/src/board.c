#include "board.h"

volatile uint32_t g_ms;
static bool hse_ok;

typedef struct { GPIO_t *port; uint8_t pin; } pin_t;

/* Coil Modbus -> chan MCU.
 * Coil 0..15  -> DO1..DO16 (ngo ra transistor tren board, theo README phan "Gan chan").
 * Coil 16..24 -> PE2..PE10: board KHONG co mach ngo ra cho cac chan nay (dang de NC).
 *                Firmware van xuat muc logic 3.3V de dung cho board mo rong sau nay.
 * Muon doi coil nao ra DO nao thi chi can sua bang nay. */
static const pin_t coil_pin[NUM_COILS] = {
    {GPIOE, 1}, {GPIOE, 0}, {GPIOB, 9}, {GPIOB, 8},     /* DO1..DO4   coil 0..3  */
    {GPIOB, 7}, {GPIOB, 6}, {GPIOB, 5}, {GPIOB, 4},     /* DO5..DO8   coil 4..7  */
    {GPIOD, 7}, {GPIOD, 6}, {GPIOD, 5}, {GPIOD, 4},     /* DO9..DO12  coil 8..11 */
    {GPIOD, 3}, {GPIOD, 2}, {GPIOD, 1}, {GPIOD, 0},     /* DO13..DO16 coil 12..15 */
    {GPIOE, 2}, {GPIOE, 3}, {GPIOE, 4}, {GPIOE, 5},     /* mo rong    coil 16..19 */
    {GPIOE, 6}, {GPIOE, 7}, {GPIOE, 8}, {GPIOE, 9},     /* mo rong    coil 20..23 */
    {GPIOE, 10},                                        /* mo rong    coil 24     */
};

#define LED_RUN_PORT GPIOD
#define LED_RUN_PIN  12
#define LED_ERR_PORT GPIOD
#define LED_ERR_PIN  13

void SysTick_Handler(void) { g_ms++; }

void delay_ms(uint32_t ms)
{
    uint32_t t0 = g_ms;
    while ((uint32_t)(g_ms - t0) < ms) {}
}

/* HSE 8MHz -> PLL 168MHz. Neu thach anh khong chay thi dung HSI 16MHz (van 168MHz). */
static void clock_init(void)
{
    RCC->CR |= 1u << 16;                                /* HSEON */
    for (uint32_t i = 0; i < 500000u; i++)
        if (RCC->CR & (1u << 17)) { hse_ok = true; break; }

    FLASH->ACR = (1u << 8) | (1u << 9) | (1u << 10) | 5u;   /* prefetch, I/D cache, 5 WS */

    uint32_t pllm = hse_ok ? 8u : 16u;
    RCC->PLLCFGR = pllm | (336u << 6) | (0u << 16) /* P=2 */ | (7u << 24) /* Q=7 */ |
                   (hse_ok ? (1u << 22) : 0u);
    RCC->CFGR = (5u << 10) | (4u << 13);                /* APB1 /4 = 42MHz, APB2 /2 = 84MHz */
    RCC->CR |= 1u << 24;                                /* PLLON */
    while (!(RCC->CR & (1u << 25))) {}
    RCC->CFGR = (RCC->CFGR & ~3u) | 2u;                 /* SW = PLL */
    while (((RCC->CFGR >> 2) & 3u) != 2u) {}
}

static void gpio_output(GPIO_t *p, int pin)
{
    p->BSRR = 1u << (pin + 16);                         /* xuat 0 truoc khi bat output */
    p->OTYPER &= ~(1u << pin);
    p->PUPDR &= ~(3u << (pin * 2));
    p->OSPEEDR &= ~(3u << (pin * 2));
    p->MODER = (p->MODER & ~(3u << (pin * 2))) | (1u << (pin * 2));
}

void board_init(void)
{
    clock_init();
    SYSTICK->LOAD = SYSCLK_HZ / 1000u - 1u;
    SYSTICK->VAL = 0;
    SYSTICK->CTRL = 7;                                  /* HCLK, ngat, bat */

    RCC->AHB1ENR |= 0x1Fu;                              /* GPIOA..GPIOE */
    (void)RCC->AHB1ENR;

    for (int i = 0; i < NUM_COILS; i++) gpio_output(coil_pin[i].port, coil_pin[i].pin);
    gpio_output(LED_RUN_PORT, LED_RUN_PIN);
    gpio_output(LED_ERR_PORT, LED_ERR_PIN);
}

bool board_hse_ok(void) { return hse_ok; }

void out_write(int coil, bool on)
{
    if (coil < 0 || coil >= NUM_COILS) return;
    const pin_t *p = &coil_pin[coil];
    p->port->BSRR = on ? (1u << p->pin) : (1u << (p->pin + 16));
}

void led_run(bool on) { LED_RUN_PORT->BSRR = on ? (1u << LED_RUN_PIN) : (1u << (LED_RUN_PIN + 16)); }
void led_err(bool on) { LED_ERR_PORT->BSRR = on ? (1u << LED_ERR_PIN) : (1u << (LED_ERR_PIN + 16)); }

/* LSI ~32kHz /64 -> 500Hz, reload 4000 -> ~8s (du cho lan xoa sector flash 128KB, toi da 2s). */
void iwdg_start(void)
{
    IWDG->KR = 0xCCCC;
    IWDG->KR = 0x5555;
    IWDG->PR = 4;
    IWDG->RLR = 4000;
    while (IWDG->SR) {}
    IWDG->KR = 0xAAAA;
}

void iwdg_kick(void) { IWDG->KR = 0xAAAA; }

void system_reset(void)
{
    SCB_AIRCR = 0x05FA0004u;
    for (;;) {}
}
