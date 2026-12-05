# Bien dich: make            (can arm-none-eabi-gcc + make trong PATH)
# Nap qua USB: make flash PORT=COM5   (can stm32flash, jumper AUTO-BOOT JP301 phai cam)

TARGET  = plc_fw
PREFIX ?= arm-none-eabi-
CC      = $(PREFIX)gcc
OBJCOPY = $(PREFIX)objcopy
SIZE    = $(PREFIX)size
PORT   ?= COM5

SRC  = $(wildcard src/*.c)
OBJ  = $(patsubst src/%.c,build/%.o,$(SRC))

CPU    = -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard
CFLAGS = $(CPU) -std=c11 -O2 -g -Wall -Wextra -Wno-unused-parameter \
         -ffunction-sections -fdata-sections -fno-common -fsingle-precision-constant
LDFLAGS = $(CPU) -T stm32f407ve.ld -nostartfiles --specs=nano.specs --specs=nosys.specs \
          -Wl,--gc-sections -Wl,-Map=build/$(TARGET).map

all: build/$(TARGET).bin build/$(TARGET).hex

build/%.o: src/%.c $(wildcard src/*.h) | build
	$(CC) $(CFLAGS) -c $< -o $@

build/$(TARGET).elf: $(OBJ) stm32f407ve.ld
	$(CC) $(LDFLAGS) $(OBJ) -o $@
	$(SIZE) $@

build/$(TARGET).bin: build/$(TARGET).elf
	$(OBJCOPY) -O binary $< $@

build/$(TARGET).hex: build/$(TARGET).elf
	$(OBJCOPY) -O ihex $< $@

build:
	mkdir -p build

# DTR/RTS: rts&-dtr = giu reset ; -rts&dtr = nha reset voi BOOT0=1 -> bootloader UART
flash: build/$(TARGET).bin
	stm32flash -b 115200 -i "rts&-dtr,-rts&dtr,-dtr:rts&-dtr,-rts" -w $< -v -g 0x08000000 $(PORT)

clean:
	rm -rf build

.PHONY: all flash clean
