"""Cập nhật dữ liệu thực tế từ Google Earth Engine theo từng ngày có ảnh Landsat 8/9.

Xử lý ảnh GIỐNG HỆT notebook mục 3 (che mây QA_PIXEL + ST_QA ≤ 5 K, hệ số scale USGS, LST °C,
NDVI/NDBI/NDWI). Mỗi ngày chụp: ghép (mosaic) các cảnh cùng ngày, tính trung bình các pixel 100 m
còn dữ liệu cho toàn vùng và từng tỉnh cũ, kèm tỉ lệ diện tích có dữ liệu (mây che nhiều -> thấp).

Gọi từ:  - nút "Cập nhật ngay" trên trang /du-lieu-2026/  (chay_nen("nut"))
         - lịch tự động khi chạy runserver                  (apps.py -> chay_nen("lich"))
         - lệnh  python manage.py cap_nhat_du_lieu           (cap_nhat(trigger="lenh"))
"""
import datetime as dt
import logging
import threading

from django.conf import settings
from django.db import close_old_connections
from django.utils import timezone

from .models import DailyObservation, UpdateLog

log = logging.getLogger(__name__)
TINH = ["Ho Chi Minh City", "Binh Duong", "Ba Ria-Vung Tau"]
NAM_THEO_DOI = 2026
_khoa = threading.Lock()
# Tiến độ của lần cập nhật đang chạy (chỉ trong tiến trình máy chủ hiện tại)
TIEN_DO = {"dang_chay": False, "log_id": None, "buoc": "", "xong": 0, "tong": 0}


# ---------------------------------------------------------------- Earth Engine
def _ee():
    import ee   # nhập muộn: web vẫn chạy được khi chưa cài earthengine-api
    ee.Initialize(project=settings.GEE_PROJECT)
    return ee


def _xu_ly_anh(ee):
    """Hàm process_image của notebook mục 3."""
    def f(image):
        qa = image.select("QA_PIXEL")
        bad = (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4)   # fill, viền mây, mây ti, mây, bóng mây
        ok = qa.bitwiseAnd(bad).eq(0).And(image.select("ST_QA").multiply(0.01).lte(5.0))
        image = image.updateMask(ok)
        optical = image.select("SR_B.").multiply(0.0000275).add(-0.2)
        thermal = image.select("ST_B10").multiply(0.00341802).add(149.0)
        image = image.addBands(optical, None, True).addBands(thermal, None, True)
        return image.addBands([
            image.select("ST_B10").subtract(273.15).rename("LST"),
            image.normalizedDifference(["SR_B5", "SR_B4"]).rename("NDVI"),
            image.normalizedDifference(["SR_B6", "SR_B5"]).rename("NDBI"),
            image.normalizedDifference(["SR_B3", "SR_B5"]).rename("NDWI"),
        ])
    return f


def thong_ke_theo_ngay(tu, den):
    """Danh sách dict: một dòng cho mỗi (ngày chụp, khu vực) trong [tu, den)."""
    ee = _ee()
    gaul = ee.FeatureCollection("FAO/GAUL/2015/level1").filter(ee.Filter.inList("ADM1_NAME", TINH))
    aoi = gaul.geometry()
    vung = gaul.map(lambda f: ee.Feature(f.geometry(), {"region": f.get("ADM1_NAME")})) \
               .merge(ee.FeatureCollection([ee.Feature(aoi, {"region": "all"})]))
    col = (ee.ImageCollection("LANDSAT/LC08/C02/T1_L2").merge(ee.ImageCollection("LANDSAT/LC09/C02/T1_L2"))
           .filterBounds(aoi).filterDate(str(tu), str(den)))
    xu_ly = _xu_ly_anh(ee)
    trung_binh = ee.Reducer.mean().combine(ee.Reducer.count(), sharedInputs=True)

    def theo_ngay(d):
        canh = col.filter(ee.Filter.eq("DATE_ACQUIRED", d))
        anh = canh.map(xu_ly).mosaic().select(["LST", "NDVI", "NDBI", "NDWI"])
        anh_dem = anh.addBands(ee.Image.constant(1).rename("tong"))

        def theo_vung(f):
            s = anh_dem.reduceRegion(trung_binh, f.geometry(), 100, maxPixels=1e10, bestEffort=True, tileScale=2)
            p = anh.select("LST").reduceRegion(ee.Reducer.percentile([90]), f.geometry(), 100, maxPixels=1e10, bestEffort=True, tileScale=2)
            return (f.set(s).set({"LST_p90": p.get("LST"), "date": d,
                                  "scenes": canh.aggregate_array("LANDSAT_PRODUCT_ID"),
                                  "cloud": canh.aggregate_mean("CLOUD_COVER")}).setGeometry(None))
        return vung.map(theo_vung)

    ngay = ee.List(col.aggregate_array("DATE_ACQUIRED")).distinct()
    fc = ee.FeatureCollection(ngay.map(theo_ngay)).flatten()
    rows = []
    for f in fc.getInfo()["features"]:
        p = f["properties"]
        tong = p.get("tong_count") or 0
        rows.append({
            "date": dt.date.fromisoformat(p["date"]), "region": p["region"],
            "lst": p.get("LST_mean"), "lst_p90": p.get("LST_p90"),
            "ndvi": p.get("NDVI_mean"), "ndbi": p.get("NDBI_mean"), "ndwi": p.get("NDWI_mean"),
            "valid_pct": round((p.get("LST_count") or 0) / tong * 100, 2) if tong else 0.0,
            "cloud_cover": p.get("cloud"), "scenes": p.get("scenes") or [],
        })
    return rows


# ---------------------------------------------------------------- cập nhật CSDL
def _cac_thang(tu, den):
    """Chia [tu, den) thành từng tháng (mỗi lần gọi GEE ~30 giây / tháng)."""
    a = tu
    while a < den:
        b = (a.replace(day=1) + dt.timedelta(days=32)).replace(day=1)
        yield a, min(b, den)
        a = b


def cap_nhat(tu=None, den=None, trigger="lenh"):
    """Lấy dữ liệu các ngày trong [tu, den) và ghi vào CSDL. Trả về UpdateLog."""
    hom_nay = timezone.localdate()
    den = den or hom_nay + dt.timedelta(days=1)
    if tu is None:
        moi_nhat = DailyObservation.objects.filter(date__year=NAM_THEO_DOI).order_by("-date").first()
        # lấy lại 30 ngày gần nhất: USGS thường đưa ảnh Level 2 lên trễ vài ngày đến vài tuần
        tu = max(dt.date(NAM_THEO_DOI, 1, 1), moi_nhat.date - dt.timedelta(days=30)) if moi_nhat else dt.date(NAM_THEO_DOI, 1, 1)
    if not _khoa.acquire(blocking=False):
        raise RuntimeError("Đang có một lần cập nhật khác chạy.")
    # lần chạy trước bị tắt ngang (tắt máy chủ / đóng cửa sổ lệnh) -> đánh dấu lỗi để không treo trạng thái
    UpdateLog.objects.filter(status="dang_chay", started_at__lt=timezone.now() - dt.timedelta(hours=3)).update(
        status="loi", message="Bị ngắt giữa chừng (máy chủ hoặc cửa sổ lệnh đã tắt).", finished_at=timezone.now())
    nk = UpdateLog.objects.create(trigger=trigger, date_from=tu, date_to=den - dt.timedelta(days=1))
    thang = list(_cac_thang(tu, den))
    TIEN_DO.update(dang_chay=True, log_id=nk.id, buoc="Kết nối Google Earth Engine…", xong=0, tong=len(thang))
    # giá trị trước khi cập nhật (toàn vùng) để biết ngày nào mới, ngày nào số liệu thay đổi
    cu = {o.date: o for o in DailyObservation.objects.filter(date__gte=tu, date__lt=den, region="all")}
    da_co = set(cu)
    ngay_thay, ngay_moi = set(), set()
    chi_tiet_ngay, chi_tiet_luoi = {}, []
    try:
        for i, (a, b) in enumerate(thang):
            TIEN_DO["buoc"] = f"Đang xử lý ảnh tháng {a:%m/%Y}…"
            for r in thong_ke_theo_ngay(a, b):
                DailyObservation.objects.update_or_create(date=r["date"], region=r["region"],
                                                          defaults={k: v for k, v in r.items() if k not in ("date", "region")})
                ngay_thay.add(r["date"])
                if r["date"] not in da_co:
                    ngay_moi.add(r["date"])
                if r["region"] == "all":
                    chi_tiet_ngay[r["date"]] = _dong_chi_tiet(r, cu.get(r["date"]))
            TIEN_DO["xong"] = i + 1
        moi = sorted(ngay_moi)
        # Lưới 1 km cho người dùng xem ngay (người dùng không tự kích hoạt GEE): mỗi ngày mới + tính lại tháng có ngày mới
        from .luoi_thoi_gian import tinh as tinh_luoi
        viec_luoi = [("ngay", d.year, d.month, d) for d in moi] + [("thang", y, m, None) for y, m in sorted({(d.year, d.month) for d in moi})]
        TIEN_DO.update(tong=len(thang) + len(viec_luoi))
        loi_luoi = []
        for k, (kind, y, m, d) in enumerate(viec_luoi):
            TIEN_DO["buoc"] = f"Đang tính lưới 1 km {'ngày ' + d.strftime('%d/%m/%Y') if d else f'tháng {m}/{y}'}…"
            try:
                snap = tinh_luoi(kind, y, m, d)
                chi_tiet_luoi.append({"loai": kind, "nhan": f"Ngày {d:%d/%m/%Y}" if d else f"Tháng {m}/{y}",
                                      "so_o": len(snap.cells), "lst_tb": round(snap.lst_mean, 2) if snap.lst_mean is not None else None,
                                      "so_canh": snap.n_images})
            except Exception as e:   # một lưới lỗi không làm hỏng cả lần cập nhật
                loi_luoi.append(f"{d or f'{m}/{y}'}: {type(e).__name__}")
            TIEN_DO["xong"] = len(thang) + k + 1
        nk.status = "xong"
        nk.message = ((f"Ngày mới: {', '.join(d.strftime('%d/%m/%Y') for d in moi)}" if moi
                       else "Không có ngày chụp mới so với lần trước.")
                      + (f" Lưới chưa tính được: {', '.join(loi_luoi)}." if loi_luoi else ""))
    except Exception as e:   # ghi lỗi vào nhật ký để hiện trên web
        log.exception("Cập nhật dữ liệu thất bại")
        nk.status, nk.message = "loi", f"{type(e).__name__}: {e}"[:2000]
    finally:
        nk.n_dates, nk.n_new, nk.finished_at = len(ngay_thay), len(ngay_moi), timezone.now()
        nk.chi_tiet = {"ngay": [chi_tiet_ngay[k] for k in sorted(chi_tiet_ngay)], "luoi": chi_tiet_luoi}
        nk.save()
        TIEN_DO.update(dang_chay=False, buoc="")
        _khoa.release()
    return nk


def _so(v, dp):
    return round(v, dp) if v is not None else None


def _dong_chi_tiet(r, cu):
    """Một dòng chi tiết (toàn vùng) cho nhật ký: trạng thái so với lần trước + chỉ số."""
    if cu is None:
        tt = "moi"
    else:
        lech = lambda a, b, e: (a is None) != (b is None) or (a is not None and abs(a - b) > e)
        tt = "doi" if (lech(r["lst"], cu.lst, 0.005) or lech(r["valid_pct"], cu.valid_pct, 0.05)) else "giu"
    return {"ngay": r["date"].isoformat(), "trang_thai": tt, "valid_pct": _so(r["valid_pct"], 1),
            "lst": _so(r["lst"], 2), "lst_p90": _so(r["lst_p90"], 2), "ndvi": _so(r["ndvi"], 3), "ndbi": _so(r["ndbi"], 3),
            "ndwi": _so(r["ndwi"], 3), "so_canh": len(r.get("scenes") or []),
            "lst_cu": _so(cu.lst, 2) if cu is not None and tt == "doi" else None,
            "valid_pct_cu": _so(cu.valid_pct, 1) if cu is not None and tt == "doi" else None}


def chi_tiet_nhat_ky(nk):
    """Chi tiết của một lần cập nhật. Nhật ký cũ (trước khi có cột chi_tiet) được dựng lại từ các ngày
    có fetched_at trong khoảng thời gian chạy; khi đó không còn giá trị cũ để so sánh."""
    if nk.chi_tiet and nk.chi_tiet.get("ngay") is not None:
        return {**nk.chi_tiet, "dung_lai": False}
    ds = []
    if nk.finished_at:
        qs = DailyObservation.objects.filter(region="all", date__gte=nk.date_from, date__lte=nk.date_to,
                                             fetched_at__gte=nk.started_at - dt.timedelta(minutes=1),
                                             fetched_at__lte=nk.finished_at + dt.timedelta(minutes=1)).order_by("date")
        for o in qs:
            ds.append({"ngay": o.date.isoformat(), "trang_thai": "giu" if nk.n_new == 0 else "lay", "valid_pct": _so(o.valid_pct, 1),
                       "lst": _so(o.lst, 2), "lst_p90": _so(o.lst_p90, 2), "ndvi": _so(o.ndvi, 3), "ndbi": _so(o.ndbi, 3),
                       "ndwi": _so(o.ndwi, 3), "so_canh": len(o.scenes or []), "lst_cu": None, "valid_pct_cu": None})
    return {"ngay": ds, "luoi": [], "dung_lai": True}


def chay_nen(trigger):
    """Chạy cap_nhat() trong luồng nền. Trả về False nếu đang có lần cập nhật khác."""
    if _khoa.locked():
        return False

    def chay():
        try:
            cap_nhat(trigger=trigger)
        except RuntimeError:
            pass
        finally:
            close_old_connections()
    threading.Thread(target=chay, daemon=True, name=f"cap-nhat-{trigger}").start()
    return True


def lich_tu_dong():
    """Vòng lặp nền khi chạy runserver: cứ CAP_NHAT_MOI_GIO giờ thì kiểm tra ảnh mới một lần."""
    import time
    time.sleep(60)   # đợi máy chủ khởi động xong
    while True:
        try:
            close_old_connections()
            gan_nhat = UpdateLog.objects.filter(status="xong").order_by("-started_at").first()
            if gan_nhat is None or timezone.now() - gan_nhat.started_at >= dt.timedelta(hours=settings.CAP_NHAT_MOI_GIO):
                if _khoa.acquire(blocking=False):
                    _khoa.release()
                    cap_nhat(trigger="lich")
        except Exception:
            log.exception("Lịch tự cập nhật gặp lỗi")
        time.sleep(30 * 60)
