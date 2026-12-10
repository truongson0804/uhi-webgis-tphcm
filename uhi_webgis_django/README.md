# Đồ án: WebGIS Đảo nhiệt đô thị TP.HCM 2020–2026

## Bối cảnh
Đồ án chuyên ngành Tin học Môi trường của sinh viên (MSSV 1250080162, khóa 2023–2027).
Phân tích đảo nhiệt đô thị (UHI) TP.HCM giai đoạn 2020–2026, xây dựng thành web app thật
bằng Django + PostgreSQL/PostGIS + Leaflet.js + Chart.js (không phải trang tĩnh HTML giả lập).

**Nguyên tắc xuyên suốt của đồ án: KHÔNG bịa số liệu.** Mọi chỉ số, ranh giới, biểu đồ
hiển thị trên web đều phải là dữ liệu thật lấy từ notebook phân tích (Google Earth Engine),
không suy diễn hay tô vẽ thêm cho đẹp. Khi không có dữ liệu thật cho một phần nào đó, phải
nói rõ trong UI thay vì giả vờ có.

## Kiến trúc
- Backend: Django 5 + Django REST Framework
- Database: PostgreSQL + PostGIS (ranh giới vùng nghiên cứu lưu dạng `PolygonField` thật,
  không phải hình chữ nhật bbox gần đúng)
- Frontend: `dashboard/templates/dashboard/index.html` — HTML/CSS thuần + Leaflet.js (bản đồ)
  + Chart.js (biểu đồ), gọi dữ liệu qua REST API, không hard-code số liệu trong JS
- Nguồn dữ liệu gốc: notebook `UHI_TPHCM_2020_2026.ipynb` (Google Earth Engine) +
  `bang_tong_hop_UHI_TPHCM_2020_2026.csv`

## Các quyết định/thay đổi quan trọng đã làm

1. **Ranh giới vùng nghiên cứu là hình học thật**, không phải bbox xấp xỉ — gộp
   (dissolve) ranh giới cấp tỉnh thật của TP.HCM cũ + Bình Dương cũ + Bà Rịa-Vũng Tàu cũ,
   lấy từ geoBoundaries (open data, cùng nguồn FAO GAUL mà notebook GEE dùng). File:
   `dashboard/data/region_boundary_real.geojson`.

2. **Vùng tính toán (đã kiểm tra lại 02/11/2026)**: notebook mục 2 lấy AOI = 3 tỉnh cũ (TP.HCM,
   Bình Dương, Bà Rịa-Vũng Tàu) từ `FAO/GAUL/2015/level1`, nên mọi chỉ số LST/NDVI/NDBI/NDWI, UTFVI,
   lưới 1 km và điểm mẫu đều tính trên cả 3 tỉnh (gồm Côn Đảo). Cảnh báo cũ "chỉ tính trên TP.HCM
   cũ" là của một phiên bản notebook trước và đã được bỏ. Ranh giới hiển thị ở trang tổng quan
   (geoBoundaries, ~6.161 km²) hơi khác ranh giới GAUL dùng để tính (~6.650 km², gồm Côn Đảo và
   phần ven biển); báo cáo nên ghi số liệu là tính trên ranh giới GAUL.

3. **Heatmap thật mới nhất**: xuất 1.984 điểm mẫu thật (tọa độ + LST/NDVI/NDBI) từ
   `ee.Image.sample(..., geometries=True)` trong notebook (cell mục 9, năm 2026) →
   `dashboard/data/lst_points_2026.geojson` → API `GET /api/heat-points/` → render bằng
   Leaflet.heat (`dashboard/static/dashboard/vendor/leaflet-heat.js`, cài qua `npm pack
   leaflet.heat`). Toggle "Heatmap điểm thật (2026)" trong Layer Management — CHỈ hoạt động
   với năm 2026 vì chỉ năm đó có dữ liệu điểm thật; tự khóa/tắt khi chọn năm khác. Thang màu
   heatmap cố định max=45°C để khớp đúng legend (99% điểm nằm trong 25–45°C).

4. Trước heatmap điểm, có lớp tô 1 màu cho cả vùng ranh giới theo giá trị LST trung bình
   thật của năm đang chọn (hàm `lstToColor()` nội suy theo đúng thang màu legend) — đây là
   fallback trung thực khi chưa có dữ liệu điểm, KHÔNG suy diễn loang màu giả.

5. **Hệ số tương quan Pearson theo từng năm** (LST~NDBI, LST~NDVI): ban đầu notebook chỉ
   tính r cho năm 2026; đã thêm cell sau mục 9 lặp qua `yearly_images` (2020–2026), cùng
   cách lấy mẫu (2.000 điểm, scale=100, seed=42) → `dashboard/data/tuong_quan_theo_nam.csv`
   → trường `r_lst_ndbi` / `r_lst_ndvi` / `corr_n_points` của `YearlyMetric` (nạp bằng
   `load_uhi_data`) → trả qua `/api/yearly-metrics/`. Ô KPI r đổi theo năm đang chọn; năm
   nào chưa có r (null) thì hiển thị "Chưa tính", không suy diễn.

6. **(18/10/2026: đã chuyển sang trang `/ban-do/`, mục 03 trang tổng quan chỉ còn tóm tắt + nút mở trang bản đồ; tìm tọa độ, lớp điểm mẫu, điểm nóng nhất kèm `n_obs` nằm ở `/ban-do/`)** Trước đây: mục 03 là dashboard GIS (bố cục: Layer Management | bản đồ | cột Phân tích & Thống kê).
   1.984 điểm mẫu năm 2026 lưu trong PostGIS (model `HeatSamplePoint`, `PointField`), nạp bằng
   `load_uhi_data` từ `dashboard/data/lst_points_2026.geojson`. API:
   `GET /api/heat-points/?year=` (điểm + thống kê max/P95/số điểm ≥40°C tính từ chính các điểm) và
   `GET /api/heat-points/nearest/?lat=&lon=&year=` (điểm mẫu gần nhất bằng truy vấn khoảng cách
   PostGIS, không nội suy; kèm UTFVI = (LST − LST_TB năm)/LST_TB năm theo ngưỡng Bước 8).
   Lớp: heatmap LST (Leaflet.heat, bán kính ≈1,6 km theo mặt đất để vệt không chồng lên nhau),
   điểm mẫu tô theo LST/NDVI/NDBI, ranh giới. Tìm theo tọa độ, thanh trạng thái tọa độ con trỏ,
   thước tỉ lệ. Năm chưa có điểm mẫu thì khoá lớp điểm và quay về tô 1 màu theo LST trung bình.
   KHÔNG đưa vào các phần của mẫu tham khảo không có dữ liệu thật (NO2, lượng mưa, R²/RMSE mô hình,
   "feature importance", tên/xếp hạng quận, mùa khô/mưa, "live GPS").

7. **Che mây chặt hơn & chạy lại notebook (04/10/2026)**: phát hiện điểm LST 67°C trên vườn cây
   (NDVI 0,52) ở Châu Đức — không hợp lý vật lý. `mask_l8sr` (cell 7) nay che thêm QA_PIXEL bit 0/1/2
   (fill, viền mây, mây ti) và pixel có `ST_QA` > 5 K; composite có thêm band `n_obs` (số ảnh hợp lệ).
   Chạy lại toàn bộ → mọi số liệu thay đổi nhẹ (LST 2025: 31,36 → 33,53°C; r 2026: 0,63 → 0,72).
   Điểm 67°C cũ bị che hoàn toàn. Xuất điểm mẫu cho cả 7 năm (`lst_points_<năm>.geojson`, mục 9b)
   và `utfvi_2026.csv` (loader đọc CSV, không chép tay). Còn 2 pixel nóng 61–68°C lặp lại mọi năm:
   (10,4588; 107,0654) sát tổ hợp công nghiệp lớn ven biển Long Sơn, và (10,8233; 106,7642) khuôn
   viên trường học ở Thủ Đức — chưa kiểm chứng được nguyên nhân, nhiều giá trị chỉ có 1–2 ảnh hợp lệ.
   Web hiển thị `n_obs` và cảnh báo "ít quan trắc" khi `n_obs` ≤ 2. Dữ liệu cũ lưu ở `_backup/`.

8. **Trang Bản đồ tương tác riêng `/ban-do/`** (`dashboard/templates/dashboard/map.html`): sidebar bộ lọc
   (lớp LST/UTFVI/NDVI/NDBI/NDWI, khu vực toàn vùng/tỉnh cũ/quận-huyện, năm 2020–2026, lọc ô ≥ 50% dữ
   liệu, thang màu tự động/cố định), bản đồ lưới ô 1 km, KPI, xếp hạng quận/huyện, tab Biểu đồ lịch sử /
   Dự báo / Kiểm định 2026 / Giới thiệu và hạn chế, xuất CSV. Dữ liệu từ notebook:
   - mục **9d**: lưới 1 km (`reduceResolution` mean pixel 30 m, kèm `coverage`) → `lst_grid_1km_<năm>.geojson`
     → model `GridCell`; quận/huyện FAO GAUL 2015 cấp 2 → `ranh_gioi_quan_huyen_gaul2015.geojson` (model
     `District`) + `thong_ke_quan_huyen.csv` (`reduceRegions`, model `DistrictYearStat`).
   - mục **11b**: `du_bao_lst.csv` (model `LSTForecast`) và `kiem_dinh_2026.csv` — huấn luyện 2020–2025,
     dự báo 2026, so với quan trắc (model `ForecastBacktest`).
   API: `/api/map/grid/`, `/api/map/districts/`, `/api/map/district-stats/`, `/api/map/history/`,
   `/api/map/forecast/`. Thời gian theo **năm** (ảnh ghép mùa khô 01–03), KHÔNG có dữ liệu theo tháng.

9. **Ảnh bản đồ LST cho cả 7 năm** (notebook mục 7b): `getThumbURL` từ Earth Engine, cùng thang màu `lst_vis` 25–45°C của mục 7, khung đất liền (không gồm Côn Đảo) → `dashboard/static/dashboard/maps/lst_<năm>.png`. Thay ảnh chụp tay geemap năm 2026 cũ (lưu ở `_backup/static_cu/`).

10. Nhiều cải tiến UI khác: so sánh 2 năm bất kỳ, basemap Dark/Vệ tinh/Ẩn, nút fullscreen,
   thanh điều hướng nhanh (side-nav), popup/tooltip ranh giới, fix bug z-index panel bị che,
   fix white-flash khi tile load.

11. **Chỉ số khô hạn TVDI** (notebook mục 9e, 18/11/2026): TVDI = (LST − LSTmin) / (LSTmax − LSTmin) theo
   Sandholt và cộng sự (2002); cạnh khô/ướt hồi quy tuyến tính theo NDVI từ chính ảnh ghép mùa khô mỗi năm
   (phân vị 98%/2% của LST trong từng khoảng NDVI 0,01, NDVI 0,1–0,8, ≥ 100 pixel 100 m), giới hạn [0, 1],
   bỏ mặt nước (NDVI < 0); 5 mức theo ngưỡng 0,2/0,4/0,6/0,8. File: `tvdi_theo_nam.csv` (YearlyMetric.avg_tvdi +
   hệ số cạnh khô/ướt), `tvdi_phan_cap.csv` (model `TVDIZone`), `tvdi_quan_huyen.csv` (DistrictYearStat.tvdi),
   `tvdi_grid_1km_<năm>.json` (GridCell.tvdi, ghép theo tọa độ tâm ô cùng lưới UTM của mục 9d),
   `maps/tvdi_<năm>.png`. API: `/api/tvdi-zones/`, thêm trường tvdi vào grid/district-stats/history.
   TVDI không dự báo (cạnh khô/ướt khác nhau mỗi năm → giá trị tương đối trong năm).
12. **Trang “Dữ liệu 2026” (`/du-lieu-2026/`, 19/11/2026)** theo góp ý GVHD: phân tích chính là **2020–2025**,
   năm 2026 là dữ liệu bổ sung.
   - **Tác động của 2026** (`/api/2026/tac-dong/`, `views_2026.py`): với mỗi chỉ số (LST, NDVI, NDBI, NDWI, TVDI,
     r) và diện tích theo mức (UTFVI, TVDI) so sánh trung bình, xu hướng (hệ số góc OLS/năm), dự báo 2030 tuyến
     tính khi học 2020–2025 và 2020–2026, kiểm định ngược 2026; xếp hạng quận/huyện nóng nhất hai giai đoạn và
     mức lệch 2026. Tính trực tiếp từ CSDL (khớp notebook: dự báo 2030 học 2020–2026 = 33,82°C, đoán 2026 = 34,87°C).
   - **Cập nhật thực tế theo ngày** (`dashboard/cap_nhat.py`, model `DailyObservation` + `UpdateLog`, migration 0011):
     hỏi GEE các cảnh Landsat 8/9 C2 L2, xử lý **giống notebook mục 3**, mosaic các cảnh cùng ngày, tính trung bình
     pixel 100 m cho toàn vùng và từng tỉnh cũ + % diện tích có dữ liệu. Ngày < `NGUONG_DU_LIEU_PCT` (30%) bị đánh
     dấu “mây nhiều”. Mốc so sánh = TB cùng tháng 2020–2025 (các ngày đủ dữ liệu). Mỗi lần lấy lại 30 ngày gần nhất
     (USGS đưa ảnh lên trễ).
   - Ba cách chạy: nút **“Cập nhật ngay”** (`POST /api/2026/cap-nhat/`, chạy nền, theo dõi `/api/2026/trang-thai/`);
     **lịch tự động** khi `runserver` đang chạy (`CAP_NHAT_TU_DONG`, mỗi `CAP_NHAT_MOI_GIO` = 12 giờ, `apps.py`);
     **lệnh** `python manage.py cap_nhat_du_lieu [--tu YYYY-MM-DD --den YYYY-MM-DD]` — dùng với Task Scheduler qua
     `cap_nhat_hang_ngay.bat`. Cần `earthengine-api` trong venv và đã `earthengine authenticate` trên máy.
   - **Công tắc “Áp dữ liệu 2026”** trên thanh tiêu đề trang Tổng quan và Bản đồ: mặc định mọi trang chỉ trình bày
     **2020–2025**; bật thì thêm năm 2026. Lưu bằng cookie `ap2026=1` (hoặc `?ap2026=1`), máy chủ đọc qua
     `du_bao.nam_cuoi()` và lọc năm ở mọi API (yearly-metrics, history, utfvi/tvdi, grid range, data-quality...).
     Dự báo + kiểm định ngược tính lại theo giai đoạn đang xem (`du_bao.py`, OLS bậc 1 và bậc 2 — trùng notebook ở cả
     156 chuỗi khi học 2020–2026): mặc định học 2020–2025, dự báo 2026–2030, kiểm định năm 2025; khi áp 2026 kèm
     `chua_ap_2026` để hiện “trước → sau”. Kiểm thử: TC03/08/10/11 (mặc định), TC19 (áp 2026), TC20–21 (trang 2026).
13. **Dữ liệu theo tháng / theo ngày trên trang Bản đồ** (19/11/2026, theo góp ý GVHD): bước 3 có
   “Mùa khô | Theo tháng | Theo ngày”. Model `GridSnapshot` (migration 0012) lưu lưới 1 km của một tháng (trung vị
   các cảnh trong tháng) hoặc một ngày chụp (mosaic các cảnh cùng ngày), tính bằng `luoi_thoi_gian.py` đúng cách
   notebook mục 9d (reduceResolution 30 m → 1 km, UTM 48N, trùng tâm ô GridCell → có quận/huyện). Che mây theo
   pixel như mục 3 nhưng KHÔNG lọc cảnh CLOUD_COVER < 20% (mùa mưa sẽ không còn cảnh nào).
   API: `/api/map/grid/?year=&thang=` hoặc `?ngay=` (chưa có → 202, tính nền rồi trang tự tải lại),
   `/api/map/thoi-gian/?year=&thang=` (ngày có ảnh + % dữ liệu), `/api/map/theo-thang/?scope=` (TB các ô theo tháng).
   Tính sẵn mọi tháng: `python manage.py tinh_luoi_thang` (~90 giây/tháng). Khi bộ cập nhật thấy ngày chụp mới,
   lưới tháng đó bị xoá để tính lại. TVDI và điểm đo mẫu chỉ có cho mùa khô; dự báo vẫn theo năm. TC22–23.
14. **Phân quyền người dùng / quản trị viên** (20/11/2026, `dashboard/quyen.py`): người dùng (không đăng nhập) xem
   Tổng quan, Bản đồ, Dữ liệu 2026, dùng công tắc “Áp dữ liệu 2026” và chế độ tháng/ngày; chỉ **quản trị viên**
   (đăng nhập /admin/, is_staff) được cập nhật: `POST /api/2026/cap-nhat/` có `ChiQuanTri` (403 tiếng Việt), nút
   “Cập nhật ngay” chỉ hiện khi đăng nhập, trang chủ admin có nút “⟳ Cập nhật dữ liệu 2026”. Người dùng KHÔNG kích hoạt
   tính lưới trên GEE: tháng/ngày chưa có lưới → 404 “Quản trị viên chưa cập nhật dữ liệu …”; tháng đang cập nhật dở có
   `ghi_chu`; dải “Đang áp dữ liệu 2026” ghi “quản trị viên cập nhật đến ngày …”. Mỗi lần admin cập nhật, máy tính luôn
   lưới các ngày mới + tháng bị ảnh hưởng. Lịch tự động `CAP_NHAT_TU_DONG` mặc định tắt. Tính sẵn lưới mọi ngày đã có:
   `python manage.py tinh_luoi_ngay`. Kiểm thử TC24–25.
15. **Tài khoản người dùng** (20/11/2026, `views_tai_khoan.py`, templates `tai_khoan/`, migration 0014): `/dang-ky/`,
   `/dang-nhap/`, `/dang-xuat/` (POST), `/tai-khoan/` (trang cá nhân: email, khu vực quan tâm `UserProfile.khu_vuc`
   mở sẵn trên bản đồ, danh sách `SavedMap`, đổi mật khẩu `/tai-khoan/doi-mat-khau/`). Nút “★ Lưu” trên bản đồ gọi
   `POST /api/ban-do-da-luu/` (cần đăng nhập, tối đa 50/người), xoá `DELETE /api/ban-do-da-luu/<id>/` (chỉ của mình).
   Bản đồ đọc thêm `?area=`; `?ap2026=0/1` trên đường dẫn được ghi vào cookie. Khách chưa đăng nhập vẫn xem đầy đủ;
   tài khoản người dùng KHÔNG có quyền cập nhật dữ liệu (chỉ is_staff). Kiểm thử TC26.
   **Tách quản trị viên khỏi khu vực người dùng:** tài khoản is_staff bị từ chối ở /dang-nhap/ (phải đăng nhập /admin/),
   mở /tai-khoan/ thì chuyển về /admin/, không lưu bản đồ (403); thanh tiêu đề chỉ hiện “⚙ Quản trị dữ liệu” khi đang
   đăng nhập quản trị (người dùng thường không thấy).

## Môi trường local của người dùng (Windows)

- Đang set up chạy local lần đầu trên máy Windows (trước đó code được phát triển/test trong
  sandbox Linux, nay copy sang Windows chạy thật).
- Vướng mắc đã gặp và cách fix:
  - **GeoDjango cần GDAL** — Windows không tự cài qua pip được, phải cài qua OSGeo4W
    (https://trac.osgeo.org/osgeo4w/), chọn "Express Web-GIS Install". Sau khi cài, phải
    set biến `GDAL_LIBRARY_PATH` trong `settings.py` là **biến settings Django bình
    thường** (KHÔNG phải `os.environ[...]`) trỏ đúng tên file `gdalXXX.dll` thật tìm thấy
    trong thư mục `bin` của OSGeo4W (số phiên bản DLL thay đổi tùy lần cài, ví dụ
    `gdal313.dll`). `PROJ_LIB` và `PATH` thì set qua `os.environ` bình thường.
  - **PostgreSQL**: cần tạo user + database khớp với `DATABASES` trong `settings.py`
    (qua pgAdmin 4 hoặc psql) — superuser `postgres` + mật khẩu đặt lúc cài PostgreSQL,
    tạo database (ví dụ `uhi_webgis`) với owner phù hợp, rồi chạy `CREATE EXTENSION
    postgis;` trong Query Tool của đúng database đó trước khi `python manage.py migrate`.
  - Thư mục project: `D:\Do An Chuyen Nganh\uhi_webgis_django\` (25/10/2026 đã gỡ cấp lồng
    `uhi_webgis_django\uhi_webgis_django\` cũ; `venv` đã được tạo lại phần khởi động theo đường dẫn mới).

## Việc còn lại
- Các cell 7b, 8b, 9d, 9e, 11b, 11c, 12.4 được chạy bằng script (kết quả đã lưu ra file và nạp vào
  database) nên notebook chưa lưu output của chúng; chạy lại notebook nếu cần output để minh chứng.
- Khi sửa `settings.py`, PHẢI xem kỹ file hiện tại trước khi đề xuất đổi, tránh đè mất dòng
  import có sẵn (đã từng bị mất `from pathlib import Path` do paste đè).

## Quy tắc khi làm việc tiếp
- Giữ nguyên nguyên tắc KHÔNG bịa số liệu/tính năng giả ở mọi thay đổi sau này.
- Khi thêm tính năng mới cần dữ liệu không có sẵn, phải hỏi lại hoặc tìm dữ liệu thật
  (ví dụ cách đã làm với ranh giới geoBoundaries và heatmap điểm mẫu từ GEE), không tự
  chế số liệu để lấp chỗ trống.
- Người dùng không rành thuật ngữ kỹ thuật sâu — khi hướng dẫn thao tác, giải thích từng
  bước rõ ràng, cụ thể, kiểu "bấm vào đâu, gõ gì".

10. **Rà soát dữ liệu (02/11/2026)**: đối chiếu notebook → file → database → web.
   - Đô thị hoá: trước đây ghi cứng 3 số trong code và gắn nhãn sai năm 2026 là "quan trắc". Nay
     thêm notebook mục 12.4 xuất `do_thi_hoa_markov.csv` (2020–2021 quan trắc ESA WorldCover,
     2022–2030 mô phỏng Markov) và loader đọc file này.
   - Dự báo mục 11b chạy lại trên đúng bảng mục 5 (`bang_tong_hop`): "quan trắc 2026" thống nhất
     35,077°C ở mọi nơi; sai số kiểm định tuyến tính −0,21°C (trước ghi −0,22°C từ một lần chạy lệch).
   - Bỏ bảng UTFVI 2026 ghi cứng (số trước khi sửa che mây) khỏi loader; diện tích vùng tính bằng PostGIS.
