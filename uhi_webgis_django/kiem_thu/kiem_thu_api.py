"""Kiểm thử tích hợp WebGIS: gọi thật vào máy chủ đang chạy và đối chiếu dữ liệu với file kết quả notebook.

Cách chạy (máy chủ phải đang chạy ở http://127.0.0.1:8000):
    python kiem_thu\\kiem_thu_api.py
Kết quả in ra bảng từng ca kiểm thử và ghi file kiem_thu\\ket_qua_kiem_thu.csv.
"""
import csv
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000"
DATA = Path(__file__).resolve().parent.parent / "dashboard" / "data"
YEARS = range(2020, 2027)
results = []


def get(path):
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(BASE + path, timeout=30) as r:
            body = r.read()
            status = r.status
    except urllib.error.HTTPError as e:
        body, status = e.read(), e.code
    ms = (time.perf_counter() - t) * 1000
    try:
        data = json.loads(body)
    except ValueError:
        data = None
    return status, data, ms


def case(code, name, expect, fn):
    try:
        ok, actual = fn()
    except Exception as e:  # lỗi bất ngờ cũng tính là không đạt
        ok, actual = False, f"Lỗi: {e}"
    results.append({"ma": code, "ten": name, "mong_doi": expect, "thuc_te": actual, "ket_qua": "Đạt" if ok else "Không đạt"})


# ---- Nhóm 1: trang giao diện ----
for code, path, name in [("TC01", "/", "Mở trang tổng quan"), ("TC02", "/ban-do/", "Mở trang bản đồ tương tác")]:
    case(code, name, "HTTP 200", lambda p=path: (lambda s: (s[0] == 200, f"HTTP {s[0]}, {s[2]:.0f} ms"))(get(p)))

# ---- Nhóm 2: API trả đúng dữ liệu ----
def yearly():
    s, d, ms = get("/api/yearly-metrics/")
    with open(DATA / "bang_tong_hop_UHI_TPHCM_2020_2026.csv", encoding="utf-8-sig") as f:
        ref = {int(r["year"]): float(r["LST"]) for r in csv.DictReader(f)}
    diff = max(abs(x["avg_lst"] - ref[x["year"]]) for x in d)
    return s == 200 and len(d) == 7 and diff < 1e-6, f"{len(d)} năm, lệch LST lớn nhất so với CSV notebook = {diff:.1e}"
case("TC03", "Chỉ số trung bình theo năm khớp file notebook", "7 năm, LST trùng file CSV", yearly)

def grid_all():
    counts = []
    for y in YEARS:
        s, d, _ = get(f"/api/map/grid/?year={y}")
        if s != 200 or not d["count"]:
            return False, f"năm {y}: HTTP {s}"
        counts.append(d["count"])
    return True, "số ô: " + ", ".join(f"{n:,}".replace(",", ".") for n in counts)
case("TC04", "Lưới 1 km có dữ liệu cho cả 7 năm", "7 năm đều có ô lưới", grid_all)

def grid_tvdi():
    s, d, _ = get("/api/map/grid/?year=2026")
    vals = [c[8] for c in d["cells"] if c[8] is not None]
    n = f"{len(vals):,}".replace(",", ".")
    return s == 200 and len(vals) > 6000 and all(0 <= v <= 1 for v in vals), f"{n} ô có TVDI, giá trị trong [0; 1]"
case("TC05", "Lưới 1 km có chỉ số TVDI hợp lệ", "> 6.000 ô, TVDI ∈ [0, 1]", grid_tvdi)

def districts():
    s, d, _ = get("/api/map/districts/")
    return s == 200 and len(d["features"]) == 38, f"{len(d['features'])} quận/huyện"
case("TC06", "Ranh giới quận/huyện GAUL 2015", "38 đơn vị", districts)

def utfvi():
    s, d, _ = get("/api/utfvi-zones/?year=2026")
    with open(DATA / "utfvi_theo_nam.csv", encoding="utf-8-sig") as f:
        ref = {r["class_name"]: float(r["area_km2"]) for r in csv.DictReader(f) if r["year"] == "2026"}
    ok = all(abs(z["area_km2"] - ref[z["class_name"]]) < 1e-6 for z in d)
    return s == 200 and ok and len(d) == 7, f"{len(d)} mức, diện tích trùng file utfvi_theo_nam.csv" if ok else "lệch file"
case("TC07", "Diện tích UTFVI năm 2026 khớp file notebook", "7 dòng, trùng CSV", utfvi)

def tvdi_zones():
    s, d, _ = get("/api/tvdi-zones/")
    years = sorted({z["year"] for z in d})
    return s == 200 and len(d) == 42 and years == list(YEARS), f"{len(d)} dòng, {len(years)} năm"
case("TC08", "Diện tích các mức TVDI", "42 dòng (7 năm × 6 mức)", tvdi_zones)

def nearest():
    s, d, ms = get("/api/heat-points/nearest/?lat=10.776&lon=106.700&year=2026")
    return s == 200 and d["distance_m"] >= 0 and d["lst"] is not None, f"điểm cách {d['distance_m']:.0f} m, LST {d['lst']:.1f}°C, {ms:.0f} ms"
case("TC09", "Tra cứu điểm mẫu gần nhất (PostGIS)", "Trả về 1 điểm kèm khoảng cách", nearest)

def history():
    out = []
    for scope in ["all", "province:Binh Duong", "district:9"]:
        s, d, _ = get("/api/map/history/?scope=" + urllib.request.quote(scope))
        if s != 200 or len(d["series"]) != 7:
            return False, f"{scope}: HTTP {s}"
        out.append(scope.split(":")[0])
    return True, "toàn vùng, tỉnh, quận/huyện đều đủ 7 năm"
case("TC10", "Chuỗi 2020–2026 theo phạm vi", "3 phạm vi × 7 năm", history)

def forecast():
    s, d, _ = get("/api/map/forecast/")
    ten = {"tuyen_tinh": "tuyến tính", "da_thuc_bac_2": "đa thức bậc 2"}
    bt = {ten.get(b["model"], b["model"]): b["error"] for b in d["backtest"]}
    return s == 200 and len(d["forecast"]) == 4 and len(bt) == 2, f"4 năm dự báo; sai số kiểm định: " + ", ".join(f"{k} {v:+.2f}°C".replace(".", ",") for k, v in bt.items())
case("TC11", "Dự báo 2027–2030 và kiểm định 2026", "4 năm + 2 mô hình", forecast)

def fseries():
    n = 0
    for idx in ["lst", "ndvi", "ndbi", "ndwi"]:
        s, d, _ = get(f"/api/map/forecast-series/?scope=all&index={idx}")
        n += s == 200 and d["available"]
    return n == 4, f"{n}/4 chỉ số có dự báo toàn vùng"
case("TC12", "Dự báo theo từng chỉ số", "4/4 chỉ số", fseries)

# ---- Nhóm 3: dữ liệu đầu vào sai ----
for code, path, name in [
    ("TC13", "/api/map/grid/?year=abc", "Năm không phải số"),
    ("TC14", "/api/heat-points/nearest/?lat=x&lon=106.7", "Tọa độ không hợp lệ"),
    ("TC15", "/api/heat-points/nearest/", "Thiếu tham số tọa độ"),
    ("TC16", "/api/map/history/?scope=xyz", "Phạm vi không tồn tại"),
]:
    case(code, name, "HTTP 400 kèm thông báo", lambda p=path: (lambda s: (s[0] == 400, f"HTTP {s[0]}: {(s[1] or {}).get('detail', '')}"))(get(p)))
case("TC17", "Năm chưa có dữ liệu (1999)", "Trả rỗng, không lỗi máy chủ",
     lambda: (lambda s: (s[0] == 200 and s[1]["count"] == 0, f"HTTP {s[0]}, {s[1]['count']} ô"))(get("/api/map/grid/?year=1999")))

# ---- Nhóm 4: thời gian phản hồi ----
def perf():
    times = []
    for path in ["/api/yearly-metrics/", "/api/map/grid/?year=2026", "/api/map/district-stats/?year=2026",
                 "/api/heat-points/?year=2026", "/api/map/districts/"]:
        times.append(max(get(path)[2] for _ in range(3)))
    return max(times) < 2000, f"chậm nhất {max(times):.0f} ms (lưới 1 km ~6.600 ô)"
case("TC18", "Thời gian phản hồi API chính", "< 2 giây", perf)

w = max(len(r["ten"]) for r in results)
for r in results:
    print(f"{r['ma']}  {r['ket_qua']:9s}  {r['ten']:{w}s}  {r['thuc_te']}")
print(f"\nTổng: {sum(r['ket_qua'] == 'Đạt' for r in results)}/{len(results)} ca đạt")
with open(Path(__file__).with_name("ket_qua_kiem_thu.csv"), "w", newline="", encoding="utf-8-sig") as f:
    wr = csv.DictWriter(f, fieldnames=list(results[0]))
    wr.writeheader()
    wr.writerows(results)
sys.exit(0 if all(r["ket_qua"] == "Đạt" for r in results) else 1)
