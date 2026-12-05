const fs = require("fs");
const D = require("docx");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType,
  AlignmentType, PageOrientation, HeadingLevel, LevelFormat, BorderStyle, Footer, PageNumber } = D;

const [csvPath, outPath] = process.argv.slice(2);

function parseCSV(t) {
  t = t.replace(/^﻿/, "");
  const rows = []; let row = [], f = "", q = false;
  for (let i = 0; i < t.length; i++) {
    const c = t[i];
    if (q) { if (c === '"') { if (t[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true;
    else if (c === ",") { row.push(f); f = ""; }
    else if (c === "\n") { row.push(f.replace(/\r$/, "")); rows.push(row); row = []; f = ""; }
    else f += c;
  }
  if (f || row.length) { row.push(f); rows.push(row); }
  return rows;
}
const rows = parseCSV(fs.readFileSync(csvPath, "utf8"));
const head = rows[0]; const data = rows.slice(1).filter(r => r.length > 5);
// cot: 0 STT,1 Nhom,2 Ten goi,3 Linh kien,4 Ma,5 Chuc nang,6 SL/bo,7 SL can,8 SL dat,9 Vi tri,10 Ghi chu

const FONT = "Arial";
const border = { style: BorderStyle.SINGLE, size: 4, color: "A6A6A6" };
const borders = { top: border, bottom: border, left: border, right: border };
// A4 ngang: 16838 x 11906, le 720 -> rong 15398
const W = [500, 2350, 2600, 5000, 650, 750, 3548];
const TW = W.reduce((a, b) => a + b, 0);

const p = (text, o = {}) => new Paragraph({
  alignment: o.align, spacing: { before: 0, after: 0 },
  children: [new TextRun({ text, font: FONT, size: o.size || 17, bold: o.bold, italics: o.it, color: o.color })]
});
const cell = (children, w, o = {}) => new TableCell({
  borders, width: { size: w, type: WidthType.DXA },
  shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: "auto" } : undefined,
  margins: { top: 50, bottom: 50, left: 80, right: 80 }, columnSpan: o.span,
  children: Array.isArray(children) ? children : [children]
});

const hdr = ["STT", "Tên gọi / linh kiện", "Mã đặt mua", "Chức năng trên mạch", "SL/bo", "SL đặt*", "Vị trí trên bo"];
const tableRows = [new TableRow({
  tableHeader: true,
  children: hdr.map((h, i) => cell(p(h, { bold: true, color: "FFFFFF", align: AlignmentType.CENTER }), W[i], { fill: "1F4E79" }))
})];
let grp = null;
for (const r of data) {
  if (r[1] !== grp) {
    grp = r[1];
    tableRows.push(new TableRow({ cantSplit: true, children: [cell(p(grp.toUpperCase(), { bold: true, color: "1F4E79" }), TW, { fill: "DDEBF7", span: 7 })] }));
  }
  const func = [p(r[5])];
  if (r[10]) func.push(new Paragraph({ spacing: { before: 40, after: 0 }, children: [
    new TextRun({ text: "Lưu ý: ", font: FONT, size: 17, bold: true, color: "C00000" }),
    new TextRun({ text: r[10], font: FONT, size: 17, color: "C00000" })] }));
  tableRows.push(new TableRow({ cantSplit: true, children: [
    cell(p(r[0], { align: AlignmentType.CENTER }), W[0]),
    cell([p(r[2], { bold: true }), p(r[3], { color: "404040" })], W[1]),
    cell(p(r[4]), W[2]),
    cell(func, W[3]),
    cell(p(r[6], { align: AlignmentType.CENTER }), W[4]),
    cell(p(r[8], { align: AlignmentType.CENTER, bold: true }), W[5]),
    cell(p(r[9].replace(/,/g, ", "), { size: 15 }), W[6]),
  ] }));
}

const totBo = data.reduce((a, r) => a + (+r[6] || 0), 0);
const totBuy = data.reduce((a, r) => a + (+r[8] || 0), 0);
const nBo = (head[7].match(/\d+/) || ["1"])[0];

const body = (text, o = {}) => new Paragraph({ spacing: { before: 0, after: 100 },
  children: [new TextRun({ text, font: FONT, size: 22, bold: o.bold })] });
const bullet = (parts) => new Paragraph({ numbering: { reference: "b", level: 0 }, spacing: { after: 60 },
  children: parts.map(([t, b]) => new TextRun({ text: t, font: FONT, size: 21, bold: b })) });

const doc = new Document({
  creator: "PLC STM32 Modbus", title: "Danh sách linh kiện",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: FONT, size: 36, bold: true, color: "1F4E79" },
        paragraph: { spacing: { before: 0, after: 120 }, keepNext: true } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 26, bold: true, color: "1F4E79" }, paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 0 } },
    ],
  },
  numbering: { config: [{ reference: "b", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•",
    alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838, orientation: PageOrientation.LANDSCAPE },
      margin: { top: 720, bottom: 720, left: 720, right: 720 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [
      new TextRun({ text: "Danh sách linh kiện PLC STM32 Modbus – trang ", font: FONT, size: 16, color: "808080" }),
      new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: "808080" })] })] }) },
    children: [
      new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun("Danh sách linh kiện – PLC STM32F407 Modbus TCP")] }),
      body(`Bo 16 ngõ ra transistor 24V, 10 ngõ vào analog 4-20mA, Ethernet W5500, USB-C. ` +
        `${data.length} mã hàng, ${totBo} linh kiện cho 1 bo (gồm cả socket và jumper không có trong sơ đồ). ` +
        `Số lượng tính cho ${nBo} bo; cột SL đặt tổng cộng ${totBuy} linh kiện.`),
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Lưu ý khi mua")] }),
      bullet([["LM2596HVS-5.0: ", true], ["phải đúng bản HVS (chịu 60V). Bản LM2596S thường chỉ 40V, sẽ hỏng khi có xung quá áp.", false]]),
      bullet([["Domino (cầu đấu dây): ", true], ["bước chân 3.81mm. Loại 5.08mm phổ biến hơn nhưng không lắp vừa bo.", false]]),
      bullet([["Cổng USB-C: ", true], ["đúng mã HRO TYPE-C-31-M-12 để khớp footprint.", false]]),
      bullet([["Shunt 120Ω: ", true], ["sai số 0.1%, quyết định độ chính xác đo 4-20mA.", false]]),
      bullet([["Tụ 220µF: ", true], ["tụ nhôm low-ESR, không thay bằng tụ gốm.", false]]),
      bullet([["Thạch anh 8MHz: ", true], ["nên chọn loại tải 12pF cho khớp tụ 20pF trên bo.", false]]),
      bullet([["Mã gợi ý ", true], ["chưa đối chiếu với kho của nhà cung cấp; đối chiếu lại thông số (điện áp, dòng, kích thước vỏ) khi đặt.", false]]),
      body("* SL đặt = SL cần + dự phòng: linh kiện dán nhỏ thêm 10%, tối thiểu 5 con; IC, module, đầu nối không cộng thêm."),
      new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Bảng linh kiện")] }),
      new Table({ width: { size: TW, type: WidthType.DXA }, columnWidths: W, rows: tableRows }),
    ],
  }],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(outPath, b); console.log("ok", data.length, totBo, totBuy); });
