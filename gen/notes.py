"""Ghi chu giai thich dat SAT linh kien / khoi tren so do (tac dung, cach tinh gia tri)."""
import textwrap

FAILED = []


def _wrap(items, width_mm, size):
    maxc = max(24, int(width_mm / (size * 0.74)))
    out = []
    for it in items:
        lines = textwrap.wrap(it.strip(), maxc)
        out += lines if lines else [""]
    return out


def near(sh, refs, items, title=None, size=1.05, width=58, at=None):
    """Ghi chu ngan ngay canh cum linh kien refs (at=(x, y): vi tri du phong neu het cho)."""
    lines = _wrap(items, width, size)
    if sh.note_near(refs, title, lines, size=size, width=width) is None:
        if at and title:
            sh.note(at[0], at[1], title, lines, size=size, width=width)
        elif at:
            sh._note_body(at[0], at[1], lines, size, width, (0, 0, 132))
        else:
            FAILED.append((sh.name, refs))


def blk(sh, refs, title, items, width=95, at=None):
    """Tieu de khoi (dam, lon hon) dat canh ca khoi."""
    near(sh, refs, items, title=title, size=1.25, width=width, at=at)


# ----------------------------------------------------------------------------- ROOT
def root(sh):
    lines = _wrap([
        "• Nguồn 24VDC → bảo vệ (PTC, TVS, chống ngược) + lọc LC → buck LM2596HVS-5.0 → LDO 3.3V; +3.3VA riêng "
        "cho ADC.",
        "• MCU STM32F407VET6 (168MHz): 16 ngõ ra DO1–DO16, 10 ngõ vào 4–20mA (ADC 12-bit, VREF 3.000V), "
        "SPI2 → W5500.",
        "• Ethernet: module W5500 Lite (có sẵn RJ45): Modbus TCP cổng 502, tối đa 8 kết nối. Coil 00001–00016 = DO1–DO16; "
        "Input Register 30001–30010 = AI1–AI10.",
        "• USB-C + CH340C: nạp chương trình qua bootloader UART (tự vào boot bằng DTR/RTS), cổng debug.",
        "• 16 ngõ ra: opto PC817 (cách ly 5kV) + MOSFET 60V/2.5A, kiểu sink, nguồn tải V+/COM riêng 12–30V.",
        "• 10 ngõ vào 4–20mA: PTC 50mA + TVS + shunt 120Ω + lọc RC; J703 cấp 24V (PTC 0.5A) nuôi cảm biến 2 dây.",
        "• Ghi chú chi tiết (tác dụng, cách tính giá trị) đặt ngay cạnh từng linh kiện ở các trang con.",
    ], 360, 1.6)
    sh.note(30, 125, "TỔNG QUAN HỆ THỐNG – PLC STM32F407 + W5500 (Modbus TCP)", lines, size=1.6, width=360)


# ----------------------------------------------------------------------------- POWER
def power(sh):
    blk(sh, ["J101", "F101", "D101", "D102", "C101", "C102", "FB101", "C103", "C104"],
        "KHỐI VÀO 24VDC – BẢO VỆ & LỌC NHIỄU",
        ["PTC → TVS → chống ngược → lọc LC → +24V cho toàn board. Không dùng cuộn common-mode: board không có "
         "cực PE (đất vỏ) nên CMC gần như không có tác dụng; cần đạt EMC thì thêm cực PE + tụ Y."])
    near(sh, ["F101"], ["F101 PTC 1.1A/33V: tự ngắt khi chập/quá tải, tự phục hồi. Tải ≈ 0.1A (buck) + 0.25A "
                        "(cảm biến) = 0.35A; I_hold giảm còn ~0.75A ở 70°C → vẫn dư."])
    near(sh, ["D102"], ["D102 TVS SMBJ33CA đặt TRƯỚC diode: kẹp cả xung dương và âm. V_standoff 33V > 28.8V "
                        "(24V+20%); V_clamp ≈ 53V < 60V (Vin max U101)."])
    near(sh, ["D101"], ["D101 SS310 (Schottky 100V/3A): chống cấp ngược cực. P ≈ 0.55V × 0.35A ≈ 0.2W."])
    near(sh, ["C101", "C102"], ["C101 47µF/63V tụ hóa: dự trữ; ESR dập dao động LC khi cắm nóng. "
                                "C102 1µF gốm: lọc cao tần."])
    near(sh, ["FB101", "C103", "C104"], ["FB101 + C103 10µF + C104 100nF: lọc LC, chặn hài cao tần (MHz) của "
                                         "buck dội ngược ra dây nguồn."])
    near(sh, ["R101", "D103"], ["LED nguồn: I = (24V − 2V)/4.7kΩ ≈ 4.7mA; P_R = 22²/4.7k ≈ 0.1W → R 1206."])

    blk(sh, ["C105", "C106", "U101", "D104", "L101", "C107", "C108"],
        "BUCK 24V → 5V (LM2596HVS-5.0, vào tới 60V, f_sw = 150kHz)",
        ["IC rất phổ biến, bản HV chịu 60V (bản thường chỉ 40V – KHÔNG dùng). Hiệu suất ~80%; "
         "D = 5/24 ≈ 0.21."])
    near(sh, ["C105", "C106"], ["C105 47µF/63V + C106 100nF: tụ ngõ vào cấp dòng xung, đặt sát VIN–GND."])
    near(sh, ["U101"], ["~ON/OFF nối GND → luôn chạy. FB nối thẳng ngõ ra (bản 5V cố định). Tab TO-263 = GND, "
                        "đổ đồng tản nhiệt."])
    near(sh, ["D104"], ["D104 SS310 (100V/3A): diode thả trôi, dẫn dòng cuộn cảm khi khóa ngắt; 100V > V_clamp 53V."])
    near(sh, ["L101"], ["L101 33µH (CDRH127/SMD1260, loại dùng trong module LM2596): ΔI = (Vin−Vout)·D/(L·f) "
                        "= 19V × 0.21/(33µH × 150kHz) ≈ 0.8A; tải nhẹ chạy gián đoạn (DCM) vẫn ổn định. "
                        "I_sat ≥ 0.4 + ΔI/2 ≈ 0.8A → loại 3A dư nhiều."])
    near(sh, ["C107", "C108"], ["C107 220µF low-ESR: LM2596 cần ESR để ổn định vòng hồi tiếp (datasheet). Gợn "
                                "≈ ΔI·ESR ≈ 0.8A × 0.15Ω ≈ 120mV, LDO phía sau lọc tiếp. C108 100nF lọc cao tần."])
    near(sh, ["D105", "D106"], ["D105, D106 SS14: OR nguồn – lấy 5V từ buck hoặc USB (nạp code khi chưa có 24V), "
                                "chặn dòng chảy ngược."])

    blk(sh, ["C109", "U102", "C110", "C111"], "LDO 5V → 3.3V (AMS1117-3.3)",
        ["Tải 3.3V ≈ 260–300mA: STM32 ~100mA + W5500 ~130mA + CH340 + LED."])
    near(sh, ["U102"], ["Vin ≈ 4.65V ≥ 3.3V + 1.1V (dropout). P = (4.65 − 3.3) × 0.3A ≈ 0.4W → SOT-223 chịu được."])
    near(sh, ["C109", "C110", "C111"], ["C109 10µF vào; C110 22µF ra (AMS1117 cần ≥ 22µF để ổn định); "
                                        "C111 100nF lọc cao tần."])
    near(sh, ["FB102", "C112", "C113"], ["FB102 (600Ω@100MHz) + C112 + C113: tách +3.3VA sạch cho VDDA, REF3030."])
    near(sh, ["R102", "D107"], ["LED 3.3V: I = (3.3V − 2.0V)/1kΩ ≈ 1.3mA."])


# ----------------------------------------------------------------------------- MCU
def mcu(sh):
    blk(sh, ["U200"], "STM32F407VET6 (168MHz, Flash 512KB, RAM 192KB)",
        ["DO1–16: PE1, PE0, PB9…PB4, PD7…PD0 • AI1–10: PA0–PA3, PC0–PC5 • SPI2 → W5500 • USART1 → CH340."])
    near(sh, ["Y201", "C201", "C202"], ["Y201 8MHz → PLL 168MHz. Tụ tải C = 2·(C_L − C_stray) = 2 × (12 − 2) = 20pF "
                                        "(C_L theo datasheet thạch anh)."])
    near(sh, ["U201", "C214", "C215"], ["REF3030: VREF+ = 3.000V ±0.2% → 1 LSB = 3.0V/4096 ≈ 0.73mV. "
                                        "C214 1µF + C215 100nF giữ ổn định."])
    near(sh, ["C212", "C213"], ["VCAP 2.2µF ESR thấp: bắt buộc cho ổn áp 1.2V của lõi (datasheet)."])
    near(sh, ["C203", "C204", "C205", "C206", "C207", "C208", "C209"],
         ["C203–C208 100nF: một tụ cho mỗi chân VDD, đặt sát chân trên PCB. C209 4.7µF: dự trữ chung "
          "(ST AN4488)."], width=80)
    near(sh, ["C210", "C211"], ["VDDA: C210 1µF + C211 100nF – nguồn sạch cho ADC."])
    near(sh, ["C216", "SW201"], ["NRST: C216 100nF lọc nhiễu + nút RESET (trở kéo lên 40k có sẵn trong chip)."])
    near(sh, ["R201", "SW202"], ["BOOT0: R201 10k kéo xuống → chạy từ Flash. Giữ BOOT khi reset → BOOT0 = 1 → "
                                 "bootloader UART."])
    near(sh, ["R202"], ["BOOT1 (PB2) = 0 qua R202 10k → chọn bootloader hệ thống."])
    near(sh, ["R203", "D201", "R204", "D202"], ["LED RUN/ERR: I = (3.3V − 2.0V)/1kΩ ≈ 1.3mA (GPIO ≤ 25mA)."])
    near(sh, ["J201"], ["SWD 1×5 2.54mm (3V3, SWDIO, SWCLK, GND, NRST): cắm thẳng dây ST-Link V2 để nạp, gỡ lỗi."])


# ----------------------------------------------------------------------------- USB
def usb(sh):
    near(sh, ["R301", "R302"], ["R301, R302 5.1kΩ = R_d chuẩn Type-C: máy tính/sạc nhận ra thiết bị → cấp 5V "
                                "lên VBUS."])
    near(sh, ["R303", "C301"], ["Vỏ USB → GND qua 1MΩ // 4.7nF: xả tĩnh điện chậm, nhiễu cao tần qua tụ, tránh "
                                "vòng đất."])
    near(sh, ["F301", "C302"], ["F301 PTC 500mA: bảo vệ cổng USB máy tính (USB 2.0 ≤ 500mA). C302 1µF lọc VBUS."])
    near(sh, ["U301"], ["USBLC6-2SC6: chống ESD ±15kV cho D+, D−, VBUS."])
    blk(sh, ["U302", "C303", "C304"], "CH340C – USB ↔ UART (nạp code)",
        ["Dao động nội, không cần thạch anh. Cấp 3.3V nên V3 nối VCC. TXD/RXD → USART1 (PA9/PA10) = cổng "
         "bootloader ROM của STM32. C303 100nF + C304 10µF lọc nguồn."], width=80)
    blk(sh, ["Q301", "Q302", "Q303", "R304", "R305", "R306", "R307"], "TỰ VÀO BOOTLOADER BẰNG DTR/RTS",
        ["(RTS=1, DTR=0) → reset; (RTS=0, DTR=1) → nhả reset với BOOT0 = 1 → MCU vào bootloader. "
         "RTS, DTR cùng mức: không tác động."], width=85)
    near(sh, ["Q301", "R304"], ["Q301: RTS=1, DTR=0 → kéo NRST xuống. I_B = (3.3 − 0.7)/10k ≈ 0.26mA → "
                                "bão hòa (β ≥ 100)."])
    near(sh, ["Q302", "R305", "R306"], ["Q302: RTS=0, DTR=1 → kéo BOOT_N xuống. R306 10k kéo BOOT_N lên khi nghỉ."])
    near(sh, ["Q303", "R307"], ["Q303 (PNP) dẫn khi BOOT_N = 0 → BOOT0 = 3.3V. R307 hạn dòng bazơ."])
    near(sh, ["JP301", "R308"], ["JP301: bật/tắt nạp tự động. R308 1k hạn dòng khi nút BOOT và mạch tự động cùng "
                                 "tác động (≤ 3.3mA)."])


# ----------------------------------------------------------------------------- COMM
def comm(sh):
    blk(sh, ["J401"], "MODULE W5500 LITE – ETHERNET 10/100 + TCP/IP PHẦN CỨNG",
        ["Trên module có sẵn: chip W5500, thạch anh 25MHz, điện trở phối hợp 49.9Ω, tụ TOCAP/1V2O và jack RJ45 "
         "có biến áp cách ly – board chính chỉ cần cấp 3.3V và nối SPI.",
         "8 socket phần cứng = tối đa 8 kết nối Modbus TCP đồng thời (cổng 502).",
         "Giao tiếp MCU: SPI2 – PB12 = CS, PB13 = SCLK, PB14 = MISO, PB15 = MOSI (≤ 21MHz), PD8 = RST, PD9 = INT.",
         "Lắp: 2 hàng socket cái 1×6 bước 2.54mm, cách nhau 20.32mm; RJ45 hướng ra mép board. Hàn header vào "
         "module với chân hướng xuống (linh kiện và RJ45 ở mặt trên)."], width=110)
    near(sh, ["C401", "C402"], ["C401 10µF + C402 100nF: lọc nguồn 3.3V cho module, đặt sát chân 3V3 của socket. "
                                "W5500 hút ~130mA dạng xung khi phát → cần tụ dự trữ gần module."], width=60)
    near(sh, ["R401", "R402"], ["R401, R402 10k kéo lên INT, RST: giữ mức 1 khi MCU chưa khởi động (module không "
                                "reset ngẫu nhiên). INT tích cực mức thấp."], width=60)


# ----------------------------------------------------------------------------- OUTPUTS
def outputs(sh):
    blk(sh, ["R501", "U501", "R502", "Q501", "R503", "D501", "R504", "D502"],
        "KÊNH NGÕ RA (16 kênh giống nhau) – SINK, CÁCH LY QUANG",
        ["DOx = 1 → LED opto sáng → MOSFET dẫn → Yn kéo về COM → relay hút."], width=62, at=(20, 252))
    near(sh, ["R501"], ["R_in 470Ω: I_F = (3.3V − 1.2V)/470Ω ≈ 4.5mA (PC817 ~5mA; GPIO ≤ 25mA)."], width=48)
    near(sh, ["U501"], ["PC817: cách ly 5000Vrms; CTR ≥ 50% → I_C ≥ 2.2mA."], width=45)
    near(sh, ["R502", "R503"], ["R_c 10k + R_g 10k: V_GS = V+ × 10k/20k = V+/2 ≈ 12V @24V (V_GS max 20V → V+ ≤ 30V; "
                                "≥ 4.5V → V+ ≥ 10V). I_opto = 24V/20k = 1.2mA < 2.2mA → bão hòa."], width=46)
    near(sh, ["Q501"], ["MOSFET 60V/2.5A, R_on≈0.1Ω: P = 0.5²×0.1 = 25mW (relay 0.5A); tắt τ≈R_g·C_iss≈3µs."],
         width=36, at=(97.0, 30.0))
    near(sh, ["D501"], ["SS14: dập xung ngược L·di/dt của cuộn relay về V+."], width=40)
    near(sh, ["R504", "D502"], ["LED Qn: I = (24V − 2V)/10kΩ ≈ 2.2mA – báo trạng thái ngõ ra thực."], width=45)
    near(sh, ["F501"], ["F501 PTC 0.5A: đấu ngược V+/COM thì diode dập + diode thân MOSFET ngắn mạch nguồn tải "
                        "→ PTC ngắt. Dòng tải KHÔNG qua F501 (tải về COM), chỉ dòng LED/opto/dập xung."], width=55)
    near(sh, ["D533", "C501", "C502"], ["D533 TVS SMBJ33CA (2 chiều) + C501 10µF/50V + C502 100nF: bảo vệ và lọc "
                                        "nguồn tải V+."], width=55)
    near(sh, ["J501", "J502"], ["Nguồn relay 12–30V vào V+ (chân 2) / COM (chân 1). Tải nối giữa V+ và Yn. "
                                "KHÔNG nối COM với GND board (mất cách ly). Giới hạn 30V: Vceo PC817 = 35V."],
         width=70)


# ----------------------------------------------------------------------------- ANALOG
def analog(sh):
    blk(sh, ["F701", "D701", "R701", "R704", "C701"], "KÊNH 4–20mA (10 kênh giống nhau)",
        ["Firmware: I(mA) = raw/4095 × 3000mV/120Ω. Dải 4–20mA ≈ 2600 mức ADC."], width=80)
    near(sh, ["F701"], ["F701 PTC 50mA: đấu nhầm 24V vào AIn → 200mA → PTC ngắt sau ~1s, tự phục hồi. Sụt áp "
                        "thêm ≤ 24mA × ~50Ω ≈ 1.2V trên vòng, không ảnh hưởng phép đo (đo dòng)."], width=55)
    near(sh, ["D701"], ["TVS SMF5.0CA: kẹp xung/quá áp > 5V (đặt sau PTC để PTC hạn dòng qua TVS)."], width=55)
    near(sh, ["R701"], ["R701 (shunt mọi kênh) 120Ω 0.1% 2512 1W: R ≤ 3.0V/24mA = 125Ω. 4mA → 0.48V, "
                        "20mA → 2.40V. Gói 1W chịu được 4.8W ~1s chờ PTC ngắt."], width=42, at=(30, 262))
    near(sh, ["R704", "C701"], ["RC 4.7k/100nF: f_c = 1/(2πRC) ≈ 340Hz; hạn dòng vào ADC ≈ 1mA khi quá áp."],
         width=50)
    near(sh, ["J701"], ["J701: AI1–AI10 vào kênh qua PTC 50mA từng kênh."], width=50)
    near(sh, ["F711"], ["F711 PTC 0.5A/60V: bảo vệ nguồn 24V nuôi cảm biến; "
                        "10 × 24mA = 240mA < 0.5A."], width=55)
    near(sh, ["J703"], ["Cảm biến 2 dây: V24_LOOP → (+) → (−) → AIn. 4 dây: ngõ ra mA → AIn, 0V cảm biến → GND."],
         width=55)


BY_SHEET = {"Root": root, "Nguon 24VDC": power, "MCU STM32F407VET6": mcu, "USB nap code": usb,
            "Ethernet": comm, "16 ngo ra transistor": outputs, "10 ngo vao analog": analog}


def add_all(root_sheet, sheets):
    FAILED.clear()
    for sh in [root_sheet] + sheets:
        f = BY_SHEET.get(sh.name)
        if f:
            f(sh)
    if FAILED:
        print("notes khong dat duoc:", FAILED)
