#include <string.h>
#include "config.h"

#define CFG_ADDR    0x08060000u
#define CFG_SECTOR  7u
#define CFG_MAGIC   0x504C4331u         /* "PLC1" */
#define CFG_VERSION 1u

_Static_assert(sizeof(cfg_t) % 4 == 0, "cfg_t phai chia het cho 4");

cfg_t g_cfg;

/* Thang do mac dinh cho 9 cam bien theo bang holding register.
 * Day chi la gia tri gia dinh - PHAI sua theo datasheet tung bo chuyen doi (lenh "scale"). */
static const float def_min[NUM_AI] = {0, 0, 0, -1.0f, 0, 0, 0, 0, -50.0f, 0};
static const float def_max[NUM_AI] = {100, 50, 10, 0, 10, 16, 10, 10, 50.0f, 100};

uint32_t crc32(const void *data, uint32_t len)
{
    const uint8_t *p = data;
    uint32_t c = 0xFFFFFFFFu;
    while (len--) {
        c ^= *p++;
        for (int k = 0; k < 8; k++) c = (c >> 1) ^ (0xEDB88320u & (0u - (c & 1u)));
    }
    return ~c;
}

void cfg_defaults(void)
{
    memset(&g_cfg, 0, sizeof g_cfg);
    g_cfg.magic = CFG_MAGIC;
    g_cfg.version = CFG_VERSION;
    static const uint8_t ip[4] = {192, 168, 1, 10}, mask[4] = {255, 255, 255, 0}, gw[4] = {192, 168, 1, 1};
    memcpy(g_cfg.ip, ip, 4);
    memcpy(g_cfg.mask, mask, 4);
    memcpy(g_cfg.gw, gw, 4);

    /* MAC "locally administered" (02:..) lay tu UID 96-bit cua chip -> moi board mot MAC khac nhau */
    const uint32_t *uid = (const uint32_t *)UID_BASE;
    uint32_t h = crc32(uid, 12);
    uint8_t mac[6] = {0x02, 0x50, (uint8_t)(h >> 24), (uint8_t)(h >> 16), (uint8_t)(h >> 8), (uint8_t)h};
    memcpy(g_cfg.mac, mac, 6);

    for (int i = 0; i < NUM_AI; i++) {
        g_cfg.rmin[i] = def_min[i];
        g_cfg.rmax[i] = def_max[i];
        g_cfg.cal_off[i] = 0.0f;
        g_cfg.cal_gain[i] = 1.0f;
    }

    /* An toan ban mo: coil 15..22 (Up/Down/Back/Trend/Reverse/Tilt) tu tat khi mat ket noi
     * va khong duoc giu ON qua 30s lien tuc (gui lai lenh ON se gia han). */
    g_cfg.comm_timeout_ms = 3000;
    g_cfg.loss_mask = 0;
    for (int c = 15; c <= 22; c++) {
        g_cfg.loss_mask |= 1u << c;
        g_cfg.max_on_ms[c] = 30000;
    }
}

void cfg_load(void)
{
    const cfg_t *f = (const cfg_t *)CFG_ADDR;
    if (f->magic == CFG_MAGIC && f->version == CFG_VERSION &&
        f->crc == crc32(f, sizeof(cfg_t) - 4)) {
        memcpy(&g_cfg, f, sizeof g_cfg);
    } else {
        cfg_defaults();
    }
}

static int flash_wait(void)
{
    while (FLASH->SR & (1u << 16)) {}                   /* BSY */
    return (FLASH->SR & 0xF0u) ? -1 : 0;                /* WRPERR/PGAERR/PGPERR/PGSERR */
}

int cfg_save(void)
{
    g_cfg.magic = CFG_MAGIC;
    g_cfg.version = CFG_VERSION;
    g_cfg.crc = crc32(&g_cfg, sizeof(cfg_t) - 4);

    int err = 0;
    iwdg_kick();
    FLASH->KEYR = 0x45670123u;
    FLASH->KEYR = 0xCDEF89ABu;
    flash_wait();
    FLASH->SR = 0xF1u;                                  /* xoa co loi + EOP */

    FLASH->CR = (2u << 8) | (CFG_SECTOR << 3) | (1u << 1);   /* PSIZE x32, SNB, SER */
    FLASH->CR |= 1u << 16;                              /* STRT */
    if (flash_wait()) err = -1;
    iwdg_kick();

    const uint32_t *src = (const uint32_t *)&g_cfg;
    volatile uint32_t *dst = (volatile uint32_t *)CFG_ADDR;
    FLASH->CR = (2u << 8) | 1u;                         /* PSIZE x32, PG */
    for (uint32_t i = 0; !err && i < sizeof(cfg_t) / 4; i++) {
        dst[i] = src[i];
        if (flash_wait()) err = -1;
    }
    FLASH->CR = 1u << 31;                               /* LOCK */

    /* reset data cache de doc lai dung noi dung moi */
    FLASH->ACR &= ~(1u << 10);
    FLASH->ACR |= 1u << 12;
    FLASH->ACR &= ~(1u << 12);
    FLASH->ACR |= 1u << 10;

    if (!err && memcmp((const void *)CFG_ADDR, &g_cfg, sizeof g_cfg) != 0) err = -1;
    return err;
}
