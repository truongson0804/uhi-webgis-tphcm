// Hàm dựng văn bản theo quy định trình bày của Khoa CNTT (A4, TNR 13, giãn dòng 1,5, lề 2-2-3-2 cm)
const fs = require('fs');
const path = require('path');
const d = require('docx');
const { Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType, BorderStyle, ShadingType,
  VerticalAlign, HeadingLevel, FootnoteReferenceRun, PageBreak, TabStopType, LineRuleType } = d;

const FONT = 'Times New Roman';
const TEXT_W = 11906 - 1701 - 1134;          // bề rộng vùng chữ (DXA): A4 − lề trái 3 cm − lề phải 2 cm = 9071
const IMG_DIR = path.join(__dirname, 'img');
const LINE15 = { line: 360, lineRule: LineRuleType.AUTO };

// ---- chữ có định dạng nội tuyến: **đậm**, *nghiêng*, `mã`, [[n]] = chú thích chân trang số n, ^x^ = chỉ số trên, _x_ = chỉ số dưới
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\[\[\d+\]\]|\^[^^]+\^|_\{[^}]+\})/g;
  let i = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > i) out.push(new TextRun({ text: text.slice(i, m.index), font: FONT, ...base }));
    const t = m[0];
    if (t.startsWith('**')) out.push(new TextRun({ text: t.slice(2, -2), bold: true, font: FONT, ...base }));
    else if (t.startsWith('[[')) out.push(new FootnoteReferenceRun(+t.slice(2, -2)));
    else if (t.startsWith('*')) out.push(new TextRun({ text: t.slice(1, -1), italics: true, font: FONT, ...base }));
    else if (t.startsWith('`')) out.push(new TextRun({ text: t.slice(1, -1), font: 'Consolas', ...base, size: (base.size || 26) - 4 }));
    else if (t.startsWith('^')) out.push(new TextRun({ text: t.slice(1, -1), superScript: true, font: FONT, ...base }));
    else out.push(new TextRun({ text: t.slice(2, -1), subScript: true, font: FONT, ...base }));
    i = m.index + t.length;
  }
  if (i < text.length) out.push(new TextRun({ text: text.slice(i), font: FONT, ...base }));
  return out;
}

// đoạn văn thân bài: canh đều, thụt đầu dòng 1 cm
const P = (text, o = {}) => new Paragraph({
  children: runs(text, o.run || {}), alignment: o.align ?? AlignmentType.JUSTIFIED,
  indent: o.noIndent ? undefined : { firstLine: 567 }, spacing: { ...LINE15, after: o.after ?? 100, before: o.before ?? 0 },
  keepNext: o.keepNext,
});
const center = (text, o = {}) => new Paragraph({ children: runs(text, o.run || {}), alignment: AlignmentType.CENTER, spacing: { ...LINE15, after: o.after ?? 0, before: o.before ?? 0 } });
const blank = (n = 1) => Array.from({ length: n }, () => new Paragraph({ children: [], spacing: { ...LINE15, after: 0 } }));
const pageBreak = () => new Paragraph({ children: [new PageBreak()] });

// gạch đầu dòng và danh sách đánh số
const bullet = (text, level = 0) => new Paragraph({ children: runs(text), numbering: { reference: 'gach', level },
  alignment: AlignmentType.JUSTIFIED, spacing: { ...LINE15, after: 60 } });
let numRef = 0;
const numbered = items => { const ref = `so${numRef++ % 40}`; return items.map(t => new Paragraph({ children: runs(t), numbering: { reference: ref, level: 0 },
  alignment: AlignmentType.JUSTIFIED, spacing: { ...LINE15, after: 60 } })); };

// tiêu đề: chương (H1, 16, in hoa, canh giữa, sang trang mới), mục (H2, 16), tiểu mục (H3, 14)
const H1 = t => new Paragraph({ text: t, heading: HeadingLevel.HEADING_1, pageBreakBefore: true });
const H2 = t => new Paragraph({ text: t, heading: HeadingLevel.HEADING_2 });
const H3 = t => new Paragraph({ text: t, heading: HeadingLevel.HEADING_3 });
// tiêu đề không vào mục lục (trang đầu)
const Title = (t, size = 32) => new Paragraph({ children: [new TextRun({ text: t, bold: true, size, font: FONT })], alignment: AlignmentType.CENTER, spacing: { ...LINE15, after: 240 } });

// ---- đánh số hình / bảng theo chương
let chap = 'MĐ', nHinh = 0, nBang = 0;
const setChap = c => { chap = c; nHinh = 0; nBang = 0; };
const lbl = (kind, n) => `${kind} ${chap === 'PL' ? 'PL' : chap}.${n}`;

// Số hình theo tên tệp ảnh: chương được dựng 2 lần, lần đầu chỉ để ghi nhận số hình cho phần chữ tham chiếu
const FIG = {};
const H = file => FIG[file] || 'Hình ?';

function pngSize(file) {
  const b = fs.readFileSync(file);
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}
// Hình: ảnh + chú thích dưới ảnh + dòng nguồn
function fig(file, caption, source, widthCm = 16) {
  const f = path.join(IMG_DIR, file); const [w, h] = pngSize(f);
  let wp = widthCm / 2.54 * 96, hp = wp * h / w;
  if (hp > 21 / 2.54 * 96) { hp = 21 / 2.54 * 96; wp = hp * w / h; }   // không cao quá 21 cm
  nHinh++; FIG[file] = lbl('Hình', nHinh);
  return [
    new Paragraph({ children: [new ImageRun({ type: 'png', data: fs.readFileSync(f), transformation: { width: Math.round(wp), height: Math.round(hp) },
      altText: { title: caption, description: caption, name: file } })], alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 } }),
    new Paragraph({ children: runs(`${lbl('Hình', nHinh)}. ${caption}`), style: 'CaptionHinh', keepNext: !!source }),
    ...(source ? [new Paragraph({ children: runs(`Nguồn: ${source}`), style: 'NguonChu' })] : []),
  ];
}
// hai ảnh cạnh nhau (một chú thích)
function fig2(f1, f2, caption, source, wCm = 7.2) {
  const img = f => { const p = path.join(IMG_DIR, f); const [w, h] = pngSize(p); const wp = wCm / 2.54 * 96;
    return new ImageRun({ type: 'png', data: fs.readFileSync(p), transformation: { width: Math.round(wp), height: Math.round(wp * h / w) }, altText: { title: caption, description: caption, name: f } }); };
  nHinh++; FIG[f1] = lbl('Hình', nHinh);
  const none ={ style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  const cell = f => new TableCell({ children: [new Paragraph({ children: [img(f)], alignment: AlignmentType.CENTER })], width: { size: TEXT_W / 2, type: WidthType.DXA },
    borders: { top: none, bottom: none, left: none, right: none } });
  return [
    new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: [TEXT_W / 2, TEXT_W / 2], rows: [new TableRow({ children: [cell(f1), cell(f2)] })] }),
    new Paragraph({ children: runs(`${lbl('Hình', nHinh)}. ${caption}`), style: 'CaptionHinh', keepNext: !!source }),
    ...(source ? [new Paragraph({ children: runs(`Nguồn: ${source}`), style: 'NguonChu' })] : []),
  ];
}

// Bảng: chú thích trên bảng + bảng + dòng nguồn. widths: tỉ lệ cột; align: mảng 'l'|'c'|'r'
const B1 = { style: BorderStyle.SINGLE, size: 4, color: '000000' };
function tbl(caption, head, rows, widths, o = {}) {
  nBang++;
  const tot = widths.reduce((a, b) => a + b, 0), cw = widths.map(w => Math.round(w / tot * TEXT_W));
  cw[cw.length - 1] += TEXT_W - cw.reduce((a, b) => a + b, 0);
  const al = i => ({ l: AlignmentType.LEFT, c: AlignmentType.CENTER, r: AlignmentType.RIGHT }[(o.align || [])[i] || 'l']);
  const sz = o.size || 24;
  const mkCell = (txt, i, hd) => new TableCell({
    width: { size: cw[i], type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    borders: { top: B1, bottom: B1, left: B1, right: B1 },
    shading: hd ? { fill: 'E7E6E6', type: ShadingType.CLEAR, color: 'auto' } : undefined,
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: String(txt).split('\n').map(line => new Paragraph({ children: runs(line, { size: sz, bold: hd || undefined }),
      alignment: hd ? AlignmentType.CENTER : al(i), spacing: { line: 276, lineRule: LineRuleType.AUTO, after: 0 } })),
  });
  return [
    new Paragraph({ children: runs(`${lbl('Bảng', nBang)}. ${caption}`), style: 'CaptionBang', keepNext: true }),
    new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: cw,
      rows: [new TableRow({ tableHeader: true, cantSplit: true, children: head.map((h, i) => mkCell(h, i, true)) }),
             ...rows.map(r => new TableRow({ cantSplit: true, children: r.map((c, i) => mkCell(c ?? '', i, false)) }))] }),
    new Paragraph({ children: runs(o.source ? `Nguồn: ${o.source}` : ''), style: 'NguonChu' }),
  ];
}
// bảng đặc tả 2 cột (use case, không đánh số dòng tiêu đề)
function spec(caption, pairs, source) {
  return tbl(caption, ['Mục', 'Nội dung'], pairs, [2.2, 7.8], { source });
}
// khối mã nguồn
const code = (lines) => lines.split('\n').map((l, i, arr) => new Paragraph({
  children: [new TextRun({ text: l || ' ', font: 'Consolas', size: 19 })],
  shading: { fill: 'F2F2F2', type: ShadingType.CLEAR, color: 'auto' }, spacing: { line: 240, lineRule: LineRuleType.AUTO, after: 0 },
  indent: { left: 200, right: 200 }, keepLines: true,
}));
// công thức (canh giữa, nghiêng)
const eq = (t, no) => new Paragraph({ children: runs(t, { italics: true }), alignment: AlignmentType.CENTER, spacing: { ...LINE15, before: 60, after: 120 },
  tabStops: no ? [{ type: TabStopType.RIGHT, position: TEXT_W }] : undefined });

const vn = (x, dp = 2) => x === null || x === undefined ? '—' : Number(x).toLocaleString('vi-VN', { minimumFractionDigits: dp, maximumFractionDigits: dp }).replace('-', '−');

module.exports = { H, d, FONT, TEXT_W, LINE15, runs, P, center, blank, pageBreak, bullet, numbered, H1, H2, H3, Title, setChap, fig, fig2, tbl, spec, code, eq, vn };
