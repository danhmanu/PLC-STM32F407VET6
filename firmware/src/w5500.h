#ifndef W5500_H
#define W5500_H
#include <stdint.h>
#include <stdbool.h>

/* Module W5500 Lite tren SPI2: PB12 CS, PB13 SCK, PB14 MISO, PB15 MOSI, PD8 RST, PD9 INT (khong dung). */

#define SOCK_CLOSED      0x00
#define SOCK_INIT        0x13
#define SOCK_LISTEN      0x14
#define SOCK_ESTABLISHED 0x17
#define SOCK_CLOSE_WAIT  0x1C

void     w5500_spi_init(void);
bool     w5500_init(const uint8_t ip[4], const uint8_t mask[4], const uint8_t gw[4], const uint8_t mac[6]);
bool     w5500_alive(const uint8_t ip[4]);  /* chip con tra loi va giu dung IP */
bool     w5500_link_up(void);

bool     w5500_tcp_listen(int s, uint16_t port);
uint8_t  w5500_status(int s);
void     w5500_disconnect(int s);
void     w5500_close(int s);
uint16_t w5500_rx_size(int s);
void     w5500_peek(int s, uint8_t *buf, uint16_t len);   /* doc khong lay ra */
void     w5500_recv(int s, uint8_t *buf, uint16_t len);   /* doc va lay ra */
bool     w5500_send(int s, const uint8_t *buf, uint16_t len);

#endif
