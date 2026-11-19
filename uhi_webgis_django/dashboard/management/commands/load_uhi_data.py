import csv
import json
from pathlib import Path

from django.contrib.gis.geos import GEOSGeometry, MultiPolygon, Point
from django.core.management.base import BaseCommand

from dashboard.models import (
    Region, YearlyMetric, UTFVIZone, UrbanizationForecast, HeatSamplePoint,
    District, DistrictYearStat, GridCell, LSTForecast, ForecastBacktest, ForecastSeries, TVDIZone,
)

CSV_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "bang_tong_hop_UHI_TPHCM_2020_2026.csv"
BOUNDARY_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "region_boundary_real.geojson"
# Hệ số tương quan Pearson LST~NDBI / LST~NDVI theo từng năm, xuất từ notebook
# (cell sau mục 9: lặp qua yearly_images, sample 2.000 điểm, scale=100, seed=42).
CORR_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "tuong_quan_theo_nam.csv"
# Điểm mẫu pixel thật theo năm (tọa độ + LST/NDVI/NDBI [+ n_obs]), xuất từ notebook mục 9b bằng
# ee.Image.sample(..., scale=100, numPixels=2000, seed=42, geometries=True).
# Nạp mọi file lst_points_<năm>.geojson có trong thư mục data.
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
# Diện tích từng mức UTFVI năm 2026, xuất từ notebook mục 8 (cột: year, order, class_name, area_km2).
# Ưu tiên utfvi_theo_nam.csv (notebook mục 8b, mọi năm 2020–2026, kèm dòng "Không có dữ liệu");
# nếu chưa có thì dùng utfvi_2026.csv (mục 8, chỉ năm 2026).
UTFVI_CSV_PATH = DATA_DIR / "utfvi_theo_nam.csv"
if not UTFVI_CSV_PATH.exists():
    UTFVI_CSV_PATH = DATA_DIR / "utfvi_2026.csv"
UTFVI_COLORS = {
    "Không UHI": "#0E9488", "Yếu": "#EAB308", "Trung bình": "#EA9C08",
    "Mạnh": "#C77B12", "Rất mạnh": "#C2410C", "Nghiêm trọng": "#9F1C2E",
    "Không có dữ liệu": "#4E5A78",
}

# ---- Dữ liệu cho trang Bản đồ (notebook mục 9d và 11b) ----
DISTRICTS_PATH = DATA_DIR / "ranh_gioi_quan_huyen_gaul2015.geojson"
DISTRICT_STATS_PATH = DATA_DIR / "thong_ke_quan_huyen.csv"
FORECAST_PATH = DATA_DIR / "du_bao_lst.csv"
BACKTEST_PATH = DATA_DIR / "kiem_dinh_2026.csv"
# Dự báo mọi chỉ số, toàn vùng + từng quận/huyện (notebook mục 11c)
SERIES_PATH = DATA_DIR / "du_bao_theo_chi_so.csv"
# Tên tiếng Việt để hiển thị cho tên GAUL (không dấu, tiếng Anh). Chỉ là nhãn, không đổi ranh giới.
DISTRICT_NAME_VI = {
    "District 1": "Quận 1", "District 2": "Quận 2", "District 3": "Quận 3", "District 4": "Quận 4",
    "District 5": "Quận 5", "District 6": "Quận 6", "District 7": "Quận 7", "District 8": "Quận 8",
    "District 9": "Quận 9", "District 10": "Quận 10", "District 11": "Quận 11", "District 12": "Quận 12",
    "Binh Chanh": "Bình Chánh", "Binh Tan": "Bình Tân", "Binh Thanh": "Bình Thạnh", "Can Gio": "Cần Giờ",
    "Cu Chi": "Củ Chi", "Go Vap": "Gò Vấp", "Hoc Mon": "Hóc Môn", "Nha Be": "Nhà Bè",
    "Phu Nhuan": "Phú Nhuận", "Tan Binh": "Tân Bình", "Tan Phu": "Tân Phú", "Thu Duc": "Thủ Đức",
    "Ben Cat": "Bến Cát", "Dau Tieng": "Dầu Tiếng", "Di An": "Dĩ An", "Phu Giao": "Phú Giáo",
    "Tan Uyen": "Tân Uyên", "Thu Dau Mot Township": "Thủ Dầu Một", "Thuan An": "Thuận An",
    "Ba Ria Township": "Bà Rịa", "Chau Duc": "Châu Đức", "Con Dao": "Côn Đảo", "Long Dat": "Long Đất",
    "Tan Thanh": "Tân Thành", "Vung Tau City": "Vũng Tàu", "Xuyen Moc": "Xuyên Mộc",
}

# Chỉ số khô hạn TVDI (notebook mục 9e): trung bình + cạnh khô/ướt theo năm, diện tích 5 mức,
# trung bình quận/huyện và lưới 1 km (cùng lưới UTM của mục 9d -> ghép với GridCell theo tọa độ tâm ô).
TVDI_YEAR_PATH = DATA_DIR / "tvdi_theo_nam.csv"
TVDI_CLASS_PATH = DATA_DIR / "tvdi_phan_cap.csv"
TVDI_DISTRICT_PATH = DATA_DIR / "tvdi_quan_huyen.csv"
TVDI_COLORS = {
    "Rất ẩm": "#1A9850", "Ẩm": "#91CF60", "Bình thường": "#FEE08B", "Khô": "#FC8D59", "Rất khô": "#D73027",
    "Mặt nước / không có dữ liệu": "#4E5A78",
}

# Tỉ lệ diện tích đô thị hoá (notebook mục 12.4, do_thi_hoa_markov.csv): 2020 và 2021 là quan trắc
# từ ESA WorldCover (5.000 điểm mẫu, seed=1); 2022–2030 là mô phỏng chuỗi Markov.
URBAN_PATH = DATA_DIR / "do_thi_hoa_markov.csv"

# Ranh giới hiển thị của vùng nghiên cứu sau sáp nhập 01/07/2025: gộp ranh giới cấp tỉnh của TP.HCM cũ,
# Bình Dương cũ và Bà Rịa - Vũng Tàu cũ, lấy từ geoBoundaries (region_boundary_real.geojson).
# Mọi chỉ số (YearlyMetric, UTFVI, lưới 1 km, điểm mẫu) được notebook tính trên AOI = 3 tỉnh cũ này theo
# FAO GAUL 2015 cấp 1 (mục 2 của notebook). Ranh giới GAUL gồm cả Côn Đảo và phần ven biển nên rộng hơn
# bản geoBoundaries một chút; diện tích AOI GAUL lấy từ hợp 38 quận/huyện (bảng District).


def _load_region_boundary():
    with open(BOUNDARY_PATH, encoding="utf-8") as f:
        geojson = json.load(f)
    geom = GEOSGeometry(json.dumps(geojson["geometry"]), srid=4326)
    if geom.geom_type == "MultiPolygon":
        # Region.boundary là PolygonField — lấy đa giác lớn nhất nếu union ra MultiPolygon
        geom = max(geom, key=lambda g: g.area)
    return geom


class Command(BaseCommand):
    help = "Nạp dữ liệu thật (CSV + kết quả notebook) vào database PostGIS"

    def handle(self, *args, **options):
        boundary = _load_region_boundary()
        # Diện tích trên mặt cầu (geography) của ranh giới hiển thị, tính bằng PostGIS — không ghi tay
        from django.db import connection
        with connection.cursor() as c:
            c.execute("SELECT ST_Area(ST_GeomFromEWKT(%s)::geography) / 1e6", [boundary.ewkt])
            boundary_area_km2 = c.fetchone()[0]
        region, created = Region.objects.update_or_create(
            name="TP. Hồ Chí Minh (sau sáp nhập 01/07/2025)",
            defaults={
                "description": (
                    "Vùng nghiên cứu gồm TP.HCM cũ, tỉnh Bình Dương cũ và tỉnh Bà Rịa - "
                    "Vũng Tàu cũ, hợp nhất theo Nghị quyết sáp nhập đơn vị hành chính "
                    "ngày 01/07/2025. Các chỉ số LST/NDVI/NDBI/NDWI được tính trên ranh "
                    "giới 3 tỉnh cũ theo FAO GAUL 2015 (gồm cả Côn Đảo); ranh giới hiển thị "
                    "trên bản đồ tổng quan lấy từ geoBoundaries."
                ),
                "boundary": boundary,
                "area_km2": round(boundary_area_km2, 1),
            },
        )
        self.stdout.write(self.style.SUCCESS(f"Region {'tạo mới' if created else 'cập nhật'}: {region}"))

        if not CSV_PATH.exists():
            self.stderr.write(self.style.ERROR(f"Không tìm thấy file CSV tại {CSV_PATH}"))
            return

        count = 0
        with open(CSV_PATH, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                year = int(row["year"])
                YearlyMetric.objects.update_or_create(
                    year=year,
                    defaults={
                        "region": region,
                        "avg_lst": float(row["LST"]),
                        "avg_ndvi": float(row["NDVI"]),
                        "avg_ndbi": float(row["NDBI"]),
                        "avg_ndwi": float(row["NDWI"]),
                        "heatmap_image": f"dashboard/maps/lst_{year}.png",   # notebook mục 7b
                    },
                )
                count += 1
        self.stdout.write(self.style.SUCCESS(f"Đã nạp {count} dòng YearlyMetric từ CSV"))

        if CORR_PATH.exists():
            corr_count = 0
            with open(CORR_PATH, newline="", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    corr_count += YearlyMetric.objects.filter(year=int(row["year"])).update(
                        r_lst_ndbi=float(row["r_ndbi"]),
                        r_lst_ndvi=float(row["r_ndvi"]),
                        corr_n_points=int(row["n_points"]),
                    )
            self.stdout.write(self.style.SUCCESS(f"Đã nạp hệ số tương quan cho {corr_count} năm"))
        else:
            self.stderr.write(self.style.WARNING(f"Không thấy {CORR_PATH} — bỏ qua hệ số tương quan"))

        utfvi = []
        if UTFVI_CSV_PATH.exists():
            with open(UTFVI_CSV_PATH, newline="", encoding="utf-8-sig") as f:
                utfvi = [(r["class_name"], float(r["area_km2"]), int(r["order"]), int(r["year"]))
                         for r in csv.DictReader(f)]
        else:
            self.stderr.write(self.style.WARNING("Không có file UTFVI từ notebook (mục 8/8b) — bỏ qua"))
        source = UTFVI_CSV_PATH.name
        for year in {u[3] for u in utfvi}:
            UTFVIZone.objects.filter(year=year).delete()
        for name, area, order, year in utfvi:
            UTFVIZone.objects.create(
                region=region, year=year, class_name=name, area_km2=area,
                color_hex=UTFVI_COLORS.get(name, "#9F1C2E"), order=order,
            )
        self.stdout.write(self.style.SUCCESS(f"Đã nạp {len(utfvi)} phân vùng UTFVI từ {source}"))

        if URBAN_PATH.exists():
            with open(URBAN_PATH, newline="", encoding="utf-8-sig") as f:
                urban = list(csv.DictReader(f))
            UrbanizationForecast.objects.all().delete()
            for r in urban:
                UrbanizationForecast.objects.create(
                    region=region, year=int(r["year"]), urban_ratio_percent=float(r["urban_ratio_percent"]),
                    is_forecast=r["is_forecast"].strip().lower() == "true",
                )
            self.stdout.write(self.style.SUCCESS(f"Đã nạp {len(urban)} năm đô thị hoá (quan trắc + mô phỏng Markov)"))
        else:
            self.stderr.write(self.style.WARNING(f"Không thấy {URBAN_PATH.name} — bỏ qua đô thị hoá"))

        for path in sorted(DATA_DIR.glob("lst_points_*.geojson")):
            try:
                year = int(path.stem.rsplit("_", 1)[1])
            except ValueError:
                continue
            with open(path, encoding="utf-8") as f:
                features = json.load(f)["features"]
            objs = []
            for feat in features:
                props = feat["properties"]
                if any(props.get(k) is None for k in ("LST", "NDVI", "NDBI")):
                    continue
                lon, lat = feat["geometry"]["coordinates"][:2]
                objs.append(HeatSamplePoint(
                    year=year, location=Point(lon, lat, srid=4326),
                    lst=props["LST"], ndvi=props["NDVI"], ndbi=props["NDBI"],
                    n_obs=props.get("n_obs"),
                ))
            HeatSamplePoint.objects.filter(year=year).delete()
            HeatSamplePoint.objects.bulk_create(objs, batch_size=500)
            self.stdout.write(self.style.SUCCESS(f"Đã nạp {len(objs)} điểm mẫu thật năm {year}"))

        self._load_map_page_data()

        self.stdout.write(self.style.SUCCESS("Hoàn tất nạp dữ liệu thật vào PostGIS."))

    def _load_map_page_data(self):
        """Lưới 1 km, quận/huyện GAUL 2015, dự báo và kiểm định — dùng cho trang /ban-do/."""
        if DISTRICTS_PATH.exists():
            with open(DISTRICTS_PATH, encoding="utf-8") as f:
                feats = json.load(f)["features"]
            keep = []
            for feat in feats:
                p = feat["properties"]
                geom = GEOSGeometry(json.dumps(feat["geometry"]), srid=4326)
                if geom.geom_type == "Polygon":
                    geom = MultiPolygon(geom, srid=4326)
                elif geom.geom_type == "GeometryCollection":
                    polys = [g for g in geom if g.geom_type in ("Polygon", "MultiPolygon")]
                    geom = MultiPolygon([q for g in polys for q in (g if g.geom_type == "MultiPolygon" else [g])], srid=4326)
                District.objects.update_or_create(code=int(p["ADM2_CODE"]), defaults={
                    "name_gaul": p["ADM2_NAME"], "name_vi": DISTRICT_NAME_VI.get(p["ADM2_NAME"], p["ADM2_NAME"]),
                    "province": p["ADM1_NAME"], "boundary": geom,
                })
                keep.append(int(p["ADM2_CODE"]))
            District.objects.exclude(code__in=keep).delete()
            self.stdout.write(self.style.SUCCESS(f"Đã nạp {len(keep)} quận/huyện (GAUL 2015)"))
        else:
            self.stderr.write(self.style.WARNING(f"Không thấy {DISTRICTS_PATH.name} — bỏ qua quận/huyện"))

        if DISTRICT_STATS_PATH.exists():
            by_code = {d.code: d for d in District.objects.all()}
            n = 0
            with open(DISTRICT_STATS_PATH, newline="", encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    d = by_code.get(int(float(r["ADM2_CODE"])))
                    if not d:
                        continue
                    val = lambda k: float(r[k]) if r.get(k) not in (None, "") else None
                    DistrictYearStat.objects.update_or_create(district=d, year=int(r["year"]), defaults={
                        "lst": val("LST"), "ndvi": val("NDVI"), "ndbi": val("NDBI"), "ndwi": val("NDWI"),
                    })
                    n += 1
            self.stdout.write(self.style.SUCCESS(f"Đã nạp {n} dòng thống kê quận/huyện theo năm"))

        districts = list(District.objects.all())
        # Gán quận/huyện cho từng điểm đo mẫu (tâm điểm nằm trong ranh giới — ST_Within)
        HeatSamplePoint.objects.update(district=None)
        for d in districts:
            HeatSamplePoint.objects.filter(location__within=d.boundary).update(district=d)
        self.stdout.write(self.style.SUCCESS(
            f"Đã gán quận/huyện cho {HeatSamplePoint.objects.filter(district__isnull=False).count()} "
            f"/ {HeatSamplePoint.objects.count()} điểm đo mẫu"))
        for path in sorted(DATA_DIR.glob("lst_grid_1km_*.geojson")):
            year = int(path.stem.rsplit("_", 1)[1])
            with open(path, encoding="utf-8") as f:
                features = json.load(f)["features"]
            GridCell.objects.filter(year=year).delete()
            objs = []
            for feat in features:
                p = feat["properties"]
                lon, lat = feat["geometry"]["coordinates"][:2]
                objs.append(GridCell(
                    year=year, center=Point(lon, lat, srid=4326), lst=p.get("LST"), ndvi=p.get("NDVI"),
                    ndbi=p.get("NDBI"), ndwi=p.get("NDWI"), coverage=p.get("coverage") or 0,
                ))
            GridCell.objects.bulk_create(objs, batch_size=1000)
            # Gán quận/huyện cho từng ô bằng truy vấn không gian PostGIS (tâm ô nằm trong ranh giới)
            for d in districts:
                GridCell.objects.filter(year=year, center__within=d.boundary).update(district=d)
            n_in = GridCell.objects.filter(year=year, district__isnull=False).count()
            self.stdout.write(self.style.SUCCESS(f"Đã nạp {len(objs)} ô lưới 1 km năm {year} ({n_in} ô thuộc một quận/huyện)"))

        if FORECAST_PATH.exists():
            with open(FORECAST_PATH, newline="", encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            LSTForecast.objects.all().delete()
            for r in rows:
                LSTForecast.objects.create(year=int(r["year"]), lst_linear=float(r["lst_linear"]),
                                           lst_poly=float(r["lst_poly"]), r2_linear=float(r["r2_linear"]),
                                           r2_poly=float(r["r2_poly"]))
            self.stdout.write(self.style.SUCCESS(f"Đã nạp {len(rows)} năm dự báo LST"))

        if BACKTEST_PATH.exists():
            with open(BACKTEST_PATH, newline="", encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            ForecastBacktest.objects.all().delete()
            for r in rows:
                ForecastBacktest.objects.create(model=r["model"], train_years=r["train_years"],
                                                pred_2026=float(r["pred_2026"]), actual_2026=float(r["actual_2026"]),
                                                error=float(r["error"]))
            self.stdout.write(self.style.SUCCESS(f"Đã nạp {len(rows)} dòng kiểm định 2026"))

        if SERIES_PATH.exists():
            by_code = {d.code: d for d in District.objects.all()}
            groups = {}
            with open(SERIES_PATH, newline="", encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    groups.setdefault((r["scope"], r["index"]), []).append(r)
            ForecastSeries.objects.all().delete()
            for (scope, index), rs in groups.items():
                r0 = rs[0]
                fnum = lambda v: float(v) if v not in ("", None, "nan") else None
                ForecastSeries.objects.create(
                    scope=scope, scope_name=r0["scope_name"], index=index,
                    district=by_code.get(int(scope.split(":")[1])) if scope.startswith("gaul:") else None,
                    forecast=[{"year": int(r["year"]), "linear": float(r["linear"]), "poly": float(r["poly"])} for r in rs],
                    r2_linear=float(r0["r2_linear"]), r2_poly=float(r0["r2_poly"]),
                    bt_pred_linear=float(r0["bt_pred_linear"]), bt_pred_poly=float(r0["bt_pred_poly"]),
                    actual_2026=fnum(r0["actual_2026"]),
                )
            self.stdout.write(self.style.SUCCESS(f"Đã nạp {len(groups)} chuỗi dự báo theo chỉ số/quận-huyện"))

        self._load_tvdi()

    def _load_tvdi(self):
        """Chỉ số khô hạn TVDI (notebook mục 9e). Thiếu file nào thì bỏ qua phần đó."""
        num = lambda v: float(v) if v not in (None, "", "nan") else None
        if TVDI_YEAR_PATH.exists():
            with open(TVDI_YEAR_PATH, newline="", encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    YearlyMetric.objects.filter(year=int(r["year"])).update(
                        avg_tvdi=num(r["tvdi_mean"]), tvdi_dry_a=num(r["dry_a"]), tvdi_dry_b=num(r["dry_b"]),
                        tvdi_dry_r2=num(r["dry_r2"]), tvdi_wet_a=num(r["wet_a"]), tvdi_wet_b=num(r["wet_b"]),
                        tvdi_wet_r2=num(r["wet_r2"]))
            self.stdout.write(self.style.SUCCESS("Đã nạp TVDI trung bình theo năm"))
        else:
            self.stderr.write(self.style.WARNING(f"Không thấy {TVDI_YEAR_PATH.name} — bỏ qua TVDI"))
            return

        if TVDI_CLASS_PATH.exists():
            with open(TVDI_CLASS_PATH, newline="", encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            TVDIZone.objects.all().delete()
            TVDIZone.objects.bulk_create([TVDIZone(
                year=int(r["year"]), order=int(r["order"]), class_name=r["class_name"], area_km2=float(r["area_km2"]),
                color_hex=TVDI_COLORS.get(r["class_name"], "#4E5A78")) for r in rows])
            self.stdout.write(self.style.SUCCESS(f"Đã nạp {len(rows)} dòng diện tích mức TVDI"))

        if TVDI_DISTRICT_PATH.exists():
            by_code = {d.code: d for d in District.objects.all()}
            n = 0
            with open(TVDI_DISTRICT_PATH, newline="", encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    d = by_code.get(int(float(r["ADM2_CODE"])))
                    if d:
                        n += DistrictYearStat.objects.filter(district=d, year=int(r["year"])).update(tvdi=num(r["TVDI"]))
            self.stdout.write(self.style.SUCCESS(f"Đã nạp TVDI cho {n} dòng quận/huyện theo năm"))

        for path in sorted(DATA_DIR.glob("tvdi_grid_1km_*.json")):
            year = int(path.stem.rsplit("_", 1)[1])
            with open(path, encoding="utf-8") as f:
                vals = {(round(lon, 5), round(lat, 5)): v for lon, lat, v in json.load(f)["cells"]}
            cells = list(GridCell.objects.filter(year=year).only("id", "center"))
            for c in cells:
                c.tvdi = vals.get((round(c.center.x, 5), round(c.center.y, 5)))
            GridCell.objects.bulk_update(cells, ["tvdi"], batch_size=1000)
            n = sum(c.tvdi is not None for c in cells)
            self.stdout.write(self.style.SUCCESS(f"Đã ghép TVDI cho {n} / {len(cells)} ô lưới năm {year}"))
