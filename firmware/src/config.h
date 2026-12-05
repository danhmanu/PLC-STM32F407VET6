#ifndef CONFIG_H
#define CONFIG_H
#include <stdint.h>
#include "board.h"

/* Cau hinh luu o sector 7 flash (0x08060000, 128KB) - linker da chua san vung nay. */
typedef struct {
    uint32_t magic;
    uint32_t version;
    uint8_t  ip[4], mask[4], gw[4];
    uint8_t  mac[6];
    uint8_t  swap_words;                /* 0 = float ABCD (word cao truoc), 1 = CDAB */
    uint8_t  pad;
    float    rmin[NUM_AI], rmax[NUM_AI];        /* gia tri ky thuat tai 4mA / 20mA */
    float    cal_off[NUM_AI], cal_gain[NUM_AI]; /* mA_dung = (mA_do - off) * gain */
    uint32_t comm_timeout_ms;           /* mat Modbus qua thoi gian nay -> tat coil trong loss_mask */
    uint32_t loss_mask;                 /* bit n = coil n */
    uint32_t max_on_ms[NUM_COILS];      /* 0 = khong gioi han */
    uint32_t crc;
} cfg_t;

extern cfg_t g_cfg;

void cfg_defaults(void);
void cfg_load(void);                    /* doc tu flash, sai CRC thi dung mac dinh */
int  cfg_save(void);                    /* 0 = OK */
uint32_t crc32(const void *data, uint32_t len);

#endif
