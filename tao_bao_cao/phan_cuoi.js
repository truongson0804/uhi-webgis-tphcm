// KẾT LUẬN, PHỤ LỤC, TÀI LIỆU THAM KHẢO
const L = require('./lib');
const { d, P, bullet, numbered, H1, H2, H3, setChap, tbl, fig, code, runs, LINE15, vn } = L;
const { Paragraph, AlignmentType } = d;

// Tài liệu tham khảo: [khóa, phần định dạng]. Thứ tự: Tiếng Việt rồi Tiếng Anh (xếp theo họ / tên tổ chức)
const REFS_VI = [
  ['QuocHoi', '**Quốc hội nước Cộng hoà xã hội chủ nghĩa Việt Nam**. *Nghị quyết số 202/2025/QH15 về việc sắp xếp đơn vị hành chính cấp tỉnh*. Thông qua ngày 12/6/2025, hiệu lực từ 12/6/2025.'],
];
const REFS_EN = [
  ['Leaflet', '**Agafonkin, V. và cộng đồng Leaflet**. *Leaflet – an open-source JavaScript library for mobile-friendly interactive maps*, phiên bản 1.9.4. https://leafletjs.com'],
  ['Django', '**Django Software Foundation**. *Django documentation, version 5.2 (GeoDjango)*. https://docs.djangoproject.com/en/5.2/'],
  ['Eastman', '**Eastman, J. R.** *TerrSet Geospatial Monitoring and Modeling System – Manual*. Clark Labs, Clark University, 2016.'],
  ['FAO', '**FAO (Food and Agriculture Organization of the United Nations)**. *Global Administrative Unit Layers (GAUL) 2015*. Google Earth Engine Data Catalog. https://developers.google.com/earth-engine/datasets/catalog/FAO_GAUL_2015_level1'],
  ['Gorelick', '**Gorelick, N., Hancher, M., Dixon, M., Ilyushchenko, S., Thau, D., Moore, R.** *Google Earth Engine: Planetary-scale geospatial analysis for everyone*. Remote Sensing of Environment, 202, tr. 18–27, 2017.'],
  ['Liu', '**Liu, L., Zhang, Y.** *Urban heat island analysis using the Landsat TM data and ASTER data: A case study in Hong Kong*. Remote Sensing, 3(7), tr. 1535–1552, 2011.'],
  ['McFeeters', '**McFeeters, S. K.** *The use of the Normalized Difference Water Index (NDWI) in the delineation of open water features*. International Journal of Remote Sensing, 17(7), tr. 1425–1432, 1996.'],
  ['Oke', '**Oke, T. R.** *The energetic basis of the urban heat island*. Quarterly Journal of the Royal Meteorological Society, 108(455), tr. 1–24, 1982.'],
  ['Pedregosa', '**Pedregosa, F. và cộng sự**. *Scikit-learn: Machine Learning in Python*. Journal of Machine Learning Research, 12, tr. 2825–2830, 2011.'],
  ['PostGIS', '**PostGIS Project Steering Committee**. *PostGIS 3 Documentation*. https://postgis.net/documentation/'],
  ['Rouse', '**Rouse, J. W., Haas, R. H., Schell, J. A., Deering, D. W.** *Monitoring vegetation systems in the Great Plains with ERTS*. Third Earth Resources Technology Satellite-1 Symposium, NASA SP-351, tr. 309–317, 1974.'],
  ['Sandholt', '**Sandholt, I., Rasmussen, K., Andersen, J.** *A simple interpretation of the surface temperature/vegetation index space for assessment of surface moisture status*. Remote Sensing of Environment, 79(2–3), tr. 213–224, 2002.'],
  ['USGS', '**U.S. Geological Survey (USGS)**. *Landsat 8-9 Collection 2 Level 2 Science Product Guide (LSDS-1619)*. https://www.usgs.gov/landsat-missions/landsat-collection-2-level-2-science-products'],
  ['Weng', '**Weng, Q., Lu, D., Schubring, J.** *Estimation of land surface temperature–vegetation abundance relationship for urban heat island studies*. Remote Sensing of Environment, 89(4), tr. 467–483, 2004.'],
  ['Zanaga', '**Zanaga, D. và cộng sự**. *ESA WorldCover 10 m 2020 v100* và *ESA WorldCover 10 m 2021 v200*. Zenodo, 2021 và 2022. https://doi.org/10.5281/zenodo.5571936; https://doi.org/10.5281/zenodo.7254221'],
  ['Zha', '**Zha, Y., Gao, J., Ni, S.** *Use of normalized difference built-up index in automatically mapping urban areas from TM imagery*. International Journal of Remote Sensing, 24(3), tr. 583–594, 2003.'],
];
const ALL = [...REFS_VI, ...REFS_EN];
const NUM = Object.fromEntries(ALL.map(([k], i) => [k, i + 1]));
const R = (...keys) => '[' + keys.map(k => { if (!NUM[k]) throw new Error('thiếu TLTK ' + k); return NUM[k]; }).join(', ') + ']';

function ketLuan(S) {
  return [
    H1('KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN'),
    H2('1. Đánh giá kết quả so với mục tiêu'),
    P('Đề tài đã hoàn thành cả năm mục tiêu đề ra ở phần Mở đầu:', { keepNext: true }),
    ...numbered([
      `Xây dựng được quy trình tự động trên Google Earth Engine tính LST, NDVI, NDBI, NDWI, UTFVI và TVDI cho 7 năm mùa khô 2020–2026, kèm đánh giá chất lượng dữ liệu từng điểm ảnh.`,
      `Đánh giá được phân bố nhiệt theo 38 quận/huyện và lưới 1 km: quận nội thành và đô thị công nghiệp nóng nhất, cao hơn huyện Cần Giờ khoảng 12°C; khoảng ${S.utfvi.nghiemTrong} diện tích năm 2026 ở mức UTFVI “Nghiêm trọng”; khoảng ${S.tvdiDry2026} diện tích ở mức khô hoặc rất khô theo TVDI.`,
      `Lượng hoá được quan hệ: LST tương quan dương mạnh với NDBI (r = ${S.rNdbi}) và âm yếu với NDVI (r = ${S.rNdvi}) ở mọi năm – bê tông hoá là yếu tố gắn chặt nhất với đảo nhiệt.`,
      `Mô phỏng được xu hướng: mô hình tuyến tính được chọn qua kiểm định ngược (sai số ${S.btLin}°C so với ${S.btPoly}°C), dự báo LST năm 2030 khoảng ${S.lst2030}°C; tỉ lệ đô thị hoá mô phỏng ${S.urb2030}% năm 2030.`,
      `Xây dựng được ứng dụng WebGIS hoàn chỉnh (12 bảng PostGIS, 17 API, 2 trang giao diện), vượt qua ${S.testPass} ca kiểm thử tích hợp.`,
    ]),
    H2('2. Kiến thức lý thuyết đã củng cố'),
    bullet('Viễn thám nhiệt: sản phẩm Landsat Collection 2 Level 2, băng chất lượng QA_PIXEL/ST_QA, ý nghĩa và giới hạn của LST.'),
    bullet('Các chỉ số phổ NDVI, NDBI, NDWI và chỉ số dẫn xuất UTFVI, TVDI; không gian LST–NDVI.'),
    bullet('Thống kê và mô hình hoá: tương quan, hồi quy, hiện tượng quá khớp và vai trò của kiểm định ngược; chuỗi Markov.'),
    bullet('Phân tích thiết kế hệ thống thông tin: use case, đặc tả, sơ đồ tuần tự, hoạt động, ERD; thiết kế REST API.'),
    H2('3. Kỹ năng thực hành'),
    bullet('Lập trình Python với Google Earth Engine; xử lý giới hạn bộ nhớ của GEE (tileScale, chia vùng).'),
    bullet('Thiết kế và truy vấn CSDL không gian PostgreSQL/PostGIS; lập trình Django, GeoDjango, Django REST Framework.'),
    bullet('Xây dựng giao diện bản đồ tương tác với Leaflet, biểu đồ với Chart.js; thiết kế đáp ứng nhiều kích thước màn hình.'),
    bullet('Viết kiểm thử tích hợp tự động và kiểm thử giao diện bằng trình duyệt tự động.'),
    H2('4. Kinh nghiệm thực tiễn'),
    bullet('Luôn kiểm tra giá trị cực trị của dữ liệu: điểm 67°C bất thường đã giúp phát hiện bộ lọc mây chưa đủ chặt.'),
    bullet('Không chọn mô hình chỉ dựa trên R² của dữ liệu huấn luyện; cần kiểm định trên dữ liệu chưa dùng để huấn luyện.'),
    bullet('Tách khối xử lý dữ liệu khỏi ứng dụng web qua tệp kết quả giúp web chạy ổn định, độc lập với GEE và dễ cập nhật.'),
    bullet('Trình bày công khai hạn chế của dữ liệu (số ảnh hợp lệ, ranh giới cũ) giúp người dùng đọc kết quả đúng.'),
    H2('5. Những vấn đề chưa giải quyết'),
    bullet('Mỗi năm chỉ có một ảnh ghép mùa khô; số ảnh hợp lệ không đồng đều (2021, 2025, 2026 chỉ 39–50% điểm mẫu có từ 3 ảnh trở lên); chưa có dữ liệu theo tháng hoặc mùa mưa.'),
    bullet('Chuỗi 7 năm quá ngắn cho dự báo (R² tuyến tính thấp); mô hình Markov dùng hai phiên bản WorldCover khác thuật toán và chưa mô phỏng vị trí không gian.'),
    bullet('Ranh giới quận/huyện FAO GAUL 2015 đã cũ so với địa giới hiện hành; cấp huyện đã bãi bỏ từ 01/07/2025.'),
    bullet('LST chưa được đối chiếu với nhiệt độ không khí đo tại trạm; TVDI chưa được đối chiếu với độ ẩm đất thực đo.'),
    bullet('Ứng dụng mới chạy trên máy cá nhân, chưa triển khai công khai và chưa tự động cập nhật dữ liệu.'),
    H2('6. Kết luận và đề nghị'),
    P('Đề tài cho thấy có thể dùng dữ liệu vệ tinh mở và nền tảng điện toán đám mây để theo dõi đảo nhiệt đô thị cho một vùng đô thị lớn với chi phí thấp, và đưa kết quả đến người dùng qua một ứng dụng WebGIS dễ dùng. Kết quả gợi ý các khu vực nên ưu tiên tăng cây xanh, mặt nước là các quận nội thành mật độ cao (Tân Phú, Tân Bình, Quận 10, Quận 11) và các đô thị công nghiệp Dĩ An, Thuận An – nơi vừa nóng nhất vừa khô hạn nhất. Đề nghị các nghiên cứu sau kết hợp dữ liệu trạm khí tượng để hiệu chỉnh và kiểm chứng kết quả.'),
    H2('7. Hướng phát triển'),
    bullet('Bổ sung ảnh mùa mưa và dữ liệu theo tháng (kết hợp Sentinel-2, MODIS) để tăng số quan trắc; đánh giá độ nhạy theo ngưỡng che mây.'),
    bullet('Mở rộng chuỗi Markov thành CA-Markov để mô phỏng bản đồ đô thị hoá năm 2030; dùng dữ liệu lớp phủ cùng một phiên bản.'),
    bullet('Cập nhật ranh giới theo FAO GAUL 2025 hoặc địa giới hành chính sau sáp nhập; đối chiếu LST với trạm khí tượng.'),
    bullet('Triển khai ứng dụng lên máy chủ công khai (Docker, HTTPS) và tự động chạy lại notebook, nạp dữ liệu theo lịch.'),
  ];
}

function phuLuc(S) {
  setChap('PL');
  return [
    H1('PHỤ LỤC'),
    H2('Phụ lục 1. Hướng dẫn cài đặt và sử dụng'),
    H3('PL1.1. Yêu cầu phần mềm'),
    bullet('Python 3.11 trở lên; PostgreSQL 18 có phần mở rộng PostGIS 3.6; thư viện GDAL (cài qua conda hoặc OSGeo4W trên Windows).'),
    bullet('Để chạy lại phân tích: tài khoản Google Earth Engine và môi trường Python có earthengine-api, geemap, pandas, scikit-learn.'),
    H3('PL1.2. Cài đặt cơ sở dữ liệu'),
    ...numbered([
      'Mở pgAdmin 4, tạo người dùng `uhi_user` và cơ sở dữ liệu `uhi_webgis` thuộc người dùng đó.',
      'Mở Query Tool của `uhi_webgis`, chạy `CREATE EXTENSION postgis;`.',
    ]),
    H3('PL1.3. Chạy ứng dụng'),
    P('Mở PowerShell trong thư mục dự án và chạy lần lượt:', { keepNext: true }),
    ...code(`cd "D:\\Do An Chuyen Nganh\\uhi_webgis_django"
.\\venv\\Scripts\\Activate.ps1
python manage.py migrate          # tạo 12 bảng
python manage.py load_uhi_data    # nạp dữ liệu từ thư mục dashboard\\data
python manage.py runserver        # chạy máy chủ tại http://127.0.0.1:8000/`),
    P('Mở trình duyệt tại `http://127.0.0.1:8000/` (trang tổng quan) hoặc `http://127.0.0.1:8000/ban-do/` (trang bản đồ). Để kiểm thử, mở cửa sổ PowerShell thứ hai và chạy `python kiem_thu\\kiem_thu_api.py`.', { before: 120 }),
    H3('PL1.4. Cập nhật dữ liệu mới'),
    ...numbered([
      'Mở notebook `UHI_TPHCM_2020_2026.ipynb`, chạy toàn bộ (Run All). Các tệp kết quả được ghi cạnh notebook và trong thư mục `maps`.',
      'Chép các tệp CSV, GeoJSON, JSON vào `dashboard\\data`; chép ảnh PNG trong `maps` vào `dashboard\\static\\dashboard\\maps`.',
      'Chạy lại `python manage.py load_uhi_data`, rồi tải lại trang web (F5).',
    ]),
    H3('PL1.5. Sử dụng trang tổng quan'),
    bullet('Chọn năm bằng các nút năm ở đầu trang, phím ← →, bấm một điểm trên biểu đồ xu hướng hoặc một dòng trong bảng số liệu; toàn bộ trang cập nhật theo năm đó.'),
    bullet('Khối “So sánh hai năm”: chọn Năm A và Năm B để xem chênh lệch các chỉ số trung bình.'),
    bullet('Bản đồ ảnh: chọn lớp LST, UTFVI, NDVI, NDBI, NDWI, TVDI; đổi nền Sáng/Tối/Vệ tinh; kéo thanh “Độ mờ”; rê chuột lên quận/huyện để xem giá trị. Liên kết “Xem từng ô 1 km” mở trang bản đồ đúng năm và lớp đang xem.'),
    H3('PL1.6. Sử dụng trang bản đồ'),
    bullet('**Chỉ số:** chọn một trong 6 nút. **Khu vực:** chọn toàn vùng, tỉnh cũ hoặc quận/huyện (hoặc bấm tên trong bảng xếp hạng). **Năm quan sát:** chọn năm hoặc bấm “Xem diễn biến” để tự chạy; ô “So sánh với” bật chế độ chênh lệch hai năm. **Hiển thị → Tuỳ chỉnh:** ẩn ô bị mây che, hiện điểm đo mẫu, cách tô màu, nền bản đồ.'),
    bullet('Rê chuột lên bản đồ để xem nhanh số liệu ô 1 km; bấm một vị trí hoặc nhập tọa độ “vĩ độ, kinh độ” (ví dụ 10.776, 106.700) để xem chi tiết và điểm mẫu gần nhất. Nút ⛶ phóng bản đồ toàn màn hình.'),
    bullet('Các tab: Diễn biến theo năm, Dự báo, Kiểm tra dự báo, Cách đọc & hạn chế. Nút “Tải số liệu (CSV)” tải các ô đang hiển thị.'),

    H2('Phụ lục 2. Một số đoạn mã nguồn chính'),
    H3('PL2.1. Che mây và pixel kém chất lượng (notebook mục 3)'),
    ...code(`ST_QA_MAX_K = 5.0
def mask_l8sr(image):
    qa = image.select('QA_PIXEL')
    bad_bits = (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4)
    qa_ok = qa.bitwiseAnd(bad_bits).eq(0)
    st_ok = image.select('ST_QA').multiply(0.01).lte(ST_QA_MAX_K)
    return image.updateMask(qa_ok.And(st_ok))`),
    H3('PL2.2. Hồi quy cạnh khô / cạnh ướt và tính TVDI (notebook mục 9e)'),
    ...code(`def tvdi_edges(img):
    ndvi = img.select('NDVI')
    nhom = ndvi.multiply(100).floor().int().rename('bin')
    reducer = (ee.Reducer.percentile([2, 98]).combine(ee.Reducer.count(), sharedInputs=True)
               .group(groupField=1, groupName='bin'))
    groups = (img.select('LST').addBands(nhom).updateMask(ndvi.gte(0.1).And(ndvi.lt(0.8)))
              .reduceRegion(reducer=reducer, geometry=aoi_geom, scale=100, maxPixels=1e10,
                            tileScale=4).getInfo()['groups'])
    g = [r for r in groups if r.get('count', 0) >= 100]
    x = np.array([(r['bin'] + 0.5) / 100 for r in g])
    b1, a1 = np.polyfit(x, [r['p98'] for r in g], 1)      # cạnh khô
    b2, a2 = np.polyfit(x, [r['p2'] for r in g], 1)       # cạnh ướt
    return a1, b1, a2, b2

def tvdi_image(img, a1, b1, a2, b2):
    ndvi, lst = img.select('NDVI'), img.select('LST')
    lst_max = ndvi.multiply(b1).add(a1); lst_min = ndvi.multiply(b2).add(a2)
    return (lst.subtract(lst_min).divide(lst_max.subtract(lst_min))
            .clamp(0, 1).updateMask(ndvi.gte(0)).rename('TVDI'))`),
    H3('PL2.3. API tìm điểm mẫu gần nhất bằng PostGIS (dashboard/views.py)'),
    ...code(`@api_view(["GET"])
def api_heat_point_nearest(request):
    try:
        lat = float(request.GET["lat"])
        lon = float(request.GET["lon"])
    except (KeyError, ValueError):
        return Response({"detail": "Cần tham số lat và lon hợp lệ."}, status=400)
    year = _year(request)

    target = Point(lon, lat, srid=4326)
    p = (HeatSamplePoint.objects.filter(year=year)
         .annotate(dist=Distance("location", target))    # hàm khoảng cách của PostGIS
         .order_by("dist").first())
    if not p:
        return Response({"detail": f"Không có điểm mẫu cho năm {year}."}, status=404)
    ...`),

    H2('Phụ lục 3. Truy vấn SQL mẫu trên CSDL'),
    P('Tệp `database/truy_van_mau.sql` gồm 18 truy vấn, mỗi truy vấn ứng với một chức năng của WebGIS (kiểm tra phiên bản PostGIS, đếm dòng, KNN, ST_Within, ST_Contains, ST_Union, ST_Area, thống kê theo năm và quận/huyện, TVDI…). Dưới đây là hai truy vấn tiêu biểu và kết quả chạy thật trên CSDL.'),
    H3('PL3.1. Ô lưới vừa nóng vừa khô năm 2026, theo quận/huyện'),
    ...code(`SELECT d.name_vi, COUNT(*) AS so_o_nong_kho,
       ROUND(AVG(g.lst)::numeric, 1) AS lst_tb, ROUND(AVG(g.tvdi)::numeric, 2) AS tvdi_tb
FROM dashboard_gridcell g JOIN dashboard_district d ON d.id = g.district_id
WHERE g.year = 2026 AND g.lst >= 40 AND g.tvdi >= 0.8
GROUP BY d.name_vi ORDER BY so_o_nong_kho DESC LIMIT 8;`),
    ...tbl('Kết quả truy vấn ô lưới nóng (LST ≥ 40°C) và khô (TVDI ≥ 0,8) năm 2026', ['Quận/huyện', 'Số ô 1 km', 'LST TB (°C)', 'TVDI TB'],
      S.q18.map(r => [r[0], String(r[1]), vn(r[2], 1), vn(r[3], 2)]), [3.4, 2.2, 2.2, 2.2], { align: ['l', 'r', 'r', 'r'], source: 'Chạy trên CSDL uhi_webgis ngày 18/11/2026.' }),
    H3('PL3.2. Điểm mẫu nằm trong một số quận/huyện (ST_Contains)'),
    ...code(`SELECT d.name_vi, COUNT(p.id) AS so_diem_mau, ROUND(AVG(p.lst)::numeric, 2) AS lst_tb
FROM dashboard_district d
LEFT JOIN dashboard_heatsamplepoint p ON p.year = 2026 AND ST_Contains(d.boundary, p.location)
WHERE d.name_vi IN ('Quận 1', 'Quận 3', 'Bình Thạnh', 'Cần Giờ')
GROUP BY d.name_vi;`),
    ...tbl('Kết quả truy vấn điểm mẫu theo quận/huyện năm 2026', ['Quận/huyện', 'Số điểm mẫu', 'LST TB (°C)'],
      S.q14.map(r => [r[0], String(r[1]), vn(r[2], 2)]), [4, 3, 3], { align: ['l', 'r', 'r'], source: 'Chạy trên CSDL uhi_webgis ngày 18/11/2026.' }),
    P('Các quận nội thành nhỏ chỉ có vài điểm mẫu (mẫu ngẫu nhiên 2.000 điểm trên toàn vùng), vì vậy thống kê theo quận/huyện của WebGIS dùng giá trị trung bình toàn bộ điểm ảnh (reduceRegions) thay vì điểm mẫu.'),
    H2('Phụ lục 4. Số liệu chi tiết'),
    H3('PL4.1. Chỉ số trung bình của 38 quận/huyện năm 2026'),
    P('Bảng dưới đây là trung bình toàn bộ điểm ảnh 100 m trong từng quận/huyện (reduceRegions, notebook mục 9d và 9e), sắp xếp theo tỉnh cũ và LST giảm dần. Tên đơn vị theo FAO GAUL 2015.'),
    ...tbl('Chỉ số trung bình theo quận/huyện năm 2026', ['Quận/huyện', 'Tỉnh cũ', 'LST (°C)', 'NDVI', 'NDBI', 'NDWI', 'TVDI'],
      (() => { const PV = { 'Ho Chi Minh City': 'TP.HCM cũ', 'Binh Duong': 'Bình Dương cũ', 'Ba Ria-Vung Tau': 'Bà Rịa – Vũng Tàu cũ' }, ord = Object.keys(PV);
        return [...S.dist2026].sort((a, b) => ord.indexOf(a.province) - ord.indexOf(b.province) || b.lst - a.lst)
          .map(x => [x.name_vi, PV[x.province], vn(x.lst), vn(x.ndvi, 3), vn(x.ndbi, 3), vn(x.ndwi, 3), vn(x.tvdi, 3)]); })(),
      [2.2, 2.4, 1.2, 1.05, 1.05, 1.05, 1.05], { align: ['l', 'l', 'r', 'r', 'r', 'r', 'r'], size: 22, source: 'Kết quả notebook UHI_TPHCM_2020_2026.ipynb, lấy từ API /api/map/district-stats/?year=2026.' }),
    P('Lưu ý: NDBI của Côn Đảo cao bất thường (khoảng 0,68) dù ít công trình xây dựng, nhiều khả năng do điểm ảnh ven biển và đá ven bờ; không dùng giá trị này để đánh giá mức bê tông hoá.'),
    H3('PL4.2. Bản đồ nhiệt độ bề mặt các năm 2020–2026'),
    P('Hình PL.1 trình bày ảnh LST của 7 năm với cùng một thang màu 25–45°C để so sánh trực quan giữa các năm (không gồm Côn Đảo do nằm cách bờ khoảng 180 km). Vùng trống trong ranh giới là nơi bị mây che ở mọi ảnh của năm đó. Năm 2025 có màu lạnh hơn rõ rệt ở phía bắc, phù hợp với LST trung bình thấp nhất và tỉ lệ điểm ít ảnh hợp lệ cao của năm này (Bảng 3.2).'),
    ...fig('k_lst_7nam.png', 'Nhiệt độ bề mặt mùa khô các năm 2020–2026 (thang màu cố định 25–45°C)', 'Ảnh xuất từ Google Earth Engine, notebook mục 7b (sinh viên thực hiện).'),
  ];
}

function taiLieu() {
  const item = ([k, t]) => new Paragraph({ children: runs(`[${NUM[k]}] ${t}`), alignment: AlignmentType.JUSTIFIED,
    indent: { left: 567, hanging: 567 }, spacing: { ...LINE15, after: 80 } });
  return [
    H1('TÀI LIỆU THAM KHẢO'),
    H3('Tiếng Việt'), ...REFS_VI.map(item),
    H3('Tiếng Anh'), ...REFS_EN.map(item),
  ];
}

module.exports = { ketLuan, phuLuc, taiLieu, R, NUM };
