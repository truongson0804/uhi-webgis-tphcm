// Ghép báo cáo đồ án theo quy định trình bày của Khoa CNTT. Chạy: node bc/build.js <tệp ra>
const fs = require('fs');
const path = require('path');
const L = require('./lib');
const { d, FONT, TEXT_W, runs, Title, vn } = L;
const { Document, Packer, Paragraph, TextRun, Header, Footer, AlignmentType, TabStopType, PageNumber, TableOfContents, StyleLevel,
  LevelFormat, BorderStyle, PageBorderDisplay, PageBorderOffsetFrom, PageBorderZOrder, LineRuleType, NumberFormat } = d;
const pd = require('./phan_dau');
const ch1 = require('./chuong1'), ch2 = require('./chuong2'), ch3 = require('./chuong3');
const pc = require('./phan_cuoi');

const API = 'http://127.0.0.1:8000';
const get = async p => (await fetch(API + p)).json();
const range = (a, dp, sep = '–') => { const lo = Math.min(...a), hi = Math.max(...a); return `${vn(lo, dp)}${sep}${vn(hi, dp)}`; };

function parseCsv(txt) {
  const rows = []; let row = [], f = '', q = false;
  txt = txt.replace(/^\uFEFF/, '');
  for (let i = 0; i < txt.length; i++) {
    const c = txt[i];
    if (q) { if (c === '"' && txt[i + 1] === '"') { f += '"'; i++; } else if (c === '"') q = false; else f += c; }
    else if (c === '"') q = true; else if (c === ',') { row.push(f); f = ''; }
    else if (c === '\n' || c === '\r') { if (c === '\r' && txt[i + 1] === '\n') i++; row.push(f); rows.push(row); row = []; f = ''; }
    else f += c;
  }
  if (f || row.length) { row.push(f); rows.push(row); }
  const [h, ...rs] = rows.filter(r => r.length > 1);
  return rs.map(r => Object.fromEntries(h.map((k, i) => [k, r[i]])));
}

async function dataS() {
  const J = JSON.parse(fs.readFileSync(path.join(__dirname, 'data.json'), 'utf8'));
  const yearly = await get('/api/yearly-metrics/');
  const quality = await get('/api/data-quality/');
  const dist2026 = (await get('/api/map/district-stats/?year=2026')).filter(x => x.lst !== null);
  const utf = await get('/api/utfvi-zones/?year=2026');
  const tz = await get('/api/tvdi-zones/');
  const fc = await get('/api/map/forecast/');
  const urb = await get('/api/urbanization/');
  const tests = parseCsv(fs.readFileSync('D:/Do An Chuyen Nganh/uhi_webgis_django/kiem_thu/ket_qua_kiem_thu.csv', 'utf8'));

  const BIN = { 'Không UHI': '< 0', 'Yếu': '0 – 0,005', 'Trung bình': '0,005 – 0,010', 'Mạnh': '0,010 – 0,015', 'Rất mạnh': '0,015 – 0,020', 'Nghiêm trọng': '≥ 0,020' };
  const uc = utf.filter(z => z.class_name !== 'Không có dữ liệu'), utot = uc.reduce((a, z) => a + z.area_km2, 0);
  const pct = (x, t) => vn(x / t * 100, 1) + '%';
  const sg = x => (x < 0 ? '− ' : '+ ') + vn(Math.abs(x), 2);
  const dryShare = y => { const z = tz.filter(r => r.year === y && r.order < 5); const t = z.reduce((a, r) => a + r.area_km2, 0);
    return pct(z.filter(r => r.order >= 3).reduce((a, r) => a + r.area_km2, 0), t); };
  const bt = Object.fromEntries(fc.backtest.map(b => [b.model, b.error]));
  const DESC = {
    dashboard_region: 'Ranh giới vùng nghiên cứu (Polygon), diện tích', dashboard_yearlymetric: 'Chỉ số trung bình, hệ số r, TVDI theo năm',
    dashboard_utfvizone: 'Diện tích từng mức UTFVI theo năm', dashboard_tvdizone: 'Diện tích từng mức TVDI theo năm',
    dashboard_urbanizationforecast: 'Tỉ lệ đô thị hoá (quan trắc + Markov)', dashboard_heatsamplepoint: 'Điểm mẫu 100 m (Point) theo năm',
    dashboard_district: 'Quận/huyện GAUL 2015 (MultiPolygon)', dashboard_districtyearstat: 'Thống kê quận/huyện theo năm',
    dashboard_gridcell: 'Ô lưới 1 km (Point tâm ô) theo năm', dashboard_lstforecast: 'Dự báo LST 2027–2030 toàn vùng',
    dashboard_forecastbacktest: 'Kiểm định ngược 2026 (2 mô hình)', dashboard_forecastseries: 'Dự báo theo chỉ số × khu vực',
  };
  const tables = Object.entries(J.counts).map(([k, n]) => [k, DESC[k], vn(n, 0)]);
  return {
    v: { ee: '1.7.42', geemap: '0.38.4', pandas: '2.2.3', numpy: '2.1.3', sklearn: '1.6.1', mpl: '3.10.0', pyNb: '3.13.5', pyWeb: '3.11.9',
         django: J.django, drf: J.drf, psycopg: J.psycopg, pg: J.pg, postgis: J.postgis, geos: J.geos, leaflet: '1.9.4', chartjs: '4.4.4' },
    yearly, quality, dist2026, fc, tests, q18: J.q18, q14: J.q14, tables,
    totalRows: vn(Object.values(J.counts).reduce((a, b) => a + b, 0), 0),
    nImg: { 2020: 23, 2021: 19, 2022: 21, 2023: 24, 2024: 43, 2025: 19, 2026: 28 },   // output mục 4 notebook
    lstMin: vn(Math.min(...yearly.map(r => r.avg_lst)), 1), lstMax: vn(Math.max(...yearly.map(r => r.avg_lst)), 1),
    rNdbi: range(yearly.map(r => r.r_lst_ndbi), 2), rNdvi: (() => { const a = yearly.map(r => r.r_lst_ndvi); return `${vn(Math.min(...a), 2)} đến ${vn(Math.max(...a), 2)}`; })(),
    tvdiMin: vn(Math.min(...yearly.map(r => r.avg_tvdi)), 2), tvdiMax: vn(Math.max(...yearly.map(r => r.avg_tvdi)), 2),
    btLin: vn(bt.tuyen_tinh, 2), btPoly: vn(bt.da_thuc_bac_2, 2), btLinN: bt.tuyen_tinh, btPolyN: bt.da_thuc_bac_2,
    lst2030: vn(fc.forecast.find(f => f.year === 2030).lst_linear, 1),
    urb2026: vn(urb.find(u => u.year === 2026).urban_ratio_percent, 1), urb2030: vn(urb.find(u => u.year === 2030).urban_ratio_percent, 1),
    nTables: 12, nApi: 17, testPass: `${tests.filter(t => t.ket_qua === 'Đạt').length}/${tests.length}`,
    utfvi: { rows: uc.map(z => [z.class_name, BIN[z.class_name], vn(z.area_km2, 1), pct(z.area_km2, utot)]), tot: vn(utot, 1),
             nodata: vn(utf.find(z => z.class_name === 'Không có dữ liệu').area_km2, 1), nghiemTrong: pct(uc.find(z => z.class_name === 'Nghiêm trọng').area_km2, utot) },
    tvdiYears: yearly.map(r => [String(r.year), `${vn(r.tvdi_dry_a, 2)} ${sg(r.tvdi_dry_b)}·NDVI`, vn(r.tvdi_dry_r2, 2),
      `${vn(r.tvdi_wet_a, 2)} ${sg(r.tvdi_wet_b)}·NDVI`, vn(r.tvdi_wet_r2, 2), vn(r.avg_tvdi, 3), dryShare(r.year)]),
    tvdiDry2026: dryShare(2026),
    rTvdiLst: range(J.corrTvdi.map(r => r[1]), 2), rTvdiNdvi: (() => { const a = J.corrTvdi.map(r => r[2]); return `${vn(Math.min(...a), 2)} đến ${vn(Math.max(...a), 2)}`; })(),
  };
}

// ---- header / footer theo quy định: đề tài trái – GVHD phải; tên SV trái – số trang phải
const hdr = () => new Header({ children: [new Paragraph({
  children: [new TextRun({ text: 'Phân tích, đánh giá và mô phỏng đảo nhiệt đô thị TP.HCM 2020–2026', italics: true, size: 20, font: FONT }),
             new TextRun({ text: '\tGVHD: ' + pd.GV, italics: true, size: 20, font: FONT })],
  tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W }], border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: '000000', space: 2 } } })] });
const ftr = withNumber => new Footer({ children: [new Paragraph({
  children: [new TextRun({ text: 'SVTH: ' + pd.SV, italics: true, size: 20, font: FONT }),
             ...(withNumber ? [new TextRun({ children: ['\t', PageNumber.CURRENT], size: 22, font: FONT })] : [])],
  tabStops: [{ type: TabStopType.RIGHT, position: TEXT_W }], border: { top: { style: BorderStyle.SINGLE, size: 4, color: '000000', space: 2 } } })] });

const PAGE = { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1701, right: 1134, header: 567, footer: 567 } };

(async () => {
  const S = await dataS();
  const R = pc.R;
  const toc = (title, opts) => [new Paragraph({ children: [new TextRun({ text: title, bold: true, size: 28, font: FONT })], alignment: AlignmentType.CENTER, spacing: { after: 240 }, pageBreakBefore: true }),
    new TableOfContents(title, { hyperlink: true, ...opts })];

  ch3(S, R);   // lượt đầu: chỉ để ghi nhận số hình cho phần chữ tham chiếu (L.H)
  const body = [
    ...pd.moDau(S, R), ...ch1(S, R), ...ch2(S, R), ...ch3(S, R), ...pc.ketLuan(S), ...pc.phuLuc(S), ...pc.taiLieu(),
  ];
  const nhanXetGV = pd.nhanXet('NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN', [['1. Kết cấu và phương pháp trình bày:', 4], ['2. Cơ sở lý luận:', 4], ['3. Tính thực tiễn và khả năng ứng dụng:', 4], ['4. Kết quả đạt được:', 4]], 'Giảng viên hướng dẫn');
  const nhanXetPB = pd.nhanXet('NHẬN XÉT CỦA NGƯỜI PHẢN BIỆN', [['1. Ưu điểm của đồ án:', 4], ['2. Những vấn đề cần làm rõ, hạn chế:', 5], ['3. Quan điểm phản biện:', 5]], 'Người phản biện');
  const lich = pd.lichLamViec().map((p, i) => p); // bảng lịch làm việc giữ chú thích để có trong danh mục bảng
  const front = [
    ...pd.camOn(), new Paragraph({ pageBreakBefore: true, children: [] }), ...pd.camDoan().slice(0),
    new Paragraph({ pageBreakBefore: true, children: [] }), ...nhanXetGV,
    new Paragraph({ pageBreakBefore: true, children: [] }), ...nhanXetPB,
    new Paragraph({ pageBreakBefore: true, children: [] }), ...lich,
    new Paragraph({ pageBreakBefore: true, children: [] }), ...pd.tomTat(S),
    ...toc('MỤC LỤC', { headingStyleRange: '1-3' }),
    ...toc('DANH MỤC SƠ ĐỒ, HÌNH', { stylesWithLevels: [new StyleLevel('CaptionHinh', 1)] }),
    ...toc('DANH MỤC BẢNG BIỂU', { stylesWithLevels: [new StyleLevel('CaptionBang', 1)] }),
    new Paragraph({ pageBreakBefore: true, children: [] }), ...pd.vietTat(),
  ];

  const numbering = { config: [
    { reference: 'gach', levels: [{ level: 0, format: LevelFormat.BULLET, text: '–', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 567, hanging: 283 } } } },
                                  { level: 1, format: LevelFormat.BULLET, text: '+', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 1134, hanging: 283 } } } }] },
    ...Array.from({ length: 40 }, (_, i) => ({ reference: `so${i}`, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 567, hanging: 340 } } } }] })),
  ] };
  const LS = { line: 360, lineRule: LineRuleType.AUTO };
  const styles = {
    default: { document: { run: { font: FONT, size: 26, color: '000000' }, paragraph: { spacing: LS } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { size: 32, bold: true, font: FONT, color: '000000' }, paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 0, after: 360, ...LS }, outlineLevel: 0, keepNext: true } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { size: 32, bold: true, font: FONT, color: '000000' }, paragraph: { spacing: { before: 240, after: 120, ...LS }, outlineLevel: 1, keepNext: true } },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { size: 28, bold: true, italics: true, font: FONT, color: '000000' }, paragraph: { spacing: { before: 160, after: 80, ...LS }, outlineLevel: 2, keepNext: true } },
      { id: 'CaptionHinh', name: 'CaptionHinh', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { size: 26, italics: true, font: FONT }, paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 60, after: 40, line: 300, lineRule: LineRuleType.AUTO } } },
      { id: 'CaptionBang', name: 'CaptionBang', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { size: 26, bold: true, font: FONT }, paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 160, after: 80, line: 300, lineRule: LineRuleType.AUTO }, keepNext: true } },
      { id: 'NguonChu', name: 'NguonChu', basedOn: 'Normal', next: 'Normal',
        run: { size: 22, italics: true, font: FONT }, paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 40, after: 200, line: 276, lineRule: LineRuleType.AUTO } } },
    ],
  };
  const footnotes = { 1: { children: [new Paragraph({ children: runs('Theo Nghị quyết số 202/2025/QH15 của Quốc hội về việc sắp xếp đơn vị hành chính cấp tỉnh ' + R('QuocHoi') + '. Do vùng nghiên cứu được xác định theo bộ ranh giới FAO GAUL 2015 ' + R('FAO') + ', các tên tỉnh, quận/huyện trong báo cáo là tên trước khi sắp xếp.', { size: 20 }) })] } };

  const border = { pageBorderTop: { style: BorderStyle.DOUBLE, size: 12, color: '000000', space: 24 }, pageBorderBottom: { style: BorderStyle.DOUBLE, size: 12, color: '000000', space: 24 },
    pageBorderLeft: { style: BorderStyle.DOUBLE, size: 12, color: '000000', space: 24 }, pageBorderRight: { style: BorderStyle.DOUBLE, size: 12, color: '000000', space: 24 } };
  const doc = new Document({
    creator: pd.SV, title: 'Báo cáo đồ án chuyên ngành – Đảo nhiệt đô thị TP.HCM 2020–2026', description: 'Đồ án chuyên ngành Tin học Môi trường',
    styles, numbering, footnotes, features: { updateFields: true },
    sections: [
      { properties: { page: { ...PAGE, borders: { pageBorders: { display: PageBorderDisplay.ALL_PAGES, offsetFrom: PageBorderOffsetFrom.TEXT, zOrder: PageBorderZOrder.FRONT }, ...border } } },
        children: [...pd.cover(), new Paragraph({ pageBreakBefore: true, children: [] }), ...pd.cover()] },
      { properties: { page: PAGE }, headers: { default: hdr() }, footers: { default: ftr(false) }, children: front },
      { properties: { page: { ...PAGE, pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL } } }, headers: { default: hdr() }, footers: { default: ftr(true) }, children: body },
    ],
  });
  const out = process.argv[2] || path.join(__dirname, 'BaoCao.docx');
  fs.writeFileSync(out, await Packer.toBuffer(doc));
  console.log('Đã ghi', out);
})().catch(e => { console.error(e); process.exit(1); });
