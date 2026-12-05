#include "w5500.h"
#include "board.h"

/* Block select */
#define BSB_COMMON   0x00
#define BSB_SREG(s)  ((uint8_t)(((s) << 2) + 1))
#define BSB_TXB(s)   ((uint8_t)(((s) << 2) + 2))
#define BSB_RXB(s)   ((uint8_t)(((s) << 2) + 3))

/* Thanh ghi chung */
#define MR       0x0000
#define GAR      0x0001
#define SUBR     0x0005
#define SHAR     0x0009
#define SIPR     0x000F
#define PHYCFGR  0x002E
#define VERSIONR 0x0039

/* Thanh ghi socket */
#define Sn_MR       0x0000
#define Sn_CR       0x0001
#define Sn_IR       0x0002
#define Sn_SR       0x0003
#define Sn_PORT     0x0004
#define Sn_KPALVTR  0x002F
#define Sn_TX_FSR   0x0020
#define Sn_TX_WR    0x0024
#define Sn_RX_RSR   0x0026
#define Sn_RX_RD    0x0028

#define CR_OPEN   0x01
#define CR_LISTEN 0x02
#define CR_DISCON 0x08
#define CR_CLOSE  0x10
#define CR_SEND   0x20
#define CR_RECV   0x40

#define IR_SEND_OK 0x10
#define IR_TIMEOUT 0x08

#define CS_LOW()  (GPIOB->BSRR = 1u << (12 + 16))
#define CS_HIGH() (GPIOB->BSRR = 1u << 12)

static uint8_t spi_xfer(uint8_t b)
{
    while (!(SPI2->SR & 2u)) {}                         /* TXE */
    SPI2->DR = b;
    while (!(SPI2->SR & 1u)) {}                         /* RXNE */
    return (uint8_t)SPI2->DR;
}

static void xfer(uint16_t addr, uint8_t bsb, bool wr, uint8_t *buf, uint16_t len)
{
    CS_LOW();
    spi_xfer((uint8_t)(addr >> 8));
    spi_xfer((uint8_t)addr);
    spi_xfer((uint8_t)((bsb << 3) | (wr ? 0x04 : 0x00)));     /* VDM */
    for (uint16_t i = 0; i < len; i++) {
        uint8_t r = spi_xfer(wr ? buf[i] : 0);
        if (!wr) buf[i] = r;
    }
    CS_HIGH();
}

static uint8_t rd8(uint16_t a, uint8_t bsb) { uint8_t v; xfer(a, bsb, false, &v, 1); return v; }
static void wr8(uint16_t a, uint8_t bsb, uint8_t v) { xfer(a, bsb, true, &v, 1); }
static uint16_t rd16(uint16_t a, uint8_t bsb)
{
    uint8_t b[2];
    xfer(a, bsb, false, b, 2);
    return (uint16_t)((b[0] << 8) | b[1]);
}
static void wr16(uint16_t a, uint8_t bsb, uint16_t v)
{
    uint8_t b[2] = {(uint8_t)(v >> 8), (uint8_t)v};
    xfer(a, bsb, true, b, 2);
}
/* RSR/FSR co the doi giua 2 byte -> doc den khi 2 lan bang nhau (khuyen nghi cua WIZnet) */
static uint16_t rd16_stable(uint16_t a, uint8_t bsb)
{
    uint16_t v1, v2 = rd16(a, bsb);
    do { v1 = v2; v2 = rd16(a, bsb); } while (v1 != v2);
    return v2;
}

static void sock_cmd(int s, uint8_t cmd)
{
    wr8(Sn_CR, BSB_SREG(s), cmd);
    uint32_t t0 = millis();
    while (rd8(Sn_CR, BSB_SREG(s)) && (uint32_t)(millis() - t0) < 100) {}
}

void w5500_spi_init(void)
{
    RCC->APB1ENR |= 1u << 14;                           /* SPI2 */
    (void)RCC->APB1ENR;

    /* PB13/14/15 AF5, toc do cao; PB12 CS output; PD8 RST output; PD9 INT input keo len */
    GPIOB->AFR[1] = (GPIOB->AFR[1] & ~(0xFFFu << 20)) | (5u << 20) | (5u << 24) | (5u << 28);
    GPIOB->OSPEEDR |= (3u << 24) | (3u << 26) | (3u << 28) | (3u << 30);
    GPIOB->BSRR = 1u << 12;
    GPIOB->MODER = (GPIOB->MODER & ~(0xFFu << 24)) | (1u << 24) | (2u << 26) | (2u << 28) | (2u << 30);

    GPIOD->BSRR = 1u << 8;
    GPIOD->MODER = (GPIOD->MODER & ~(0xFu << 16)) | (1u << 16);
    GPIOD->PUPDR = (GPIOD->PUPDR & ~(3u << 18)) | (1u << 18);

    /* Master, mode 0, 42MHz/4 = 10.5MHz (an toan voi module cam qua socket), NSS mem */
    SPI2->CR1 = (1u << 9) | (1u << 8) | (1u << 2) | (1u << 3);
    SPI2->CR1 |= 1u << 6;                               /* SPE */
}

bool w5500_init(const uint8_t ip[4], const uint8_t mask[4], const uint8_t gw[4], const uint8_t mac[6])
{
    GPIOD->BSRR = 1u << (8 + 16);                       /* RST thap >= 500us */
    delay_ms(2);
    GPIOD->BSRR = 1u << 8;
    delay_ms(60);                                       /* cho PLL noi on dinh */

    if (rd8(VERSIONR, BSB_COMMON) != 0x04) return false;

    wr8(MR, BSB_COMMON, 0x80);                          /* soft reset */
    uint32_t t0 = millis();
    while ((rd8(MR, BSB_COMMON) & 0x80) && (uint32_t)(millis() - t0) < 100) {}

    xfer(GAR, BSB_COMMON, true, (uint8_t *)gw, 4);
    xfer(SUBR, BSB_COMMON, true, (uint8_t *)mask, 4);
    xfer(SHAR, BSB_COMMON, true, (uint8_t *)mac, 6);
    xfer(SIPR, BSB_COMMON, true, (uint8_t *)ip, 4);
    return true;
}

bool w5500_alive(const uint8_t ip[4])
{
    if (rd8(VERSIONR, BSB_COMMON) != 0x04) return false;
    uint8_t cur[4];
    xfer(SIPR, BSB_COMMON, false, cur, 4);
    for (int i = 0; i < 4; i++)
        if (cur[i] != ip[i]) return false;
    return true;
}

bool w5500_link_up(void) { return rd8(PHYCFGR, BSB_COMMON) & 0x01; }

bool w5500_tcp_listen(int s, uint16_t port)
{
    sock_cmd(s, CR_CLOSE);
    wr8(Sn_IR, BSB_SREG(s), 0xFF);
    wr8(Sn_MR, BSB_SREG(s), 0x21);                      /* TCP, no delayed ACK */
    wr16(Sn_PORT, BSB_SREG(s), port);
    wr8(Sn_KPALVTR, BSB_SREG(s), 2);                    /* keep-alive 10s: phat hien client chet */
    sock_cmd(s, CR_OPEN);
    if (rd8(Sn_SR, BSB_SREG(s)) != SOCK_INIT) return false;
    sock_cmd(s, CR_LISTEN);
    return rd8(Sn_SR, BSB_SREG(s)) == SOCK_LISTEN;
}

uint8_t w5500_status(int s) { return rd8(Sn_SR, BSB_SREG(s)); }
void w5500_disconnect(int s) { sock_cmd(s, CR_DISCON); }
void w5500_close(int s) { sock_cmd(s, CR_CLOSE); }
uint16_t w5500_rx_size(int s) { return rd16_stable(Sn_RX_RSR, BSB_SREG(s)); }

void w5500_peek(int s, uint8_t *buf, uint16_t len)
{
    uint16_t rd = rd16(Sn_RX_RD, BSB_SREG(s));
    xfer(rd, BSB_RXB(s), false, buf, len);              /* W5500 tu quay vong dia chi trong buffer */
}

void w5500_recv(int s, uint8_t *buf, uint16_t len)
{
    uint16_t rd = rd16(Sn_RX_RD, BSB_SREG(s));
    if (buf) xfer(rd, BSB_RXB(s), false, buf, len);
    wr16(Sn_RX_RD, BSB_SREG(s), (uint16_t)(rd + len));
    sock_cmd(s, CR_RECV);
}

bool w5500_send(int s, const uint8_t *buf, uint16_t len)
{
    uint32_t t0 = millis();
    while (rd16_stable(Sn_TX_FSR, BSB_SREG(s)) < len) {
        if (rd8(Sn_SR, BSB_SREG(s)) != SOCK_ESTABLISHED || (uint32_t)(millis() - t0) > 200) return false;
    }
    uint16_t wr = rd16(Sn_TX_WR, BSB_SREG(s));
    xfer(wr, BSB_TXB(s), true, (uint8_t *)buf, len);
    wr16(Sn_TX_WR, BSB_SREG(s), (uint16_t)(wr + len));
    sock_cmd(s, CR_SEND);

    /* doi SEND_OK truoc khi cho phep lenh SEND tiep theo */
    t0 = millis();
    for (;;) {
        uint8_t ir = rd8(Sn_IR, BSB_SREG(s));
        if (ir & IR_SEND_OK) { wr8(Sn_IR, BSB_SREG(s), IR_SEND_OK); return true; }
        if ((ir & IR_TIMEOUT) || (uint32_t)(millis() - t0) > 500) {
            wr8(Sn_IR, BSB_SREG(s), IR_TIMEOUT);
            return false;
        }
    }
}
