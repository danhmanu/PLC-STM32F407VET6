/* Dinh nghia thanh ghi toi thieu cho STM32F407 (chi nhung ngoai vi firmware dung).
 * Khong phu thuoc CMSIS/HAL de project tu bien dich duoc chi voi arm-none-eabi-gcc. */
#ifndef STM32F4_H
#define STM32F4_H
#include <stdint.h>

#define __IO volatile

typedef struct { __IO uint32_t MODER, OTYPER, OSPEEDR, PUPDR, IDR, ODR, BSRR, LCKR, AFR[2]; } GPIO_t;
#define GPIOA ((GPIO_t *)0x40020000u)
#define GPIOB ((GPIO_t *)0x40020400u)
#define GPIOC ((GPIO_t *)0x40020800u)
#define GPIOD ((GPIO_t *)0x40020C00u)
#define GPIOE ((GPIO_t *)0x40021000u)

typedef struct {
    __IO uint32_t CR, PLLCFGR, CFGR, CIR, AHB1RSTR, AHB2RSTR, AHB3RSTR, r0, APB1RSTR, APB2RSTR, r1, r2,
        AHB1ENR, AHB2ENR, AHB3ENR, r3, APB1ENR, APB2ENR, r4, r5, AHB1LPENR, AHB2LPENR, AHB3LPENR, r6,
        APB1LPENR, APB2LPENR, r7, r8, BDCR, CSR;
} RCC_t;
#define RCC ((RCC_t *)0x40023800u)

typedef struct { __IO uint32_t ACR, KEYR, OPTKEYR, SR, CR, OPTCR; } FLASH_t;
#define FLASH ((FLASH_t *)0x40023C00u)

typedef struct { __IO uint32_t CR1, CR2, SR, DR, CRCPR, RXCRCR, TXCRCR, I2SCFGR, I2SPR; } SPI_t;
#define SPI2 ((SPI_t *)0x40003800u)

typedef struct { __IO uint32_t SR, DR, BRR, CR1, CR2, CR3, GTPR; } USART_t;
#define USART1 ((USART_t *)0x40011000u)

typedef struct {
    __IO uint32_t SR, CR1, CR2, SMPR1, SMPR2, JOFR1, JOFR2, JOFR3, JOFR4, HTR, LTR, SQR1, SQR2, SQR3,
        JSQR, JDR1, JDR2, JDR3, JDR4, DR;
} ADC_t;
#define ADC1 ((ADC_t *)0x40012000u)
#define ADC_CCR (*(__IO uint32_t *)0x40012304u)

typedef struct { __IO uint32_t CR, NDTR, PAR, M0AR, M1AR, FCR; } DMA_Stream_t;
#define DMA2_LIFCR (*(__IO uint32_t *)0x40026408u)
#define DMA2_S0 ((DMA_Stream_t *)0x40026410u)

typedef struct { __IO uint32_t KR, PR, RLR, SR; } IWDG_t;
#define IWDG ((IWDG_t *)0x40003000u)

typedef struct { __IO uint32_t CTRL, LOAD, VAL, CALIB; } SysTick_t;
#define SYSTICK ((SysTick_t *)0xE000E010u)

#define NVIC_ISER(n) (*(__IO uint32_t *)(0xE000E100u + 4u * (n)))
#define SCB_CPACR (*(__IO uint32_t *)0xE000ED88u)
#define SCB_AIRCR (*(__IO uint32_t *)0xE000ED0Cu)
#define UID_BASE 0x1FFF7A10u

#define USART1_IRQn 37

#endif
