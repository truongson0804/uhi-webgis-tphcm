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
YEARS = range(2020, 2027)        # mọi năm có trong CSDL
YEARS_GOC = list(range(2020, 2026))   # giai đoạn phân tích chính (mặc định khi chưa bật "Áp dữ liệu 2026")
results = []


def get(path, ap2026=False):
    t = time.perf_counter()
    req = urllib.request.Request(BASE + path, headers={"Cookie": "ap2026=1"} if ap2026 else {})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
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
    nam = [x["year"] for x in d]
    return s == 200 and nam == YEARS_GOC and diff < 1e-6, f"{len(d)} năm ({nam[0]}–{nam[-1]}), lệch LST lớn nhất so với CSV notebook = {diff:.1e}"
case("TC03", "Chỉ số theo năm (mặc định 2020–2025) khớp notebook", "6 năm 2020–2025, LST trùng file CSV", yearly)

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
    return s == 200 and len(d) == 36 and years == YEARS_GOC, f"{len(d)} dòng, {len(years)} năm"
case("TC08", "Diện tích các mức TVDI (2020–2025)", "36 dòng (6 năm × 6 mức)", tvdi_zones)

def nearest():
    s, d, ms = get("/api/heat-points/nearest/?lat=10.776&lon=106.700&year=2026")
    return s == 200 and d["distance_m"] >= 0 and d["lst"] is not None, f"điểm cách {d['distance_m']:.0f} m, LST {d['lst']:.1f}°C, {ms:.0f} ms"
case("TC09", "Tra cứu điểm mẫu gần nhất (PostGIS)", "Trả về 1 điểm kèm khoảng cách", nearest)

def history():
    out = []
    for scope in ["all", "province:Binh Duong", "district:9"]:
        s, d, _ = get("/api/map/history/?scope=" + urllib.request.quote(scope))
        if s != 200 or [r["year"] for r in d["series"]] != YEARS_GOC:
            return False, f"{scope}: HTTP {s}"
        out.append(scope.split(":")[0])
    return True, "toàn vùng, tỉnh, quận/huyện đều đủ 6 năm 2020–2025"
case("TC10", "Chuỗi 2020–2025 theo phạm vi", "3 phạm vi × 6 năm", history)

def forecast():
    s, d, _ = get("/api/map/forecast/")
    ten = {"tuyen_tinh": "tuyến tính", "da_thuc_bac_2": "đa thức bậc 2"}
    bt = {ten.get(b["model"], b["model"]): b["error"] for b in d["backtest"]}
    nam = [f["year"] for f in d["forecast"]]
    return (s == 200 and nam == list(range(2026, 2031)) and len(bt) == 2 and d["backtest"][0]["year"] == 2025,
            f"dự báo {nam[0]}–{nam[-1]}; kiểm định năm 2025: " + ", ".join(f"{k} {v:+.2f}°C".replace(".", ",") for k, v in bt.items()))
case("TC11", "Dự báo 2026–2030 (học 2020–2025), kiểm định 2025", "5 năm + 2 mô hình", forecast)

def fseries():
    n = 0
    for idx in ["lst", "ndvi", "ndbi", "ndwi"]:
        s, d, _ = get(f"/api/map/forecast-series/?scope=all&index={idx}")
        n += s == 200 and d["available"]
    return n == 4, f"{n}/4 chỉ số có dự báo toàn vùng"
case("TC12", "Dự báo theo từng chỉ số", "4/4 chỉ số", fseries)

# ---- Nhóm 2b: bật "Áp dữ liệu 2026" và trang Dữ liệu 2026 ----
def ap2026():
    s, d, _ = get("/api/yearly-metrics/", ap2026=True)
    s2, f, _ = get("/api/map/forecast/", ap2026=True)
    with open(DATA / "du_bao_lst.csv", encoding="utf-8-sig") as fh:
        ref = {int(r["year"]): float(r["lst_linear"]) for r in csv.DictReader(fh)}
    with open(DATA / "kiem_dinh_2026.csv", encoding="utf-8-sig") as fh:
        bt_ref = {r["model"]: float(r["pred_2026"]) for r in csv.DictReader(fh)}
    lech = max(abs(x["lst_linear"] - ref[x["year"]]) for x in f["forecast"])
    lech = max(lech, max(abs(b["pred"] - bt_ref[b["model"]]) for b in f["backtest"]))
    nam = [x["year"] for x in d]
    return (s == 200 and s2 == 200 and nam == list(YEARS) and lech < 1e-6 and f["chua_ap_2026"] is not None,
            f"{len(nam)} năm; dự báo 2027–2030 và kiểm định 2026 lệch notebook {lech:.1e}; có kết quả chưa áp 2026 để so sánh")
case("TC19", "Bật “Áp dữ liệu 2026”: thêm 2026, dự báo trùng notebook", "7 năm, dự báo trùng file notebook", ap2026)

def trang_2026():
    s1, _, _ = get("/du-lieu-2026/")
    s2, t, _ = get("/api/2026/tac-dong/")
    s3, q, _ = get("/api/2026/quan-trac/?region=Ho%20Chi%20Minh%20City")
    ok = s1 == 200 and s2 == 200 and s3 == 200 and len(t["chi_so"]) >= 5 and len(q["diem"]) > 0
    return ok, f"tác động: {len(t['chi_so'])} chỉ số, {len(t['quan_huyen'])} quận/huyện; quan trắc 2026: {len(q['diem'])} ngày có ảnh, ảnh mới nhất {q['trang_thai']['ngay_anh_moi_nhat']}"
case("TC20", "Trang Dữ liệu 2026 (tác động + quan trắc theo ngày)", "HTTP 200, có dữ liệu", trang_2026)

def luoi_thang_ngay():
    s1, t, _ = get("/api/map/grid/?year=2026&thang=3", ap2026=True)
    s2, n, _ = get("/api/map/thoi-gian/?year=2026&thang=11")
    ngay = next((d["ngay"] for d in n["ngay"] if d["da_tinh"]), None)
    s3, d, _ = get(f"/api/map/grid/?ngay={ngay}") if ngay else (0, {"count": 0}, 0)
    ok = s1 == 200 and t["count"] > 6000 and t["ky"] == "thang" and s2 == 200 and len(n["ngay"]) > 0 and s3 == 200 and d["count"] > 0
    return ok, f"tháng 3/2026: {t['count']} ô, {t.get('n_images')} cảnh; tháng 11/2026 có {len(n['ngay'])} ngày chụp; ngày {ngay}: {d['count']} ô"
case("TC22", "Lưới 1 km theo tháng và theo ngày chụp", "Tháng đủ ô; ngày có ô", luoi_thang_ngay)

def phan_quyen():
    req = urllib.request.Request(BASE + "/api/2026/cap-nhat/", method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            st, d = r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        st, d = e.code, json.loads(e.read())
    s2, t, _ = get("/api/map/thoi-gian/?year=2026&thang=11")
    ok = st == 403 and "quản trị viên" in d.get("detail", "") and s2 == 200 and t["la_admin"] is False and t["cap_nhat_den"]
    return ok, f"POST cập nhật khi chưa đăng nhập: HTTP {st} ({d.get('detail')}); dữ liệu cập nhật đến {t['cap_nhat_den']}"
case("TC24", "Người dùng không có quyền cập nhật dữ liệu", "HTTP 403, chỉ quản trị viên", phan_quyen)

def chua_cap_nhat():
    # Không viết cứng tháng: lấy ngày dữ liệu đã cập nhật đến, rồi kiểm tra
    #  - tháng sau đó (chưa có lưới) -> 404 kèm thông báo "quản trị viên chưa cập nhật", không tự gọi GEE;
    #  - tháng chứa ngày đó: nếu tháng chưa trọn thì có ghi chú "mới được cập nhật đến ngày …", nếu đã trọn thì không cần.
    import calendar, datetime as dt
    _, t, _ = get("/api/map/thoi-gian/?year=2026&thang=1")
    den = dt.date.fromisoformat(t["cap_nhat_den"])
    sau = (den.replace(day=1) + dt.timedelta(days=32)).replace(day=1)
    s, d, _ = get(f"/api/map/grid/?year={sau.year}&thang={sau.month}")
    s2, g, _ = get(f"/api/map/grid/?year={den.year}&thang={den.month}")
    cuoi_thang = dt.date(den.year, den.month, calendar.monthrange(den.year, den.month)[1])
    tron = den >= min(cuoi_thang, dt.date.today())
    ghi = g.get("ghi_chu") or ""
    ok = (s == 404 and "chưa cập nhật" in (d.get("detail") or "") and s2 == 200
          and (ghi == "" if tron else ghi.startswith("Dữ liệu tháng này mới được quản trị viên cập nhật")))
    return ok, (f"dữ liệu đến {den:%d/%m/%Y}; tháng {sau.month}/{sau.year}: HTTP {s} ({d.get('detail')}); "
                f"tháng {den.month}/{den.year}: {'đã trọn tháng, không cần ghi chú' if tron and not ghi else '“' + ghi + '”'}")
case("TC25", "Thông báo thời gian quản trị viên chưa cập nhật", "Báo rõ, không tự tính GEE", chua_cap_nhat)

def tai_khoan():
    st = [urllib.request.urlopen(BASE + u, timeout=30).status for u in ("/dang-nhap/", "/dang-ky/")]
    # trang cá nhân khi chưa đăng nhập -> chuyển tới trang đăng nhập
    r = urllib.request.urlopen(BASE + "/tai-khoan/", timeout=30)
    req = urllib.request.Request(BASE + "/api/ban-do-da-luu/", data=b'{"ten":"x","tham_so":"year=2026"}', method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=30); s_luu = 200
    except urllib.error.HTTPError as e:
        s_luu = e.code
    ok = st == [200, 200] and "/dang-nhap/" in r.url and s_luu == 403
    return ok, f"đăng nhập/đăng ký: {st}; /tai-khoan/ khi chưa đăng nhập → {r.url.replace(BASE, '')}; lưu bản đồ khi chưa đăng nhập: HTTP {s_luu}"
case("TC26", "Trang tài khoản và bảo vệ chức năng cần đăng nhập", "200; chuyển tới đăng nhập; 403", tai_khoan)

# ---- Nhóm 3: dữ liệu đầu vào sai ----
for code, path, name in [
    ("TC13", "/api/map/grid/?year=abc", "Năm không phải số"),
    ("TC14", "/api/heat-points/nearest/?lat=x&lon=106.7", "Tọa độ không hợp lệ"),
    ("TC15", "/api/heat-points/nearest/", "Thiếu tham số tọa độ"),
    ("TC16", "/api/map/history/?scope=xyz", "Phạm vi không tồn tại"),
    ("TC21", "/api/2026/quan-trac/?region=abc", "Khu vực quan trắc không hợp lệ"),
    ("TC23", "/api/map/grid/?year=2026&thang=13", "Tháng ngoài khoảng 1–12"),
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
