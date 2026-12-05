# Firmware PLC phòng mổ – STM32F407VET6, Modbus TCP (W5500)

Firmware C thuần, không dùng HAL/CubeMX. Chỉ cần `arm-none-eabi-gcc` và `make`.

- Board là **Modbus TCP server**, cổng **502**.
- Cho phép tối đa **4 client** (HMI/SCADA) kết nối cùng lúc.
- Chấp nhận mọi Unit ID.

## Bản đồ Modbus

### Coils (FC01 đọc, FC05/FC15 ghi)

| Coil (0‑based) | PLC (1‑based) | Ngõ ra | Chân / kênh |
|---|---|---|---|
| 0 / 1 / 2 | 00001–00003 | Line 1 / 2 / 3 | DO1–DO3 |
| 3 | 00004 | Room in use | DO4 |
| 4 | 00005 | X‑ray | DO5 |
| 5 | 00006 | UV | DO6 |
| 6 / 7 | 00007–00008 | Door 1 / 2 | DO7–DO8 |
| 8 / 9 | 00009–00010 | Door 3 / 4 | DO9–DO10 |
| 10 | 00011 | Rèm | DO11 |
| 11 / 12 | 00012–00013 | OR Lamp 1 / 2 | DO12–DO13 |
| 13 / 14 | 00014–00015 | Camera / Monitor | DO14–DO15 |
| 15 | 00016 | Bàn mổ Up | DO16 |
| 16 / 17 / 18 | 00017–00019 | Bàn mổ Down, Back up, Back down | **PE2–PE4 (chưa có mạch ra)** |
| 19–22 | 00020–00023 | Trendelenburg, Reverse, Tilt left, Tilt right | **PE5–PE8 (chưa có mạch ra)** |
| 23 | 00024 | LED CLOCK | **PE9 (chưa có mạch ra)** |
| 24 | 00025 | Nurse call | **PE10 (chưa có mạch ra)** |

> ⚠️ **Board chỉ có 16 ngõ ra transistor (DO1–DO16).** Coil 16–24 vẫn đọc/ghi được qua Modbus. Firmware xuất mức logic 3.3V ra PE2–PE10, nhưng các chân này đang để NC trên PCB nên chưa điều khiển được tải nào.
>
> Muốn đổi coil nào ra DO nào, sửa bảng `coil_pin[]` trong `src/board.c`.

### Holding register (FC03) – float 32‑bit, 2 word, chỉ đọc

| Thanh ghi | PLC | Giá trị | Nguồn | Thang đo mặc định (4mA → 20mA) |
|---|---|---|---|---|
| 0–1 | 40001 | Độ ẩm | AI1 | 0 → 100 %RH |
| 2–3 | 40003 | Nhiệt độ | AI2 | 0 → 50 °C |
| 4–5 | 40005 | N2O | AI3 | 0 → 10 bar |
| 6–7 | 40007 | VAC | AI4 | −1 → 0 bar |
| 8–9 | 40009 | MA4 | AI5 | 0 → 10 bar |
| 10–11 | 40011 | SA7 | AI6 | 0 → 16 bar |
| 12–13 | 40013 | CO2 | AI7 | 0 → 10 bar |
| 14–15 | 40015 | O2 | AI8 | 0 → 10 bar |
| 16–17 | 40017 | Áp suất phòng | AI9 | −50 → +50 Pa |

- **Thang đo trên chỉ là giả định.** Đặt lại theo datasheet từng bộ chuyển đổi bằng lệnh `scale`.
- Thứ tự word mặc định là **ABCD**: word cao nằm ở địa chỉ thấp (big‑endian, kiểu "Float Big‑endian" trong Modbus Poll). Đổi sang CDAB bằng lệnh `swap 1`.
- Giá trị bị kẹp trong khoảng thang đo. Khi đứt dây (< 3.8mA), giá trị về **mức thấp của thang đo** và bit lỗi trong IR 30 bật lên.
- Ghi vào vùng holding register (FC06/FC16) sẽ trả exception 02.

### Input register (FC04) – chẩn đoán

| Thanh ghi | PLC | Nội dung |
|---|---|---|
| 0–19 | 30001–30020 | AI1–AI10: dòng điện, mA (float, cùng thứ tự word như trên) |
| 20–29 | 30021–30030 | AI1–AI10: giá trị ADC thô (0–4095) |
| 30 | 30031 | Bit lỗi AI: bit n = AI(n+1) nằm ngoài 3.8–20.5 mA |
| 31 | 30032 | Trạng thái: bit0 = có link LAN, bit1 = thạch anh HSE OK, bit2 = mất kết nối Modbus |
| 32–33 | 30033–30034 | Thời gian chạy (giây, uint32) |
| 34 | 30035 | Phiên bản firmware (0x0100) |

AI10 không gán vào holding register; đọc giá trị của kênh này ở IR 18–19.

## An toàn ngõ ra (mặc định cho bàn mổ, coil 15–22)

1. **Khóa chéo chiều:**
   - Các cặp bị khóa chéo: Up/Down, Back up/Back down, Trendelenburg/Reverse, Tilt left/Tilt right.
   - Bật một coil thì coil kia trong cặp tắt ngay.
   - Coil mới chỉ bật sau **300 ms** để động cơ dừng hẳn.
2. **Mất kết nối:**
   - Nếu **3 s** không nhận được request Modbus hợp lệ nào, các coil có trong `lossmask` tự tắt.
   - Mặc định `lossmask` gồm coil 15–22.
   - ⇒ **HMI phải poll liên tục** (chu kỳ < 3 s). Đọc bất kỳ thanh ghi nào cũng tính là có kết nối.
3. **Giới hạn thời gian ON:**
   - Coil 15–22 tự tắt sau **30 s** ON liên tục.
   - Mỗi lần ghi lại ON thì thời gian được tính lại từ đầu. Nếu HMI ghi ON lặp lại trong lúc giữ nút, coil sẽ chạy theo kiểu "giữ để chạy".
4. **Khởi động, reset, lỗi:**
   - Khi khởi động, mọi ngõ ra đều OFF. Trạng thái coil **không** được lưu khi mất điện.
   - Khi HardFault, MCU reset ngay.
   - Watchdog reset MCU nếu firmware treo quá 8 s.

Mọi thông số trên đổi được bằng các lệnh `timeout`, `lossmask`, `maxon`.

## Đèn báo

| LED | Trạng thái | Ý nghĩa |
|---|---|---|
| RUN (PD12) | Nháy 1 Hz | Có link LAN |
| RUN (PD12) | Nháy 5 Hz | Không có link LAN, hoặc W5500 lỗi |
| ERR (PD13) | Sáng | W5500 không trả lời, hoặc có kênh AI lỗi dây, hoặc mất kết nối Modbus |

## Mở bằng STM32CubeIDE (đã thử với bản 2.2.0)

1. **File → Import… → General → Existing Projects into Workspace** → Next.
2. **Select root directory:** chọn thư mục `firmware`. Project `PLC_OR_Firmware` sẽ hiện ra.
   - **Không** tick "Copy projects into workspace", để IDE sửa trực tiếp mã nguồn trong repo.
3. Bấm **Finish**, rồi bấm nút **Build** (búa).
   - Có 2 cấu hình: **Debug** (-O0 -g3) và **Release** (-O2).
   - File nạp nằm ở `Debug/` hoặc `Release/`: `PLC_OR_Firmware.bin`, `.hex`, `.elf`.
4. **Nạp qua USB trong IDE:**
   1. Giữ **BOOT**, bấm rồi nhả **RESET**, sau đó nhả **BOOT**.
   2. Chọn **Run → External Tools → Flash_USB_UART**. IDE sẽ hỏi cổng COM và cấu hình (Release/Debug), rồi gọi STM32CubeProgrammer CLI có sẵn trong IDE để nạp.
   3. Nạp xong chương trình tự chạy.
   - Nếu chưa thấy mục này trong External Tools: vào **External Tools Configurations…** rồi chọn `Flash_USB_UART`.
5. **Debug bằng ST‑LINK qua cổng SWD:**
   1. Chuột phải project → **Debug As → STM32 C/C++ Application**.
   2. Trong cấu hình debug, chọn ST‑LINK (OpenOCD hoặc ST‑LINK GDB server).

Project này **không dùng file .ioc / CubeMX / HAL**. Mọi cấu hình chân và clock nằm trong `src/board.c`, `src/w5500.c`, `src/analog.c`, `src/uart.c`.

> Đường dẫn STM32_Programmer_CLI trong `Flash_USB_UART.launch` gắn với bản cài `C:\ST\STM32CubeIDE_2.2.0`. Nếu nâng cấp IDE, sửa lại mục *Location* của tool này.

## Biên dịch bằng dòng lệnh (không cần IDE)

1. Cài [Arm GNU Toolchain](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads) (`arm-none-eabi`) và `make` (ví dụ qua MSYS2 hoặc xPack).
2. Chạy:

```bash
make
```

Kết quả: `build/plc_fw.bin` và `build/plc_fw.hex`.

## Nạp qua USB‑C (CH340C → USART1, bootloader ROM của STM32)

**Cách tự động** (cắm jumper AUTO‑BOOT JP301, cần [stm32flash](https://sourceforge.net/projects/stm32flash/)):

```bash
make flash PORT=COM5
```

Hoặc chạy `flash.bat COM5`.

**Cách thủ công:**
1. Giữ nút **BOOT**, bấm rồi nhả **RESET**, sau đó nhả **BOOT**.
2. Mở **STM32CubeProgrammer** → chọn **UART** → cổng COM, baud 115200 → Connect.
3. Nạp `plc_fw.bin` vào địa chỉ `0x08000000`.
4. Bấm RESET để chạy.

> Cấu hình được lưu ở sector 7 (0x08060000). Nếu bạn **Full chip erase** trong CubeProgrammer, cấu hình sẽ mất và board quay về mặc định.

## Cấu hình qua cổng USB (cùng cổng dùng để nạp)

1. Mở terminal ở 115200 8N1 (PuTTY, Tera Term, Arduino Serial Monitor…). Gõ `help` để xem danh sách lệnh.
   - Một số terminal điều khiển DTR/RTS khi mở cổng. Nếu board bị reset khi mở terminal, tháo jumper AUTO‑BOOT hoặc tắt DTR/RTS trong terminal.
2. Gõ lệnh theo ví dụ sau:

```
ip 192.168.10.50
mask 255.255.255.0
gw 192.168.10.1
scale 2 -20 80        ; AI2 nhiệt độ: 4mA = -20°C, 20mA = 80°C
scale 9 -100 100      ; AI9 áp suất phòng ±100 Pa
cal 1 0.02 1.0015     ; hiệu chuẩn AI1
ai                    ; xem giá trị 10 kênh
do 3 1                ; thử bật coil 3 (Room in use)
save                  ; lưu flash + áp dụng IP ngay
```

IP mặc định: **192.168.1.10/24**, gateway 192.168.1.1. MAC được tạo từ UID của chip, mỗi board một MAC riêng.

## Cấu trúc mã nguồn

| File | Chức năng |
|---|---|
| `src/board.c` | Clock 168 MHz (HSE 8 MHz, tự chuyển sang HSI nếu thạch anh lỗi), SysTick, bảng coil → chân, LED, watchdog |
| `src/analog.c` | ADC1 quét 10 kênh qua DMA, trung bình + lọc, đổi 4–20 mA → giá trị kỹ thuật, phát hiện đứt dây |
| `src/w5500.c` | Driver SPI2 cho W5500 (socket TCP) |
| `src/modbus.c` | Modbus TCP: FC01/03/04/05/06/15/16, quản lý 4 socket, tự khởi động lại W5500 khi mất |
| `src/app.c` | Bảng dữ liệu Modbus, khóa chéo, timeout, giới hạn thời gian ON |
| `src/config.c` | Lưu/đọc cấu hình trong flash (có CRC32) |
| `src/cli.c` | Dòng lệnh cấu hình qua USB |
