#ifndef APP_H
#define APP_H
#include <stdint.h>
#include <stdbool.h>
#include "board.h"

/* ---- Bang dia chi Modbus (dia chi 0-based tren duong truyen) ----
 * Coil 0..24            : ngo ra dieu khien (xem board.c: coil_pin)
 * Holding reg 0..17     : 9 float (2 word) - do am, nhiet do, N2O, VAC, MA4, SA7, CO2, O2, ap suat phong
 *                         chi doc; ghi se tra exception 02
 * Input reg  0..19      : AI1..AI10 dong dien mA (float)
 * Input reg 20..29      : AI1..AI10 ADC raw (0..4095)
 * Input reg 30          : bit loi AI (bit n = AI n+1 ngoai 3.8..20.5mA)
 * Input reg 31          : trang thai (bit0 link LAN, bit1 HSE OK, bit2 mat ket noi Modbus)
 * Input reg 32..33      : uptime giay (uint32, word cao truoc)
 * Input reg 34          : phien ban firmware (0x0100 = 1.00)
 */
#define HR_COUNT  (NUM_HR_FLOATS * 2)
#define IR_COUNT  35

void     app_init(void);
void     app_task(void);                /* hen gio an toan cho coil */
void     app_comm_activity(void);       /* goi moi khi nhan duoc 1 request Modbus hop le */
bool     app_comm_lost(void);

bool     app_coil_get(int i);
void     app_coil_set(int i, bool on);
bool     app_hr_get(int i, uint16_t *v);
bool     app_ir_get(int i, uint16_t *v);

void     app_set_link(bool up);

#endif
