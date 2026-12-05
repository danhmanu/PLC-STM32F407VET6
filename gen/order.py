"""Tao danh sach dat hang linh kien tu kicad/BOM.csv -> kicad/DatHang.csv (UTF-8 BOM, mo bang Excel).

  python gen/order.py [so_bo]          (mac dinh 1 bo)

SL dat = SL/bo x so bo + du phong: linh kien dan nho (0603/0805/1206, LED, diode, transistor SOT-23)
them 10% va it nhat 5 con (rot, hong khi han tay); IC / module / connector them 0.
"""
import csv
import io
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOM = os.path.join(HERE, "..", "kicad", "BOM.csv")
OUT = os.path.join(HERE, "..", "kicad", "DatHang.csv")

# ref dau tien cua dong BOM -> (nhom, mo ta dat mua, ma goi y, du phong?, ghi chu)
SPEC = {
    # --- IC ---
    "U200": ("IC", "Vi điều khiển STM32F407VET6", "STM32F407VET6 (LQFP-100)", 0, "Mua nguồn uy tín, tránh hàng remark"),
    "U101": ("IC", "Buck 5V 3A, vào tới 60V", "LM2596HVS-5.0 (TO-263-5)", 0,
             "BẮT BUỘC bản HVS (60V); LM2596S thường chỉ 40V sẽ hỏng"),
    "U102": ("IC", "LDO 3.3V 1A", "AMS1117-3.3 (SOT-223)", 0, ""),
    "U201": ("IC", "Điện áp chuẩn 3.0V 0.2% cho ADC", "REF3030AIDBZR (SOT-23)", 0, ""),
    "U301": ("IC", "Chống tĩnh điện USB", "USBLC6-2SC6 (SOT-23-6)", 0, ""),
    "U302": ("IC", "USB-UART (thạch anh trong)", "CH340C (SOIC-16)", 0, "Đúng bản C (không cần thạch anh ngoài)"),
    "U501": ("IC", "Opto cách ly ngõ ra", "PC817C SMD 4 chân gull-wing (PC817X3NIP / tương đương)", 1,
             "Thân DIP-4 chân bẻ dán, khoảng chân 9.53mm"),
    # --- ban dan / transistor ---
    "Q501": ("Bán dẫn", "MOSFET N 60V 2A ngõ ra", "SI2308BDS (SOT-23, mã in A8)", 1, ""),
    "Q301": ("Bán dẫn", "Transistor NPN", "MMBT3904 (SOT-23, mã in 1AM)", 1, ""),
    "Q303": ("Bán dẫn", "Transistor PNP", "MMBT3906 (SOT-23, mã in 2A)", 1, ""),
    "D101": ("Bán dẫn", "Schottky 100V 3A", "SS310 (SMA)", 1, ""),
    "D105": ("Bán dẫn", "Schottky 40V 1A (OR nguồn 5V)", "SS14 (SMA)", 1, ""),
    "D501": ("Bán dẫn", "Schottky 40V 1A dập xung ngõ ra", "SS14 (SOD-123FL)", 1, "Khác vỏ với D105/D106"),
    "D102": ("Bán dẫn", "TVS 33V 600W hai chiều", "SMBJ33CA (SMB)", 1, ""),
    "D701": ("Bán dẫn", "TVS 5V 200W hai chiều", "SMF5.0CA (SOD-123FL)", 1, ""),
    "D103": ("LED", "LED xanh lá 0603", "LED 0603 green", 1, "Gộp chung với D107, D201"),
    "D107": ("LED", "LED xanh lá 0603", "LED 0603 green", 1, ""),
    "D201": ("LED", "LED xanh lá 0603", "LED 0603 green", 1, ""),
    "D202": ("LED", "LED đỏ 0603", "LED 0603 red", 1, ""),
    "D502": ("LED", "LED báo ngõ ra 0603", "LED 0603 green", 1, "Q1..Q16 dùng chung 1 màu (xanh lá hoặc vàng)"),
    # --- thu dong: tu ---
    "C101": ("Tụ", "Tụ nhôm dán 47µF 63V", "47µF/63V SMD 8x10mm", 1, ""),
    "C102": ("Tụ", "Tụ gốm 1µF 100V X7R", "1µF/100V 1206", 1, ""),
    "C103": ("Tụ", "Tụ gốm 10µF 50V X7R", "10µF/50V 1210", 1, ""),
    "C104": ("Tụ", "Tụ gốm 100nF 50V X7R", "100nF/50V 0805", 1, ""),
    "C106": ("Tụ", "Tụ gốm 100nF 100V X7R", "100nF/100V 0805", 1, ""),
    "C107": ("Tụ", "Tụ nhôm dán 220µF 16V low-ESR", "220µF/16V SMD 6.3x7.7mm", 1,
             "Không thay bằng tụ gốm (LM2596 cần ESR)"),
    "C108": ("Tụ", "Tụ gốm 100nF 50V X7R", "100nF 0603", 1, ""),
    "C109": ("Tụ", "Tụ gốm 10µF 25V X5R", "10µF 0805", 1, ""),
    "C110": ("Tụ", "Tụ gốm 22µF 16V X5R", "22µF 1206", 1, ""),
    "C201": ("Tụ", "Tụ gốm 20pF 50V C0G/NP0", "20pF 0603", 1, ""),
    "C209": ("Tụ", "Tụ gốm 4.7µF 16V X5R", "4.7µF 0805", 1, ""),
    "C210": ("Tụ", "Tụ gốm 1µF 16V X7R", "1µF 0603", 1, ""),
    "C212": ("Tụ", "Tụ gốm 2.2µF 16V X5R (VCAP STM32)", "2.2µF 0805", 1, ""),
    "C301": ("Tụ", "Tụ gốm 4.7nF 250V X7R", "4.7nF/250V 1206", 1, ""),
    "C501": ("Tụ", "Tụ gốm 10µF 50V X5R", "10µF/50V 1206", 1, ""),
    # --- thu dong: tro ---
    "R101": ("Điện trở", "Điện trở 4.7kΩ 1% 1/4W", "4.7k 1206", 1, ""),
    "R102": ("Điện trở", "Điện trở 1kΩ 1%", "1k 0603", 1, ""),
    "R201": ("Điện trở", "Điện trở 10kΩ 1%", "10k 0603", 1, ""),
    "R301": ("Điện trở", "Điện trở 5.1kΩ 1% (CC USB-C)", "5.1k 0603", 1, ""),
    "R303": ("Điện trở", "Điện trở 1MΩ 1%", "1M 0603", 1, ""),
    "R501": ("Điện trở", "Điện trở 470Ω 1%", "470R 0603", 1, ""),
    "R704": ("Điện trở", "Điện trở 4.7kΩ 1%", "4.7k 0603", 1, ""),
    "R701": ("Điện trở", "Điện trở shunt 120Ω 0.1% 25ppm 1W", "120R 0.1% 2512", 1,
             "Sai số 0.1% quyết định độ chính xác 4-20mA"),
    # --- cuon cam / ferrite / cau chi ---
    "L101": ("Cuộn cảm", "Cuộn cảm công suất 33µH 3A bọc kín", "CDRH127 / SMD1260 33µH (in \"330\")", 0,
             "Loại dùng trong module LM2596"),
    "FB101": ("Cuộn cảm", "Ferrite bead 600Ω@100MHz ≥2A", "Ferrite 600R 2A 1206", 1, ""),
    "FB102": ("Cuộn cảm", "Ferrite bead 600Ω@100MHz", "Ferrite 600R 0805", 1, ""),
    "F101": ("Cầu chì", "PTC tự phục hồi 1.1A 33V", "SMD1812P110TF/33 (1812)", 0, ""),
    "F301": ("Cầu chì", "PTC tự phục hồi 0.5A 6V+ (USB)", "SMD1206P050TF (1206)", 0, ""),
    "F501": ("Cầu chì", "PTC tự phục hồi 0.5A 60V", "1812L050/60 (1812)", 0, ""),
    "F701": ("Cầu chì", "PTC tự phục hồi 50mA 30V", "1206L005/30 (1206)", 1, ""),
    # --- co khi / connector ---
    "J101": ("Đầu nối", "Domino hàn PCB 2 cực, bước 3.81mm", "Phoenix MKDS 1/2-3.81 / tương đương", 0, ""),
    "J501": ("Đầu nối", "Domino hàn PCB 10 cực, bước 3.81mm", "Phoenix MKDS 1/10-3.81 / tương đương", 0,
             "Có thể ghép từ loại 2P/5P cài nhau, phải đúng bước 3.81mm"),
    "J703": ("Đầu nối", "Domino hàn PCB 6 cực, bước 3.81mm", "Phoenix MKDS 1/6-3.81 / tương đương", 0, ""),
    "J201": ("Đầu nối", "Header đực 1x5 2.54mm thẳng (SWD)", "Pin header 1x5 2.54", 0, "Cắt từ thanh 1x40"),
    "JP301": ("Đầu nối", "Header đực 1x2 2.54mm thẳng", "Pin header 1x2 2.54", 0, "Cắt từ thanh 1x40"),
    "J301": ("Đầu nối", "Cổng USB-C 16 chân dán", "HRO TYPE-C-31-M-12", 0, "Đúng mã này để khớp footprint"),
    "J401": ("Module", "Module Ethernet W5500 Lite (có RJ45)", "W5500 Lite (USR-ES1 / tương đương)", 0, ""),
    "SW201": ("Cơ khí", "Nút nhấn 6x6mm dán 4 chân", "Tact switch 6x6 SMD (B3S-1000 / TS-1187)", 0,
              "Gộp RESET + BOOT"),
    "Y201": ("Thạch anh", "Thạch anh 8MHz SMD 3225 4 chân", "8MHz 3225 CL 12pF", 1,
             "Tụ C201/C202 20pF hợp với thạch anh CL ~12pF"),
}
# ref dai dien -> (ten goi thong dung, chuc nang tren mach)
FUNC = {
    "U200": ("Vi điều khiển (MCU)", "Bộ não PLC: chạy chương trình, đọc 10 kênh ADC, điều khiển 16 ngõ ra, "
             "giao tiếp Ethernet (SPI) và USB-UART"),
    "U101": ("IC nguồn xung (buck)", "Hạ áp 24V → 5V hiệu suất cao, chịu được xung tới 60V"),
    "U102": ("IC ổn áp tuyến tính (LDO)", "Hạ 5V → 3.3V cấp cho MCU, module Ethernet, CH340"),
    "U201": ("IC điện áp chuẩn", "Tạo điện áp chuẩn 3.000V chính xác cho ADC (VREF+), đo analog không phụ thuộc "
             "nguồn 3.3V"),
    "U301": ("IC chống tĩnh điện (TVS array)", "Bảo vệ đường D+/D− và VBUS của cổng USB khỏi phóng tĩnh điện"),
    "U302": ("IC chuyển USB sang UART", "Cho máy tính nói chuyện với MCU qua cổng COM ảo: nạp code, debug, cấu hình"),
    "U501": ("Opto (bộ ghép quang)", "Cách ly điện giữa MCU (3.3V) và phía ngõ ra 24V; MCU bật LED trong opto → "
             "opto mở MOSFET"),
    "Q501": ("MOSFET kênh N", "Khóa đóng/ngắt tải ngõ ra (relay, van, đèn…) kiểu kéo xuống (sink, NPN), tối đa 2A"),
    "Q301": ("Transistor NPN", "Q301/Q302: mạch tự vào chế độ nạp code — dùng DTR/RTS của CH340 để reset MCU và "
             "kéo chân BOOT0"),
    "Q303": ("Transistor PNP", "Đóng/ngắt đường kéo BOOT0 lên 3.3V trong mạch tự nạp code (qua jumper AUTO-BOOT)"),
    "D101": ("Diode Schottky", "D101: chống cắm ngược cực nguồn 24V. D104: diode thả trôi của mạch buck "
             "(dẫn dòng cuộn cảm khi IC ngắt)"),
    "D105": ("Diode Schottky", "Diode OR: lấy 5V từ buck hoặc từ USB (VBUS), nguồn nào cao hơn sẽ cấp, "
             "hai nguồn không chạy ngược vào nhau"),
    "D501": ("Diode Schottky", "Dập xung điện áp ngược khi ngắt tải cảm (cuộn relay, van điện từ), bảo vệ MOSFET"),
    "D102": ("Diode TVS (chống sét lan truyền)", "D102: kẹp xung quá áp trên ngõ vào 24V. D533: kẹp xung trên "
             "nguồn 24V cấp cho ngõ ra"),
    "D701": ("Diode TVS", "Kẹp xung / tĩnh điện trên từng ngõ vào analog, bảo vệ chân ADC của MCU"),
    "D103": ("LED báo", "D103: báo có nguồn 24V. D107: báo có 3.3V. D201: LED RUN (MCU đang chạy)"),
    "D202": ("LED báo", "LED ERR: báo lỗi do chương trình MCU điều khiển"),
    "D502": ("LED báo", "Sáng khi ngõ ra tương ứng Q1..Q16 đang đóng"),
    "C101": ("Tụ hóa (tụ nhôm)", "C101: tụ lọc nguồn 24V đầu vào. C105: tụ đầu vào của mạch buck, cấp dòng xung"),
    "C102": ("Tụ gốm", "Lọc nhiễu cao tần ngay sau diode chống ngược, trước ferrite"),
    "C103": ("Tụ gốm", "Tụ lọc nguồn +24V sau ferrite (cùng ferrite tạo bộ lọc LC)"),
    "C104": ("Tụ gốm", "C104: lọc cao tần nguồn +24V. C502: lọc cao tần nguồn 24V của khối ngõ ra"),
    "C106": ("Tụ gốm", "Tụ thoát cao tần đặt sát chân VIN của LM2596, giảm gai nhiễu khi IC đóng cắt"),
    "C107": ("Tụ hóa low-ESR", "Tụ ra của mạch buck: san phẳng 5V, ESR của tụ giúp vòng hồi tiếp LM2596 ổn định"),
    "C108": ("Tụ gốm (tụ thoát / decoupling)", "Đặt sát chân nguồn của từng IC để lọc nhiễu cao tần; C701-C710 "
             "cùng điện trở 4.7k tạo bộ lọc RC cho ngõ vào ADC"),
    "C109": ("Tụ gốm", "Tụ lọc nguồn: 5V vào AMS1117, +3.3VA analog, 3.3V của CH340 và module W5500"),
    "C110": ("Tụ gốm", "Tụ ra của AMS1117 (giữ LDO ổn định) và dự trữ dòng cho 3.3V"),
    "C201": ("Tụ gốm C0G", "Tụ tải của thạch anh 8MHz, giúp dao động khởi động và đúng tần số"),
    "C209": ("Tụ gốm", "Tụ lọc nguồn chung VDD của MCU"),
    "C210": ("Tụ gốm", "C210: lọc nguồn analog +3.3VA. C214: lọc VREF 3.0V. C302: lọc VBUS của USB"),
    "C212": ("Tụ gốm", "Tụ VCAP1/VCAP2 bắt buộc cho bộ ổn áp lõi 1.2V bên trong STM32F4"),
    "C301": ("Tụ gốm cao áp", "Nối vỏ (shield) cổng USB-C xuống GND theo cao tần (cùng R303 1M), xả nhiễu/tĩnh điện"),
    "C501": ("Tụ gốm", "Tụ lọc nguồn 24V cấp cho khối 16 ngõ ra"),
    "R101": ("Điện trở dán", "Hạn dòng cho LED báo nguồn 24V"),
    "R102": ("Điện trở dán", "Hạn dòng LED báo 3.3V, LED RUN/ERR; R308: nối jumper AUTO-BOOT vào BOOT0"),
    "R201": ("Điện trở dán", "Kéo lên / kéo xuống: BOOT0, BOOT1, INT/RST của W5500, gate MOSFET, ngõ ra opto, "
             "LED ngõ ra, và mạch tự nạp code"),
    "R301": ("Điện trở dán", "Điện trở CC1/CC2 của cổng USB-C: báo cho bộ sạc/máy tính đây là thiết bị, để cấp 5V"),
    "R303": ("Điện trở dán", "Xả điện tích từ vỏ USB xuống GND (song song tụ C301)"),
    "R501": ("Điện trở dán", "Hạn dòng LED bên trong opto PC817 (từ chân MCU 3.3V)"),
    "R704": ("Điện trở dán", "Cùng tụ 100nF tạo bộ lọc RC chống nhiễu cho ngõ vào ADC, hạn dòng vào chân MCU"),
    "R701": ("Điện trở shunt chính xác", "Biến dòng 4-20mA thành điện áp: 20mA × 120Ω = 2.40V cho ADC đọc"),
    "L101": ("Cuộn cảm công suất", "Cuộn tích/xả năng lượng của mạch buck LM2596"),
    "FB101": ("Hạt ferrite (ferrite bead)", "Chặn nhiễu cao tần trên đường nguồn 24V vào"),
    "FB102": ("Hạt ferrite", "Tách nguồn analog +3.3VA (cho ADC) khỏi nhiễu số của +3V3"),
    "F101": ("Cầu chì tự phục hồi (PTC)", "Ngắt khi nguồn vào quá dòng/chạm chập, nguội lại thì tự dẫn lại"),
    "F301": ("Cầu chì tự phục hồi (PTC)", "Bảo vệ cổng USB máy tính nếu board chạm chập trên VBUS"),
    "F501": ("Cầu chì tự phục hồi (PTC)", "F501: bảo vệ nguồn 24V cấp vào khối ngõ ra. F711: bảo vệ nguồn 24V "
             "cấp cho cảm biến 4-20mA (vòng dòng)"),
    "F701": ("Cầu chì tự phục hồi (PTC)", "Giới hạn dòng mỗi ngõ vào analog, bảo vệ điện trở shunt khi nối nhầm 24V"),
    "Y201": ("Thạch anh", "Tạo xung nhịp 8MHz chính xác cho MCU (PLL nhân lên 168MHz)"),
    "J101": ("Domino / cầu đấu dây", "Ngõ vào nguồn 24VDC"),
    "J501": ("Domino / cầu đấu dây", "J501/J502: 16 ngõ ra Q1-Q16 nối tải. J701: 10 ngõ vào analog AI1-AI10"),
    "J703": ("Domino / cầu đấu dây", "Nguồn 24V cho cảm biến và chân COM của ngõ vào analog / ngõ ra"),
    "J201": ("Header đực (rào chân)", "Cổng SWD để nạp code và debug bằng ST-Link"),
    "JP301": ("Header đực + jumper", "Cắm jumper để bật chức năng tự vào chế độ nạp code qua USB"),
    "J301": ("Cổng USB Type-C", "Cấp nguồn 5V và giao tiếp USB-UART với máy tính"),
    "J401": ("Module Ethernet", "Mạng LAN: Modbus TCP. Module có sẵn chip W5500, thạch anh, biến áp và RJ45"),
    "SW201": ("Nút nhấn", "SW201: RESET khởi động lại MCU. SW202: giữ BOOT + nhấn RESET để vào chế độ nạp code"),
}
EXTRA_FUNC = {
    "Socket cái 1x6 2.54mm (cắm module W5500)": ("Socket cái (header cái)", "Hàn lên board để cắm/rút module W5500"),
    "Jumper cap 2.54mm": ("Jumper (cầu nối)", "Cắm vào JP301 để bật tự nạp code"),
}
# ref -> ref dai dien de gop dong (cung mot ma hang)
MERGE = {"D107": "D103", "D201": "D103", "SW202": "SW201", "J502": "J501", "J701": "J501"}
# hang mua them khong co trong so do
EXTRA = [
    ("Đầu nối", "Socket cái 1x6 2.54mm (cắm module W5500)", "Female header 1x6 2.54", 2, 0,
     "2 hàng cách nhau 20.32mm"),
    ("Đầu nối", "Jumper cap 2.54mm", "Jumper cap 2.54", 1, 1, "Cho JP301 AUTO-BOOT"),
]


def first(refs):
    r = refs.split(",")[0]
    return r.split("-")[0]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    rows = {}
    with io.open(BOM, encoding="utf8") as f:
        for r in csv.DictReader(f):
            k = first(r["Ref"])
            k = MERGE.get(k, k)
            if k not in SPEC:
                # LED Q2..Q16 -> gop vao D502
                if r["Footprint"].startswith("LED_SMD") and r["Value"].startswith("Q"):
                    k = "D502"
                elif k in ("C111", "C203"):
                    k = "C108"
                else:
                    sys.exit("thieu SPEC cho %s (%s)" % (k, r["Value"]))
            if k == "J101" and r["Value"] != "24VDC IN":
                sys.exit("J101?")
            e = rows.setdefault(k, {"refs": [], "qty": 0})
            e["refs"].append(r["Ref"])
            e["qty"] += int(r["Qty"])
    out = []
    for k, e in rows.items():
        grp, desc, part, spare, note = SPEC[k]
        q = e["qty"] * n
        buy = q + (max(5, math.ceil(q * 0.1)) if spare else 0)
        name, func = FUNC[k]
        out.append((grp, name, desc, part, func, e["qty"], q, buy, ",".join(e["refs"]), note))
    for grp, desc, part, qb, spare, note in EXTRA:
        q = qb * n
        name, func = EXTRA_FUNC[desc]
        out.append((grp, name, desc, part, func, qb, q, q + (max(2, math.ceil(q * 0.1)) if spare else 0), "-",
                    note))
    order = ["IC", "Module", "Bán dẫn", "LED", "Cuộn cảm", "Cầu chì", "Thạch anh", "Tụ", "Điện trở", "Đầu nối", "Cơ khí"]
    out.sort(key=lambda t: (order.index(t[0]), t[3]))
    with io.open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["STT", "Nhóm", "Tên gọi", "Linh kiện / thông số", "Mã đặt mua", "Chức năng trên mạch", "SL/bo",
                    "SL cần (%d bo)" % n, "SL đặt (có dự phòng)", "Vị trí trên bo", "Ghi chú"])
        for i, t in enumerate(out, 1):
            w.writerow([i] + list(t))
    tot = sum(t[5] for t in out)
    print("%d dong, %d linh kien/bo -> %s" % (len(out), tot, OUT))


if __name__ == "__main__":
    main()
