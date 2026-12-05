#include "uart.h"
#include "board.h"

#define RXBUF 128
static volatile uint8_t rxbuf[RXBUF];
static volatile uint8_t rx_head, rx_tail;

void USART1_IRQHandler(void)
{
    uint32_t sr = USART1->SR;
    if (sr & ((1u << 5) | (1u << 3))) {                 /* RXNE hoac ORE: doc DR de xoa co */
        uint8_t c = (uint8_t)USART1->DR;
        uint8_t n = (uint8_t)((rx_head + 1u) % RXBUF);
        if (n != rx_tail) { rxbuf[rx_head] = c; rx_head = n; }
    }
}

void uart_init(void)
{
    RCC->APB2ENR |= 1u << 4;                            /* USART1 */
    (void)RCC->APB2ENR;
    /* PA9 TX, PA10 RX: AF7, PA10 keo len */
    GPIOA->AFR[1] = (GPIOA->AFR[1] & ~(0xFFu << 4)) | (7u << 4) | (7u << 8);
    GPIOA->PUPDR = (GPIOA->PUPDR & ~(3u << 20)) | (1u << 20);
    GPIOA->MODER = (GPIOA->MODER & ~(0xFu << 18)) | (0xAu << 18);
    USART1->BRR = (APB2_HZ + 57600u) / 115200u;
    USART1->CR1 = (1u << 13) | (1u << 5) | (1u << 3) | (1u << 2);   /* UE, RXNEIE, TE, RE */
    NVIC_ISER(USART1_IRQn / 32) = 1u << (USART1_IRQn % 32);
}

int uart_getc(void)
{
    if (rx_head == rx_tail) return -1;
    uint8_t c = rxbuf[rx_tail];
    rx_tail = (uint8_t)((rx_tail + 1u) % RXBUF);
    return c;
}

void uart_putc(char c)
{
    while (!(USART1->SR & (1u << 7))) {}
    USART1->DR = (uint8_t)c;
}

void uart_puts(const char *s)
{
    while (*s) {
        if (*s == '\n') uart_putc('\r');
        uart_putc(*s++);
    }
}

void uart_putu(uint32_t v)
{
    char b[11];
    int i = 0;
    do { b[i++] = (char)('0' + v % 10u); v /= 10u; } while (v);
    while (i) uart_putc(b[--i]);
}

void uart_puti(int32_t v)
{
    if (v < 0) { uart_putc('-'); uart_putu((uint32_t)(-(v + 1)) + 1u); }
    else uart_putu((uint32_t)v);
}

void uart_putf(float v, int decimals)
{
    if (v != v) { uart_puts("NaN"); return; }
    if (v < 0) { uart_putc('-'); v = -v; }
    uint32_t scale = 1;
    for (int i = 0; i < decimals; i++) scale *= 10u;
    uint32_t x = (uint32_t)(v * (float)scale + 0.5f);
    uart_putu(x / scale);
    if (decimals) {
        uart_putc('.');
        uint32_t f = x % scale;
        for (uint32_t d = scale / 10u; d; d /= 10u) { uart_putc((char)('0' + f / d)); f %= d; }
    }
}

void uart_puthex(uint32_t v, int digits)
{
    for (int i = digits - 1; i >= 0; i--) uart_putc("0123456789ABCDEF"[(v >> (i * 4)) & 0xF]);
}

void uart_putip(const uint8_t ip[4])
{
    for (int i = 0; i < 4; i++) {
        if (i) uart_putc('.');
        uart_putu(ip[i]);
    }
}
