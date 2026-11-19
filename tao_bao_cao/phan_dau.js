// Trang bìa, các trang đầu (không đánh số) và phần Mở đầu
const L = require('./lib');
const { d, P, center, blank, bullet, numbered, H1, H2, Title, setChap, tbl, runs, FONT, LINE15 } = L;
const { Paragraph, TextRun, ImageRun, AlignmentType, TabStopType, LineRuleType } = d;

const SV = 'Đậu Trường Sơn', MSSV = '1250080162', LOP = '12_ĐH_THMT', GV = 'ThS. Ngô Tân Khai';
const DE_TAI = 'PHÂN TÍCH, ĐÁNH GIÁ VÀ MÔ PHỎNG ĐẢO NHIỆT ĐÔ THỊ CỦA TP. HỒ CHÍ MINH TỪ NĂM 2020 ĐẾN 2026';

function cover() {
  const c = (t, size, bold = true, after = 0) => new Paragraph({ children: [new TextRun({ text: t, bold, size, font: FONT })], alignment: AlignmentType.CENTER, spacing: { line: 300, lineRule: LineRuleType.AUTO, after } });
  const info = (k, v) => new Paragraph({ children: [new TextRun({ text: k, size: 28, font: FONT }), new TextRun({ text: '\t' + v, bold: true, size: 28, font: FONT })],
    tabStops: [{ type: TabStopType.LEFT, position: 4100 }], indent: { left: 1400 }, spacing: { line: 360, lineRule: LineRuleType.AUTO, after: 0 } });
  return [
    c('TRƯỜNG ĐẠI HỌC TÀI NGUYÊN VÀ MÔI TRƯỜNG TP. HỒ CHÍ MINH', 25),
    c('KHOA CÔNG NGHỆ THÔNG TIN', 25, true, 120),
    new Paragraph({ children: [new ImageRun({ type: 'png', data: require('fs').readFileSync(require('path').join(__dirname, 'img', 'logo.png')),
      transformation: { width: 132, height: 132 }, altText: { title: 'Logo trường', description: 'Logo Trường ĐH Tài nguyên và Môi trường TP.HCM', name: 'logo' } })],
      alignment: AlignmentType.CENTER, spacing: { before: 240, after: 240 } }),
    c('ĐỒ ÁN CHUYÊN NGÀNH', 36, true, 60),
    c('NGÀNH TIN HỌC MÔI TRƯỜNG', 28, true),
    ...blank(1),
    c('ĐỀ TÀI:', 28, true, 120),
    c('PHÂN TÍCH, ĐÁNH GIÁ VÀ MÔ PHỎNG', 36, true),
    c('ĐẢO NHIỆT ĐÔ THỊ CỦA TP. HỒ CHÍ MINH', 36, true),
    c('TỪ NĂM 2020 ĐẾN 2026', 36, true),
    ...blank(2),
    info('Giảng viên hướng dẫn:', GV),
    info('Sinh viên thực hiện:', SV),
    info('Mã số sinh viên:', MSSV),
    info('Lớp:', LOP),
    info('Khóa:', '2023 – 2027'),
    ...blank(3),
    c('TP. Hồ Chí Minh, tháng 11 năm 2026', 28, false),
  ];
}

function camOn() {
  return [
    Title('LỜI CẢM ƠN'),
    P(`Em xin chân thành cảm ơn ${GV} đã tận tình hướng dẫn, góp ý và định hướng cho em trong suốt quá trình thực hiện đồ án, từ việc xác định bài toán, lựa chọn dữ liệu đến cách phân tích, đánh giá và trình bày kết quả.`),
    P('Em xin chân thành cảm ơn quý thầy cô Khoa Công nghệ Thông tin, Trường Đại học Tài nguyên và Môi trường TP. Hồ Chí Minh đã truyền đạt những kiến thức nền tảng về hệ thống thông tin địa lý, viễn thám, cơ sở dữ liệu và lập trình ứng dụng, giúp em có đủ nền tảng để tự thực hiện đề tài này.'),
    P('Do thời gian và kiến thức còn hạn chế, đồ án vẫn còn những điểm cần được bổ sung và hoàn thiện: mỗi năm mới chỉ sử dụng một ảnh ghép mùa khô, chưa có số liệu trạm khí tượng để đối chiếu nhiệt độ bề mặt; chuỗi số liệu 7 năm còn ngắn cho việc dự báo; ranh giới quận/huyện chưa cập nhật theo địa giới hành chính hiện hành; và ứng dụng WebGIS chưa được triển khai lên máy chủ công khai. Em rất mong nhận được ý kiến đóng góp của quý thầy cô để em khắc phục những hạn chế này và hoàn thiện đề tài tốt hơn.'),
    ...blank(1),
    new Paragraph({ children: runs('*TP. Hồ Chí Minh, ngày ...... tháng ...... năm 2026*'), alignment: AlignmentType.RIGHT, spacing: LINE15 }),
    new Paragraph({ children: runs('**Sinh viên thực hiện**'), alignment: AlignmentType.RIGHT, indent: { right: 900 }, spacing: LINE15 }),
    ...blank(3),
    new Paragraph({ children: runs(`**${SV}**`), alignment: AlignmentType.RIGHT, indent: { right: 1000 }, spacing: LINE15 }),
  ];
}

function camDoan() {
  return [
    Title('LỜI CAM ĐOAN'),
    P(`Em xin cam đoan đồ án chuyên ngành “Phân tích, đánh giá và mô phỏng đảo nhiệt đô thị của TP. Hồ Chí Minh từ năm 2020 đến 2026” là kết quả do em tự thực hiện dưới sự hướng dẫn của ${GV}.`),
    P('Toàn bộ số liệu trong báo cáo được tính từ dữ liệu thật: ảnh vệ tinh Landsat 8/9 (USGS), ranh giới hành chính FAO GAUL 2015 và lớp phủ ESA WorldCover, xử lý bằng chương trình do em viết trên Google Earth Engine; không có số liệu nào được tự đặt ra hoặc chỉnh sửa cho đẹp. Các giá trị bất thường và hạn chế của dữ liệu được trình bày công khai trong báo cáo.'),
    P('Các nội dung tham khảo từ công trình, tài liệu của tác giả khác đều được trích dẫn nguồn đầy đủ trong danh mục tài liệu tham khảo. Nếu phát hiện có sự gian lận, em xin hoàn toàn chịu trách nhiệm trước Khoa và Nhà trường.'),
    ...blank(1),
    new Paragraph({ children: runs('*TP. Hồ Chí Minh, ngày ...... tháng ...... năm 2026*'), alignment: AlignmentType.RIGHT, spacing: LINE15 }),
    new Paragraph({ children: runs('**Sinh viên thực hiện**'), alignment: AlignmentType.RIGHT, indent: { right: 900 }, spacing: LINE15 }),
    ...blank(3),
    new Paragraph({ children: runs(`**${SV}**`), alignment: AlignmentType.RIGHT, indent: { right: 1000 }, spacing: LINE15 }),
  ];
}

// trang nhận xét: các mục gợi ý + dòng chấm để giảng viên viết tay, KHÔNG có ô cho điểm
function nhanXet(title, muc, ky) {
  // dòng chấm bằng tab có dấu chấm dẫn: luôn dài đúng một dòng
  const dots = n => Array.from({ length: n }, () => new Paragraph({ children: [new TextRun({ text: '\t', font: FONT, size: 24 })],
    tabStops: [{ type: TabStopType.RIGHT, position: L.TEXT_W, leader: 'dot' }], spacing: { line: 360, lineRule: LineRuleType.AUTO, after: 0 } }));
  const out = [Title(title)];
  muc.forEach(([m, n]) => { out.push(new Paragraph({ children: runs(`**${m}**`), spacing: { ...LINE15, after: 0 } }), ...dots(n)); });
  out.push(new Paragraph({ children: runs('*TP. Hồ Chí Minh, ngày ...... tháng ...... năm 2026*'), alignment: AlignmentType.RIGHT, spacing: { ...LINE15, before: 120 } }),
    new Paragraph({ children: runs(`**${ky}**`), alignment: AlignmentType.RIGHT, indent: { right: 700 }, spacing: LINE15 }),
    new Paragraph({ children: runs('*(Ký và ghi rõ họ tên)*'), alignment: AlignmentType.RIGHT, indent: { right: 800 }, spacing: LINE15 }));
  return out;
}

function lichLamViec() {
  const nd = [
    'Nhận đề tài; tìm hiểu bài toán đảo nhiệt đô thị; viết đề cương',
    'Tìm hiểu Google Earth Engine, dữ liệu Landsat 8/9 Collection 2 Level 2; cài đặt môi trường Python',
    'Xác định vùng nghiên cứu (3 tỉnh cũ, FAO GAUL); tạo ảnh ghép mùa khô 2020–2026; che mây',
    'Tính LST, NDVI, NDBI, NDWI; thống kê trung bình toàn vùng theo năm',
    'Tính UTFVI và diện tích từng mức; lấy điểm mẫu; phân tích tương quan Pearson',
    'Xử lý giá trị bất thường (siết bộ lọc mây, ST_QA); lưới 1 km và thống kê quận/huyện',
    'Mô phỏng: hồi quy dự báo LST, kiểm định ngược 2026, chuỗi Markov đô thị hoá',
    'Thiết kế cơ sở dữ liệu PostgreSQL/PostGIS; xây dựng REST API bằng Django',
    'Xây dựng trang tổng quan (biểu đồ, so sánh hai năm, bản đồ ảnh)',
    'Xây dựng trang bản đồ tương tác lưới 1 km (lọc, tra cứu, xếp hạng, dự báo)',
    'Tính chỉ số khô hạn TVDI; kiểm thử API và giao diện; hoàn thiện ứng dụng',
    'Viết báo cáo, chỉnh sửa theo góp ý của giảng viên hướng dẫn',
  ];
  return [
    Title('LỊCH LÀM VIỆC'),
    ...tbl('Lịch làm việc với giảng viên hướng dẫn', ['Tuần', 'Nội dung', 'Địa điểm', 'Nhận xét của GVHD', 'Chữ ký của GVHD'],
      nd.map((t, i) => [String(i + 1), t, 'Trường Đại học Tài nguyên và Môi trường TP.HCM', '', '']), [0.8, 3.8, 2.3, 2.2, 1.4], { align: ['c', 'l', 'c'], size: 23 }).filter((_, i) => i === 1),
  ];
}

function tomTat(S) {
  return [
    Title('TÓM TẮT'),
    P(`**Vấn đề giải quyết.** TP. Hồ Chí Minh (gồm TP.HCM cũ, Bình Dương cũ và Bà Rịa – Vũng Tàu cũ sau sáp nhập 01/07/2025) đô thị hoá nhanh, làm gia tăng hiện tượng đảo nhiệt đô thị. Trạm quan trắc mặt đất không đủ dày để thấy phân bố nhiệt theo không gian, trong khi kết quả phân tích ảnh vệ tinh thường chỉ nằm trong báo cáo tĩnh, khó tra cứu.`),
    P(`**Mục tiêu đạt được.** Xây dựng quy trình xử lý ảnh Landsat 8/9 trên Google Earth Engine để tính nhiệt độ bề mặt (LST), NDVI, NDBI, NDWI, UTFVI và chỉ số khô hạn TVDI cho 7 năm mùa khô 2020–2026; phân tích tương quan, dự báo xu hướng đến 2030, mô phỏng đô thị hoá; và xây dựng ứng dụng WebGIS để tra cứu toàn bộ kết quả.`),
    P(`**Kỹ thuật sử dụng.** Che mây theo bit QA_PIXEL và ST_QA, ảnh ghép trung vị; thống kê nhiều quy mô (toàn vùng, 38 quận/huyện, lưới 1 km, điểm mẫu 100 m); TVDI theo phương pháp tam giác LST–NDVI với cạnh khô/ướt hồi quy theo phân vị; hồi quy tuyến tính và đa thức có kiểm định ngược; chuỗi Markov. Ứng dụng gồm PostgreSQL/PostGIS, Django REST Framework, Leaflet và Chart.js.`),
    P(`**Kết quả.** LST trung bình mùa khô dao động ${S.lstMin}–${S.lstMax}°C; quận nội thành nóng hơn huyện Cần Giờ khoảng 12°C. LST tương quan dương mạnh với NDBI (r = ${S.rNdbi}) và âm yếu với NDVI (r = ${S.rNdvi}). TVDI trung bình ${S.tvdiMin}–${S.tvdiMax}, khu đô thị – công nghiệp khô hạn nhất. Mô hình tuyến tính được chọn qua kiểm định ngược (sai số ${S.btLin}°C so với ${S.btPoly}°C của đa thức), dự báo LST năm 2030 khoảng ${S.lst2030}°C; tỉ lệ đô thị hoá mô phỏng đạt ${S.urb2030}% năm 2030. WebGIS gồm ${S.nTables} bảng dữ liệu, ${S.nApi} API và hai trang giao diện; ${S.testPass} ca kiểm thử tự động đều đạt.`),
    P(`**Kết luận.** Đề tài đạt các mục tiêu đề ra. Hạn chế: chỉ có một ảnh ghép mùa khô mỗi năm và số ảnh hợp lệ không đồng đều; chuỗi 7 năm quá ngắn cho dự báo; ranh giới quận/huyện GAUL 2015 đã cũ; LST chưa được đối chiếu với nhiệt độ không khí thực đo.`),
  ];
}

const VIET_TAT = [
  ['API', 'Application Programming Interface – Giao diện lập trình ứng dụng'], ['CSDL', 'Cơ sở dữ liệu'], ['CSV', 'Comma-Separated Values – Tệp giá trị phân tách bằng dấu phẩy'],
  ['DRF', 'Django REST Framework'], ['ERD', 'Entity Relationship Diagram – Sơ đồ quan hệ thực thể'], ['ESA', 'European Space Agency – Cơ quan Vũ trụ châu Âu'],
  ['FAO', 'Food and Agriculture Organization – Tổ chức Lương thực và Nông nghiệp Liên Hợp Quốc'], ['GAUL', 'Global Administrative Unit Layers – Lớp đơn vị hành chính toàn cầu (FAO)'],
  ['GEE', 'Google Earth Engine'], ['GIS', 'Geographic Information System – Hệ thống thông tin địa lý'], ['GVHD', 'Giảng viên hướng dẫn'],
  ['KNN', 'K-Nearest Neighbors – Tìm láng giềng gần nhất'], ['LST', 'Land Surface Temperature – Nhiệt độ bề mặt đất'],
  ['NDBI', 'Normalized Difference Built-up Index – Chỉ số khác biệt xây dựng chuẩn hoá'], ['NDVI', 'Normalized Difference Vegetation Index – Chỉ số khác biệt thực vật chuẩn hoá'],
  ['NDWI', 'Normalized Difference Water Index – Chỉ số khác biệt nước chuẩn hoá'], ['OLI', 'Operational Land Imager – Cảm biến ảnh mặt đất của Landsat 8/9'],
  ['ORM', 'Object-Relational Mapping – Ánh xạ đối tượng – quan hệ'], ['QA', 'Quality Assessment – Băng đánh giá chất lượng'], ['REST', 'Representational State Transfer'],
  ['SR', 'Surface Reflectance – Phản xạ bề mặt'], ['ST', 'Surface Temperature – Nhiệt độ bề mặt (sản phẩm Landsat)'], ['SV', 'Sinh viên'],
  ['TIRS', 'Thermal Infrared Sensor – Cảm biến hồng ngoại nhiệt của Landsat 8/9'], ['TP.HCM', 'Thành phố Hồ Chí Minh'],
  ['TVDI', 'Temperature Vegetation Dryness Index – Chỉ số khô hạn nhiệt độ – thực vật'], ['UC', 'Use case – Ca sử dụng'],
  ['UHI', 'Urban Heat Island – Đảo nhiệt đô thị'], ['UML', 'Unified Modeling Language – Ngôn ngữ mô hình hoá thống nhất'],
  ['USGS', 'United States Geological Survey – Cục Khảo sát Địa chất Hoa Kỳ'], ['UTFVI', 'Urban Thermal Field Variance Index – Chỉ số phương sai trường nhiệt đô thị'],
  ['UTM', 'Universal Transverse Mercator – Hệ tọa độ phẳng UTM'], ['WebGIS', 'Hệ thống thông tin địa lý trên nền web'],
];
function vietTat() {
  setChap('VT');
  return [Title('KÝ HIỆU CÁC CỤM TỪ VIẾT TẮT'),
    ...tbl('Danh sách từ viết tắt', ['Viết tắt', 'Ý nghĩa'], VIET_TAT, [1.6, 8.4], { size: 24 }).filter((_, i) => i !== 0 && i !== 2)];
}

function moDau(S, R) {
  setChap('0');
  return [
    H1('MỞ ĐẦU'),
    H2('1. Tên đề tài'),
    P('“Phân tích, đánh giá và mô phỏng đảo nhiệt đô thị của TP. Hồ Chí Minh từ năm 2020 đến 2026”.'),
    H2('2. Cơ sở khoa học'),
    P(`Đảo nhiệt đô thị (Urban Heat Island – UHI) là hiện tượng khu vực đô thị có nhiệt độ cao hơn vùng ven và nông thôn xung quanh, do bề mặt bê tông, nhựa đường hấp thụ và tích trữ nhiệt, mật độ cây xanh và mặt nước thấp, cùng nhiệt thải từ hoạt động con người ${R('Oke')}. Ảnh vệ tinh có băng hồng ngoại nhiệt như Landsat 8/9 cho phép đo nhiệt độ bề mặt đất (Land Surface Temperature – LST) đồng thời trên toàn bộ một vùng rộng với độ phân giải khoảng 30–100 m, bổ sung cho mạng lưới trạm khí tượng vốn thưa ${R('USGS')}.`),
    P(`Các chỉ số phổ như NDVI (thực vật), NDBI (xây dựng) và NDWI (nước) đã được chứng minh có quan hệ chặt với LST và được dùng rộng rãi để giải thích nguyên nhân đảo nhiệt ${R('Weng')}. Nền tảng điện toán đám mây Google Earth Engine (GEE) cho phép xử lý hàng trăm ảnh vệ tinh trên máy chủ mà không cần tải dữ liệu thô về máy cá nhân ${R('Gorelick')}, là cơ sở để đề tài phân tích chuỗi 7 năm liên tục.`),
    H2('3. Tính thực tiễn'),
    P('Sau đợt sắp xếp đơn vị hành chính ngày 01/07/2025, TP. Hồ Chí Minh mới gồm TP.HCM cũ, tỉnh Bình Dương cũ và tỉnh Bà Rịa – Vũng Tàu cũ[[1]], là vùng đô thị – công nghiệp lớn nhất cả nước với tốc độ bê tông hoá nhanh. Nắng nóng gia tăng ảnh hưởng đến sức khoẻ người dân, chi phí năng lượng làm mát và chất lượng sống. Các cơ quan quy hoạch, môi trường cần biết **nơi nào nóng nhất, nóng hơn bao nhiêu, do đâu và đang thay đổi ra sao** để ưu tiên tăng cây xanh, mặt nước hoặc điều chỉnh mật độ xây dựng.'),
    P('Tuy nhiên kết quả phân tích viễn thám thường chỉ được trình bày dưới dạng ảnh tĩnh trong báo cáo, khó tra cứu theo khu vực hoặc theo năm. Vì vậy đề tài vừa phân tích dữ liệu, vừa xây dựng một ứng dụng WebGIS để người không chuyên cũng có thể xem, so sánh và tra cứu kết quả.'),
    H2('4. Mục tiêu đạt được'),
    ...numbered([
      'Xây dựng quy trình tự động trên GEE tính LST, NDVI, NDBI, NDWI, UTFVI và TVDI cho mùa khô các năm 2020–2026 trên toàn vùng TP.HCM mới, kèm đánh giá chất lượng dữ liệu.',
      'Đánh giá phân bố không gian của nhiệt độ bề mặt theo quận/huyện và theo lưới ô 1 km; xác định mức độ đảo nhiệt (UTFVI) và mức khô hạn (TVDI).',
      'Phân tích mối quan hệ giữa LST với thực vật và mức độ xây dựng bằng hệ số tương quan Pearson theo từng năm.',
      'Mô phỏng xu hướng: dự báo LST trung bình đến năm 2030 bằng hồi quy có kiểm định ngược; mô phỏng tỉ lệ đô thị hoá bằng chuỗi Markov.',
      'Xây dựng ứng dụng WebGIS (PostgreSQL/PostGIS, Django REST Framework, Leaflet) cho phép xem, lọc, so sánh, tra cứu và tải số liệu.',
    ]),
    H2('5. Phương pháp nghiên cứu'),
    bullet('**Tổng quan tài liệu:** tìm hiểu các công trình về chỉ số viễn thám, đảo nhiệt đô thị và nền tảng GEE.'),
    bullet('**Viễn thám và GIS:** xử lý ảnh Landsat 8/9 Collection 2 Level 2 trên GEE; phân tích không gian theo ranh giới hành chính và lưới đều.'),
    bullet('**Thống kê:** trung bình vùng, phân vị, tương quan Pearson, hồi quy tuyến tính và đa thức, hệ số xác định R².'),
    bullet('**Mô hình hoá:** kiểm định ngược (backtest) cho mô hình dự báo; chuỗi Markov cho đô thị hoá.'),
    bullet('**Phân tích – thiết kế và phát triển phần mềm:** phân tích yêu cầu, mô hình hoá UML (use case, tuần tự, hoạt động), thiết kế CSDL không gian, xây dựng REST API và giao diện web; kiểm thử tự động.'),
    H2('6. Nội dung công việc'),
    ...tbl('Nội dung công việc và kết quả tương ứng', ['Nội dung', 'Công việc chính', 'Kết quả'], [
      ['1. Thu thập, tiền xử lý', 'Vùng nghiên cứu, truy vấn ảnh, che mây, ảnh ghép trung vị', 'Ảnh ghép mùa khô 7 năm'],
      ['2. Tính chỉ số', 'LST, NDVI, NDBI, NDWI, UTFVI, TVDI', 'Bảng số liệu, ảnh bản đồ 6 lớp × 7 năm'],
      ['3. Thống kê không gian', 'Toàn vùng, 38 quận/huyện, lưới 1 km, điểm mẫu', 'CSV, GeoJSON (mục 5, 9b, 9d, 9e notebook)'],
      ['4. Phân tích, mô phỏng', 'Tương quan, hồi quy + kiểm định ngược, Markov', 'Hệ số r, dự báo 2027–2030, tỉ lệ đô thị hoá'],
      ['5. Xây dựng WebGIS', 'CSDL PostGIS, REST API, trang tổng quan, trang bản đồ', 'Ứng dụng chạy được, mã nguồn'],
      ['6. Kiểm thử, báo cáo', 'Kiểm thử API và giao diện, viết báo cáo', '18 ca kiểm thử tự động, báo cáo'],
    ], [2.2, 4.4, 3.4], { source: 'Sinh viên tự tổng hợp.' }),
    H2('7. Đối tượng và phạm vi nghiên cứu'),
    bullet('**Đối tượng:** nhiệt độ bề mặt đất và hiện tượng đảo nhiệt đô thị; các yếu tố bề mặt liên quan (thực vật, xây dựng, nước, độ ẩm).'),
    bullet('**Phạm vi không gian:** TP.HCM sau sáp nhập (TP.HCM cũ, Bình Dương cũ, Bà Rịa – Vũng Tàu cũ), xác định theo FAO GAUL 2015; thống kê chi tiết theo 38 quận/huyện của bộ ranh giới này.'),
    bullet('**Phạm vi thời gian:** mùa khô (01/01–31/03) mỗi năm từ 2020 đến 2026; dự báo đến 2030.'),
    bullet('**Phạm vi dữ liệu:** ảnh Landsat 8/9 Collection 2 Level 2; ESA WorldCover 2020–2021 cho mô phỏng đô thị hoá. Không sử dụng dữ liệu theo tháng và không có số liệu trạm khí tượng.'),
    H2('8. Đơn vị thực hiện'),
    P('Đề tài do sinh viên tự tìm hiểu và thực hiện trong khuôn khổ đồ án chuyên ngành, không thực hiện theo đặt hàng của đơn vị hay công ty nào. Toàn bộ dữ liệu sử dụng là dữ liệu mở.'),
    H2('9. Cấu trúc báo cáo'),
    P('Ngoài phần Mở đầu, Kết luận, Phụ lục và Tài liệu tham khảo, báo cáo gồm ba chương:', { keepNext: true }),
    bullet('**Chương 1 – Tổng quan tài liệu:** bài toán đảo nhiệt đô thị, các công trình liên quan, cơ sở lý thuyết về chỉ số viễn thám và mô hình, cơ sở kỹ thuật về công nghệ sử dụng.'),
    bullet('**Chương 2 – Phương pháp thực hiện:** yêu cầu kỹ thuật, thiết kế tổng thể, phân tích thiết kế hệ thống (use case, đặc tả, sơ đồ tuần tự, hoạt động, ERD, API), lựa chọn công nghệ, thuật toán và thách thức.'),
    bullet('**Chương 3 – Cài đặt thử nghiệm, kết quả và đánh giá:** môi trường, quá trình thực hiện, kết quả phân tích dữ liệu, kết quả xây dựng WebGIS, kiểm thử và đánh giá.'),
  ];
}

module.exports = { cover, camOn, camDoan, nhanXet, lichLamViec, tomTat, vietTat, moDau, SV, GV, DE_TAI };
