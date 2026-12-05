#ifndef UART_H
#define UART_H
#include <stdint.h>

/* USART1 (PA9/PA10) qua CH340C - cung cong USB dung de nap code. 115200 8N1. */
void uart_init(void);
int  uart_getc(void);                   /* -1 neu chua co ky tu */
void uart_putc(char c);
void uart_puts(const char *s);
void uart_putu(uint32_t v);
void uart_puti(int32_t v);
void uart_putf(float v, int decimals);
void uart_puthex(uint32_t v, int digits);
void uart_putip(const uint8_t ip[4]);

#endif
