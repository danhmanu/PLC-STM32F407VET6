#ifndef ANALOG_H
#define ANALOG_H
#include <stdint.h>
#include "board.h"

#define AI_FAULT_LOW_MA   3.8f          /* NAMUR: duoi muc nay = dut day */
#define AI_FAULT_HIGH_MA  20.5f         /* tren muc nay = qua dai / chap */

typedef struct {
    uint16_t raw[NUM_AI];               /* ADC trung binh 0..4095 */
    float    ma[NUM_AI];                /* dong da hieu chuan, mA */
    float    value[NUM_AI];             /* gia tri ky thuat theo rmin/rmax */
    uint16_t fault;                     /* bit n = AI(n+1) ngoai 3.8..20.5mA */
} ai_data_t;

extern ai_data_t g_ai;

void analog_init(void);
void analog_task(void);                 /* goi lien tuc trong vong lap chinh */

#endif
