#include "modbus.h"
#include "w5500.h"
#include "app.h"
#include "config.h"
#include "uart.h"

#define EX_ILLEGAL_FUNCTION 0x01
#define EX_ILLEGAL_ADDRESS  0x02
#define EX_ILLEGAL_VALUE    0x03

#define ADU_MAX     260
#define IDLE_MS     120000u             /* client im lang qua 2 phut -> dong ket noi */

static bool     chip_ok, link;
static uint32_t last_check, last_rx[MB_SOCKETS];
static uint8_t  adu[ADU_MAX], tx[ADU_MAX];

static uint16_t be16(const uint8_t *p) { return (uint16_t)((p[0] << 8) | p[1]); }
static void put16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)(v >> 8); p[1] = (uint8_t)v; }

static uint16_t exception(uint8_t fc, uint8_t code, uint8_t *resp)
{
    resp[0] = fc | 0x80;
    resp[1] = code;
    return 2;
}

uint16_t mb_pdu(const uint8_t *req, uint16_t len, uint8_t *resp)
{
    uint8_t fc = req[0];
    if (fc != 0x01 && fc != 0x03 && fc != 0x04 && fc != 0x05 && fc != 0x06 && fc != 0x0F && fc != 0x10)
        return exception(fc, EX_ILLEGAL_FUNCTION, resp);
    if (len < 5) return exception(fc, EX_ILLEGAL_VALUE, resp);
    uint16_t addr = be16(req + 1), qty = be16(req + 3);

    switch (fc) {
    case 0x01: {                                        /* Read Coils */
        if (qty < 1 || qty > 2000) return exception(fc, EX_ILLEGAL_VALUE, resp);
        if (addr + qty > NUM_COILS) return exception(fc, EX_ILLEGAL_ADDRESS, resp);
        uint8_t nb = (uint8_t)((qty + 7) / 8);
        resp[0] = fc;
        resp[1] = nb;
        for (int i = 0; i < nb; i++) resp[2 + i] = 0;
        for (int i = 0; i < qty; i++)
            if (app_coil_get(addr + i)) resp[2 + i / 8] |= (uint8_t)(1u << (i % 8));
        return (uint16_t)(2 + nb);
    }
    case 0x03:                                          /* Read Holding Registers */
    case 0x04: {                                        /* Read Input Registers */
        if (qty < 1 || qty > 125) return exception(fc, EX_ILLEGAL_VALUE, resp);
        resp[0] = fc;
        resp[1] = (uint8_t)(qty * 2);
        for (int i = 0; i < qty; i++) {
            uint16_t v;
            bool ok = fc == 0x03 ? app_hr_get(addr + i, &v) : app_ir_get(addr + i, &v);
            if (!ok) return exception(fc, EX_ILLEGAL_ADDRESS, resp);
            put16(resp + 2 + i * 2, v);
        }
        return (uint16_t)(2 + qty * 2);
    }
    case 0x05: {                                        /* Write Single Coil */
        if (qty != 0xFF00 && qty != 0x0000) return exception(fc, EX_ILLEGAL_VALUE, resp);
        if (addr >= NUM_COILS) return exception(fc, EX_ILLEGAL_ADDRESS, resp);
        app_coil_set(addr, qty == 0xFF00);
        for (int i = 0; i < 5; i++) resp[i] = req[i];
        return 5;
    }
    case 0x0F: {                                        /* Write Multiple Coils */
        if (len < 6) return exception(fc, EX_ILLEGAL_VALUE, resp);
        uint8_t nb = req[5];
        if (qty < 1 || qty > 1968 || nb != (qty + 7) / 8 || len < 6 + nb)
            return exception(fc, EX_ILLEGAL_VALUE, resp);
        if (addr + qty > NUM_COILS) return exception(fc, EX_ILLEGAL_ADDRESS, resp);
        for (int i = 0; i < qty; i++) app_coil_set(addr + i, (req[6 + i / 8] >> (i % 8)) & 1u);
        for (int i = 0; i < 5; i++) resp[i] = req[i];
        return 5;
    }
    case 0x06:                                          /* Write Single Register */
    case 0x10:                                          /* Write Multiple Registers */
        /* Vung holding register la du lieu cam bien, chi doc */
        return exception(fc, EX_ILLEGAL_ADDRESS, resp);
    }
    return exception(fc, EX_ILLEGAL_FUNCTION, resp);
}

/* ---------------- Modbus TCP qua W5500 ---------------- */

static void start_chip(void)
{
    static int8_t reported = -1;        /* chi in khi trang thai thay doi */
    chip_ok = w5500_init(g_cfg.ip, g_cfg.mask, g_cfg.gw, g_cfg.mac);
    if (chip_ok)
        for (int s = 0; s < MB_SOCKETS; s++) w5500_tcp_listen(s, MB_PORT);
    if (chip_ok) {
        uart_puts("W5500 OK, IP ");
        uart_putip(g_cfg.ip);
        uart_puts(":502\n");
    } else if (reported != 0) {
        uart_puts("W5500 KHONG TRA LOI (kiem tra module/SPI)\n");
    }
    reported = chip_ok;
}

void net_init(void)
{
    w5500_spi_init();
    start_chip();
    last_check = millis();
}

void net_reconfigure(void) { start_chip(); }
bool net_ok(void) { return chip_ok; }
bool net_link(void) { return chip_ok && link; }

static void handle_socket(int s)
{
    uint16_t avail = w5500_rx_size(s);
    if (avail < 7) return;

    uint8_t hdr[7];
    w5500_peek(s, hdr, 7);
    uint16_t pid = be16(hdr + 2), len = be16(hdr + 4);
    if (pid != 0 || len < 2 || len > ADU_MAX - 6) {     /* khong phai Modbus TCP -> ngat */
        w5500_disconnect(s);
        return;
    }
    if (avail < 6 + len) return;                        /* chua nhan du khung */

    w5500_recv(s, adu, (uint16_t)(6 + len));
    last_rx[s] = millis();
    app_comm_activity();

    uint16_t plen = mb_pdu(adu + 7, (uint16_t)(len - 1), tx + 7);
    for (int i = 0; i < 4; i++) tx[i] = adu[i];         /* transaction id + protocol id */
    put16(tx + 4, (uint16_t)(plen + 1));
    tx[6] = adu[6];                                     /* unit id: chap nhan moi gia tri */
    w5500_send(s, tx, (uint16_t)(7 + plen));
}

void net_task(void)
{
    uint32_t now = millis();

    if ((uint32_t)(now - last_check) >= 1000) {
        last_check = now;
        /* Module mat nguon / reset (nhieu) -> khoi dong lai */
        if (!chip_ok || !w5500_alive(g_cfg.ip)) start_chip();
        link = chip_ok && w5500_link_up();
        app_set_link(link);
    }
    if (!chip_ok) return;

    for (int s = 0; s < MB_SOCKETS; s++) {
        switch (w5500_status(s)) {
        case SOCK_ESTABLISHED:
            if (last_rx[s] == 0) last_rx[s] = now;
            handle_socket(s);
            if ((uint32_t)(now - last_rx[s]) > IDLE_MS) w5500_disconnect(s);
            break;
        case SOCK_CLOSE_WAIT:
            w5500_disconnect(s);
            break;
        case SOCK_LISTEN:
        case SOCK_INIT:
            last_rx[s] = 0;
            break;
        case SOCK_CLOSED:
            last_rx[s] = 0;
            w5500_tcp_listen(s, MB_PORT);
            break;
        default:                                        /* SYNSENT/FIN_WAIT/... de chip tu xu ly */
            break;
        }
    }
}
