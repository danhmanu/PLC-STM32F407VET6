#include "analog.h"
#include "config.h"

/* AI1..AI10 = PA0, PA1, PA2, PA3, PC0, PC1, PC2, PC3, PC4, PC5 = ADC1 kenh 0,1,2,3,10..15.
 * Shunt 120 ohm, VREF+ = REF3030 3.000V:  I(mA) = raw * 3000 / 4095 / 120. */
#define VREF_MV   3000.0f
#define SHUNT_OHM 120.0f
#define NSCAN     16                    /* so lan quet trong bo dem DMA vong */
#define PERIOD_MS 10                    /* chu ky tinh toan */

static const uint8_t ai_chan[NUM_AI] = {0, 1, 2, 3, 10, 11, 12, 13, 14, 15};
static volatile uint16_t dmabuf[NSCAN * NUM_AI];
static float filt[NUM_AI];
static bool first = true;
static uint32_t last;

ai_data_t g_ai;

void analog_init(void)
{
    RCC->AHB1ENR |= 1u << 22;                           /* DMA2 */
    RCC->APB2ENR |= 1u << 8;                            /* ADC1 */
    (void)RCC->APB2ENR;

    GPIOA->MODER |= 0xFFu;                              /* PA0..PA3 analog */
    GPIOC->MODER |= 0xFFFu;                             /* PC0..PC5 analog */

    ADC1->CR2 = 0;                                      /* dung ADC (khi khoi dong lai sau overrun) */

    /* DMA2 Stream0 Channel0: ADC1->DR -> dmabuf, 16 bit, vong */
    DMA2_S0->CR = 0;
    while (DMA2_S0->CR & 1u) {}
    DMA2_LIFCR = 0x3Du;
    DMA2_S0->PAR = (uint32_t)&ADC1->DR;
    DMA2_S0->M0AR = (uint32_t)dmabuf;
    DMA2_S0->NDTR = NSCAN * NUM_AI;
    DMA2_S0->CR = (2u << 16) | (1u << 13) | (1u << 11) | (1u << 10) | (1u << 8) | 1u;

    ADC_CCR = 1u << 16;                                 /* ADCCLK = 84/4 = 21MHz */
    ADC1->CR1 = 1u << 8;                                /* SCAN */
    ADC1->SMPR1 = 0x3FFFFu;                             /* kenh 10..15: 480 chu ky */
    ADC1->SMPR2 = 0xFFFu;                               /* kenh 0..3:   480 chu ky */
    uint32_t sq[3] = {0, 0, 0};
    for (int i = 0; i < NUM_AI; i++) sq[i / 6] |= (uint32_t)ai_chan[i] << ((i % 6) * 5);
    ADC1->SQR3 = sq[0];
    ADC1->SQR2 = sq[1];
    ADC1->SQR1 = ((NUM_AI - 1u) << 20) | sq[2];
    ADC1->CR2 = (1u << 9) | (1u << 8) | (1u << 1) | 1u; /* DDS, DMA, CONT, ADON */
    delay_ms(1);
    ADC1->CR2 |= 1u << 30;                              /* SWSTART */
}

void analog_task(void)
{
    uint32_t now = millis();
    if ((uint32_t)(now - last) < PERIOD_MS) return;
    last = now;

    /* Mat DMA (overrun) -> khoi dong lai ADC */
    if (ADC1->SR & (1u << 5)) {
        ADC1->SR = 0;
        analog_init();
        return;
    }

    uint16_t fault = 0;
    for (int ch = 0; ch < NUM_AI; ch++) {
        uint32_t sum = 0;
        for (int s = 0; s < NSCAN; s++) sum += dmabuf[s * NUM_AI + ch];
        float raw = (float)sum / NSCAN;
        /* loc IIR bac 1, hang so thoi gian ~80ms */
        filt[ch] = first ? raw : filt[ch] + (raw - filt[ch]) * 0.125f;

        float ma = filt[ch] * VREF_MV / 4095.0f / SHUNT_OHM;
        ma = (ma - g_cfg.cal_off[ch]) * g_cfg.cal_gain[ch];
        if (ma < AI_FAULT_LOW_MA || ma > AI_FAULT_HIGH_MA) fault |= 1u << ch;

        float lo = g_cfg.rmin[ch], hi = g_cfg.rmax[ch];
        float v = lo + (ma - 4.0f) * (hi - lo) / 16.0f;
        float vmin = lo < hi ? lo : hi, vmax = lo < hi ? hi : lo;
        if (v < vmin) v = vmin;
        if (v > vmax) v = vmax;

        g_ai.raw[ch] = (uint16_t)(filt[ch] + 0.5f);
        g_ai.ma[ch] = ma;
        g_ai.value[ch] = v;
    }
    g_ai.fault = fault;
    first = false;
}
