#include <string.h>
#include "app.h"
#include "analog.h"
#include "config.h"

/* Holding register float k (0..8) lay tu kenh AI nao (0-based) */
static const uint8_t hr_ai[NUM_HR_FLOATS] = {
    0,  /* 40001 Do am          <- AI1 */
    1,  /* 40003 Nhiet do       <- AI2 */
    2,  /* 40005 N2O            <- AI3 */
    3,  /* 40007 VAC            <- AI4 */
    4,  /* 40009 MA4            <- AI5 */
    5,  /* 40011 SA7            <- AI6 */
    6,  /* 40013 CO2            <- AI7 */
    7,  /* 40015 O2             <- AI8 */
    8,  /* 40017 Ap suat phong  <- AI9 */
};

/* Cap coil loai tru nhau (dong co ban mo 2 chieu): bat mot coil se tat coil kia,
 * va chi bat sau thoi gian chet de dong co dung han. */
static const uint8_t pairs[][2] = {
    {15, 16},   /* Up / Down            */
    {17, 18},   /* Back up / Back down  */
    {19, 20},   /* Trendelenburg / Reverse */
    {21, 22},   /* Tilt left / Tilt right */
};
#define DEADTIME_MS 300

static bool     cmd[NUM_COILS];         /* trang thai duoc lenh (doc lai qua FC01) */
static bool     out[NUM_COILS];         /* trang thai thuc te dang xuat */
static uint32_t on_at[NUM_COILS];       /* thoi diem lenh ON gan nhat (cho max_on) */
static uint32_t enable_at[NUM_COILS];   /* khong bat truoc thoi diem nay (thoi gian chet) */
static uint32_t last_comm;
static bool     comm_seen, comm_lost, link_up;

static void set_out(int i, bool on)
{
    out[i] = on;
    out_write(i, on);
}

static int partner(int i)
{
    for (unsigned k = 0; k < sizeof pairs / sizeof pairs[0]; k++) {
        if (pairs[k][0] == i) return pairs[k][1];
        if (pairs[k][1] == i) return pairs[k][0];
    }
    return -1;
}

void app_init(void)
{
    for (int i = 0; i < NUM_COILS; i++) { cmd[i] = false; set_out(i, false); }
}

void app_comm_activity(void)
{
    last_comm = millis();
    comm_seen = true;
    comm_lost = false;
}

bool app_comm_lost(void) { return comm_lost; }
void app_set_link(bool up) { link_up = up; }

bool app_coil_get(int i) { return i >= 0 && i < NUM_COILS && cmd[i]; }

void app_coil_set(int i, bool on)
{
    if (i < 0 || i >= NUM_COILS) return;
    uint32_t now = millis();
    if (on) {
        int p = partner(i);
        if (p >= 0 && (cmd[p] || out[p])) {
            cmd[p] = false;
            set_out(p, false);
            enable_at[i] = now + DEADTIME_MS;
        } else if (!cmd[i]) {
            enable_at[i] = now;
        }
        cmd[i] = true;
        on_at[i] = now;                 /* moi lenh ON deu gia han max_on (kieu nut giu) */
    } else {
        cmd[i] = false;
        set_out(i, false);
    }
}

void app_task(void)
{
    uint32_t now = millis();

    if (comm_seen && g_cfg.comm_timeout_ms && (uint32_t)(now - last_comm) > g_cfg.comm_timeout_ms)
        comm_lost = true;

    for (int i = 0; i < NUM_COILS; i++) {
        if (comm_lost && (g_cfg.loss_mask & (1u << i)) && cmd[i]) cmd[i] = false;
        if (cmd[i] && g_cfg.max_on_ms[i] && (uint32_t)(now - on_at[i]) >= g_cfg.max_on_ms[i]) cmd[i] = false;

        bool want = cmd[i] && (int32_t)(now - enable_at[i]) >= 0;
        if (want != out[i]) set_out(i, want);
    }
}

static uint16_t float_word(float f, int word)
{
    uint32_t u;
    memcpy(&u, &f, 4);
    bool hi = (word == 0) ^ (g_cfg.swap_words != 0);
    return hi ? (uint16_t)(u >> 16) : (uint16_t)u;
}

bool app_hr_get(int i, uint16_t *v)
{
    if (i < 0 || i >= HR_COUNT) return false;
    *v = float_word(g_ai.value[hr_ai[i / 2]], i & 1);
    return true;
}

bool app_ir_get(int i, uint16_t *v)
{
    if (i < 0 || i >= IR_COUNT) return false;
    uint32_t up = millis() / 1000u;
    if (i < 20)       *v = float_word(g_ai.ma[i / 2], i & 1);
    else if (i < 30)  *v = g_ai.raw[i - 20];
    else if (i == 30) *v = g_ai.fault;
    else if (i == 31) *v = (uint16_t)((link_up ? 1u : 0u) | (board_hse_ok() ? 2u : 0u) | (comm_lost ? 4u : 0u));
    else if (i == 32) *v = (uint16_t)(up >> 16);
    else if (i == 33) *v = (uint16_t)up;
    else              *v = FW_VERSION;
    return true;
}
