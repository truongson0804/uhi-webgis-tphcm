"""Lưới ô 1 km theo THÁNG hoặc theo NGÀY chụp, tính từ Google Earth Engine (GridSnapshot).

- Xử lý ảnh: hàm process_image của notebook mục 3 (cap_nhat._xu_ly_anh) — che mây theo từng pixel.
  Không lọc cảnh theo CLOUD_COVER < 20% như ảnh ghép mùa khô, vì mùa mưa hầu như cảnh nào cũng nhiều mây;
  pixel bị mây đã được che, phần còn lại vẫn dùng được (tỉ lệ dữ liệu từng ô = coverage).
- Tháng: trung vị (median) các cảnh trong tháng. Ngày: ghép (mosaic) các cảnh cùng ngày.
- Lưới: đúng notebook mục 9d — trung bình pixel 30 m trong ô 1 km (reduceResolution), UTM 48N, lấy theo từng
  tỉnh cũ, tự chia nhỏ khi Earth Engine tràn bộ nhớ. Ô trùng tâm với GridCell -> gắn được quận/huyện.
"""
import calendar
import datetime as dt
import logging
import threading

from django.db import close_old_connections

from .cap_nhat import TINH, _ee, _xu_ly_anh
from .models import GridCell, GridSnapshot

log = logging.getLogger(__name__)
GRID_SCALE = 1000
DAI = ["LST", "NDVI", "NDBI", "NDWI"]
_viec = {}            # khoá (kind, year, month, date) -> {"loi": str|None}
_khoa = threading.Lock()


def khoa(kind, year, month, date=None):
    return (kind, int(year), int(month), date.isoformat() if date else None)


def _ban_do_quan():
    """Tâm ô (lon, lat làm tròn 5 số) -> district_id, lấy từ lưới 1 km đã nạp (mọi năm cùng một lưới)."""
    m = {}
    for c, did in GridCell.objects.filter(district__isnull=False).values_list("center", "district_id"):
        m.setdefault((round(c.x, 5), round(c.y, 5)), did)
    return m


def tinh(kind, year, month, date=None):
    """Tính và lưu GridSnapshot. kind = 'thang' | 'ngay' (date bắt buộc khi 'ngay')."""
    ee = _ee()
    gaul = ee.FeatureCollection("FAO/GAUL/2015/level1").filter(ee.Filter.inList("ADM1_NAME", TINH))
    aoi = gaul.geometry()
    if kind == "thang":
        t0, t1 = dt.date(year, month, 1), dt.date(year, month, calendar.monthrange(year, month)[1]) + dt.timedelta(days=1)
    else:
        t0, t1 = date, date + dt.timedelta(days=1)
    col = (ee.ImageCollection("LANDSAT/LC08/C02/T1_L2").merge(ee.ImageCollection("LANDSAT/LC09/C02/T1_L2"))
           .filterBounds(aoi).filterDate(str(t0), str(t1)))
    n_anh = col.size().getInfo()
    if n_anh == 0:
        raise ValueError("Không có cảnh Landsat nào trong khoảng thời gian này.")
    xl = col.map(_xu_ly_anh(ee))
    anh = (xl.median() if kind == "thang" else xl.mosaic()).select(DAI)
    proj = ee.Projection("EPSG:32648")
    g = (anh.addBands(anh.select("LST").mask().unmask(0).rename("coverage"))
         .setDefaultProjection(proj.atScale(30))
         .reduceResolution(ee.Reducer.mean(), maxPixels=1200)
         .reproject(proj.atScale(GRID_SCALE)))

    def lay(geom, depth=0):
        try:
            return g.sample(region=geom, scale=GRID_SCALE, projection=proj, geometries=True, tileScale=8).getInfo()["features"]
        except ee.EEException as e:
            if "memory" not in str(e).lower() or depth >= 3:
                raise
            xs, ys = zip(*[p[:2] for p in ee.List(geom.bounds().coordinates().get(0)).getInfo()])
            x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
            out = []
            for a, b, c, d in [(x0, y0, xm, ym), (xm, y0, x1, ym), (x0, ym, xm, y1), (xm, ym, x1, y1)]:
                out += lay(geom.intersection(ee.Geometry.Rectangle([a, b, c, d]), maxError=1), depth + 1)
            return out

    quan = _ban_do_quan()
    seen, cells = set(), []
    for ten in TINH:
        for f in lay(gaul.filter(ee.Filter.eq("ADM1_NAME", ten)).geometry()):
            lon, lat = f["geometry"]["coordinates"][:2]
            k = (round(lon, 5), round(lat, 5))
            p = f["properties"]
            if k in seen or p.get("LST") is None:
                continue
            seen.add(k)
            cells.append([lat, lon, p.get("LST"), p.get("NDVI"), p.get("NDBI"), p.get("NDWI"), p.get("coverage"), quan.get(k)])
    lst = [c[2] for c in cells]
    snap, _ = GridSnapshot.objects.update_or_create(
        kind=kind, year=year, month=month, date=date,
        defaults={"cells": cells, "n_images": n_anh, "lst_mean": sum(lst) / len(lst) if lst else None,
                  "valid_pct": len(cells) / max(1, len(quan)) * 100})
    return snap


def chay_nen(kind, year, month, date=None):
    """Tính trong luồng nền (một việc cho mỗi khoá). Trả về trạng thái hiện tại của việc."""
    k = khoa(kind, year, month, date)
    with _khoa:
        v = _viec.get(k)
        if v and v.get("dang_chay"):
            return v
        v = _viec[k] = {"dang_chay": True, "loi": None}

    def chay():
        try:
            tinh(kind, year, month, date)
        except Exception as e:
            log.exception("Tính lưới %s thất bại", k)
            v["loi"] = f"{type(e).__name__}: {e}"[:500]
        finally:
            v["dang_chay"] = False
            close_old_connections()
    threading.Thread(target=chay, daemon=True, name=f"luoi-{k}").start()
    return v


def trang_thai(kind, year, month, date=None):
    return _viec.get(khoa(kind, year, month, date))


# ---------------------------------------------------------------- tính phần lưới còn thiếu (nút trên trang quản trị)
TIEN_DO_LUOI = {"dang_chay": False, "xong": 0, "tong": 0, "loi": 0, "buoc": ""}


def viec_con_thieu():
    """Các tháng (2020 → tháng hiện tại) và các ngày chụp (trong bảng quan trắc) chưa có lưới."""
    from .models import DailyObservation
    hom_nay = dt.date.today()
    co_thang = set(GridSnapshot.objects.filter(kind="thang").values_list("year", "month"))
    thang = [("thang", y, m, None) for y in range(2020, hom_nay.year + 1) for m in range(1, 13)
             if (y, m) <= (hom_nay.year, hom_nay.month) and (y, m) not in co_thang]
    co_ngay = set(GridSnapshot.objects.filter(kind="ngay").values_list("date", flat=True))
    ngay = [("ngay", d.year, d.month, d) for d in sorted(set(DailyObservation.objects.filter(region="all").values_list("date", flat=True)) - co_ngay, reverse=True)]
    return thang, ngay


def tinh_con_thieu_nen(song_song=4):
    """Tính mọi lưới còn thiếu trong luồng nền (song song vài việc). Trả về False nếu đang chạy."""
    from concurrent.futures import ThreadPoolExecutor
    with _khoa:
        if TIEN_DO_LUOI["dang_chay"]:
            return False
        thang, ngay = viec_con_thieu()
        viec = thang + ngay
        TIEN_DO_LUOI.update(dang_chay=True, xong=0, tong=len(viec), loi=0, buoc=f"{len(thang)} tháng, {len(ngay)} ngày")

    def mot(v):
        try:
            tinh(*v)
        except Exception:
            TIEN_DO_LUOI["loi"] += 1
        finally:
            TIEN_DO_LUOI["xong"] += 1
            close_old_connections()

    def chay():
        try:
            with ThreadPoolExecutor(max_workers=song_song) as ex:
                list(ex.map(mot, viec))
        finally:
            TIEN_DO_LUOI["dang_chay"] = False
    threading.Thread(target=chay, daemon=True, name="luoi-con-thieu").start()
    return True
