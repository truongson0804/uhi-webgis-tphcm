"""API dữ liệu theo THÁNG / NGÀY cho trang Bản đồ (lưới 1 km GridSnapshot, quan trắc DailyObservation)."""
import calendar
import datetime as dt
from collections import defaultdict

from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from . import luoi_thoi_gian as ltg
from .du_bao import nam_cuoi
from .models import DailyObservation, District, GridSnapshot
from .quyen import la_admin, tinh_trang_cap_nhat


def _so(request, ten, lo, hi):
    try:
        v = int(request.GET[ten])
    except (KeyError, ValueError):
        raise ValidationError({"detail": f"Tham số {ten} phải là số."})
    if not lo <= v <= hi:
        raise ValidationError({"detail": f"Tham số {ten} phải trong khoảng {lo}–{hi}."})
    return v


def _ngay(request):
    try:
        return dt.date.fromisoformat(request.GET["ngay"])
    except (KeyError, ValueError):
        raise ValidationError({"detail": "Tham số ngay phải có dạng YYYY-MM-DD."})


def _pct(vals, q):
    return vals[min(len(vals) - 1, int(round(q * (len(vals) - 1))))] if vals else None


_RANGE_THANG = {}

# ---- TVDI cho lưới tháng / ngày: cùng phương pháp tam giác LST–NDVI của notebook (Sandholt và cs., 2002),
# áp trên các ô 1 km của chính kỳ đó: khoảng NDVI rộng 0,01 (0,1–0,8), phân vị 98% / 2% của LST làm cạnh khô / ướt,
# hồi quy tuyến tính theo NDVI; bỏ mặt nước (NDVI < 0); giới hạn [0, 1].
# Ở lưới 1 km mỗi khoảng NDVI có ít ô hơn so với ảnh 100 m nên yêu cầu ≥ 20 ô/khoảng và ≥ 15 khoảng; thiếu thì không tính.
TVDI_O_TOI_THIEU, TVDI_KHOANG_TOI_THIEU = 20, 15
_TVDI = {}


def _hoi_quy(x, y):
    n = len(x); mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sxx
    a0 = my - b * mx
    ss = sum((c - my) ** 2 for c in y)
    r2 = 1 - sum((c - (a0 + b * a)) ** 2 for a, c in zip(x, y)) / ss if ss else None
    return a0, b, r2


def _tvdi(snap):
    """Trả về (danh sách TVDI theo từng ô hoặc None, thông tin cạnh khô / ướt) — lưu đệm theo bản ghi."""
    k = (snap.pk, snap.created_at)
    if k in _TVDI:
        return _TVDI[k]
    nhom = defaultdict(list)
    for c in snap.cells:
        lst, ndvi = c[2], c[3]
        if lst is not None and ndvi is not None and 0.1 <= ndvi < 0.8:
            nhom[int(ndvi * 100)].append(lst)
    x, kho, uot = [], [], []
    for b, v in sorted(nhom.items()):
        if len(v) >= TVDI_O_TOI_THIEU:
            v.sort(); x.append((b + 0.5) / 100); kho.append(_pct(v, 0.98)); uot.append(_pct(v, 0.02))
    if len(x) < TVDI_KHOANG_TOI_THIEU:
        _TVDI[k] = (None, {"tinh_duoc": False, "so_khoang": len(x)})
        return _TVDI[k]
    a1, b1, r1 = _hoi_quy(x, kho)
    a2, b2, r2 = _hoi_quy(x, uot)
    ds = []
    for c in snap.cells:
        lst, ndvi = c[2], c[3]
        if lst is None or ndvi is None or ndvi < 0:
            ds.append(None); continue
        hi, lo = a1 + b1 * ndvi, a2 + b2 * ndvi
        ds.append(round(min(1.0, max(0.0, (lst - lo) / (hi - lo))), 4) if hi > lo else None)
    _TVDI[k] = (ds, {"tinh_duoc": True, "so_khoang": len(x), "dry_a": round(a1, 3), "dry_b": round(b1, 3), "dry_r2": r1 and round(r1, 3),
                     "wet_a": round(a2, 3), "wet_b": round(b2, 3), "wet_r2": r2 and round(r2, 3)})
    return _TVDI[k]


def _range_thang(thang, cuoi):
    """Khoảng p2–p98 của từng lớp trên cùng tháng của mọi năm (thang màu “giống nhau cho mọi năm”)."""
    qs = GridSnapshot.objects.filter(kind="thang", month=thang, year__lte=cuoi)
    k = (thang, cuoi, tuple(qs.values_list("id", flat=True)))
    if k not in _RANGE_THANG:
        cols = defaultdict(list)
        for cells in qs.values_list("cells", flat=True):
            for c in cells:
                for i, layer in ((2, "lst"), (3, "ndvi"), (4, "ndbi"), (5, "ndwi")):
                    if c[i] is not None:
                        cols[layer].append(c[i])
        _RANGE_THANG[k] = {l: [_pct(sorted(v), 0.02), _pct(sorted(v), 0.98)] for l, v in cols.items()}
        _RANGE_THANG[k]["tvdi"] = [0, 1]
    return _RANGE_THANG[k]


def luoi_thoi_gian(request):
    """Phần xử lý ?thang= / ?ngay= của /api/map/grid/ (gọi từ views.api_map_grid)."""
    if "ngay" in request.GET:
        d = _ngay(request)
        kind, year, month, date = "ngay", d.year, d.month, d
        nhan = f"ngày {d:%d/%m/%Y}"
    else:
        year = _so(request, "year", 2000, 2100)
        month = _so(request, "thang", 1, 12)
        kind, date = "thang", None
        nhan = f"tháng {month}/{year}"
    snap = GridSnapshot.objects.filter(kind=kind, year=year, month=month, date=date).first()
    den = tinh_trang_cap_nhat()["cap_nhat_den"]
    if not snap and not la_admin(request):
        # người dùng chỉ xem dữ liệu quản trị viên đã cập nhật, không tự kích hoạt tính toán trên GEE
        if dt.date(year, month, 1) > dt.date.today():
            return Response({"detail": f"{nhan.capitalize()} chưa diễn ra."}, status=404)
        dau_ky = date or dt.date(year, month, 1)
        sau = f" Dữ liệu hiện được cập nhật đến ngày {den:%d/%m/%Y}." if den and dau_ky > den else ""
        return Response({"detail": f"Quản trị viên chưa cập nhật dữ liệu {nhan}.{sau}", "chua_cap_nhat": True}, status=404)
    if not snap:
        if date and not DailyObservation.objects.filter(date=date).exists():
            return Response({"detail": f"Không có ảnh Landsat ngày {date:%d/%m/%Y}."}, status=404)
        if dt.date(year, month, 1) > dt.date.today():
            return Response({"detail": f"{nhan.capitalize()} chưa diễn ra."}, status=404)
        v = ltg.trang_thai(kind, year, month, date)
        if v and not v["dang_chay"] and v["loi"]:
            return Response({"detail": f"Không tính được lưới {nhan}: {v['loi']}"}, status=404)
        ltg.chay_nen(kind, year, month, date)
        return Response({"dang_tinh": True, "nhan": nhan,
                         "thong_bao": f"Đang tính lưới 1 km {nhan} từ Google Earth Engine (khoảng {'1–2 phút' if kind == 'thang' else '1 phút'}), trang sẽ tự hiện khi xong."},
                        status=202)
    tvdi, canh = _tvdi(snap)
    cells = [c + [tvdi[i] if tvdi else None] for i, c in enumerate(snap.cells)]   # vị trí 8: TVDI tính trên lưới 1 km của kỳ này
    return Response({
        "year": year, "ky": kind, "thang": month, "ngay": date.isoformat() if date else None, "nhan": nhan,
        "cell_m": 1000, "count": len(cells), "cells": cells,
        "lst_mean_year": snap.lst_mean, "n_images": snap.n_images, "valid_pct": snap.valid_pct,
        "range_all": _range_thang(month, max(year, nam_cuoi(request))) if kind == "thang" else None,
        "tinh_luc": snap.created_at.isoformat(),
        "tvdi_canh": canh,
        # tháng đang diễn ra mà quản trị viên mới cập nhật đến giữa tháng -> báo phần chưa cập nhật
        "ghi_chu": (f"Dữ liệu tháng này mới được quản trị viên cập nhật đến ngày {den:%d/%m/%Y}; các ngày sau chưa cập nhật."
                    if kind == "thang" and den and (year, month) == (den.year, den.month)
                    and den < min(dt.date.today(), dt.date(year, month, calendar.monthrange(year, month)[1])) else None),
    })


@api_view(["GET"])
def api_thoi_gian(request):
    """GET /api/map/thoi-gian/?year=2026&thang=11 — tháng đã có lưới của năm + các ngày có ảnh trong tháng."""
    year = _so(request, "year", 2000, 2100)
    thang = _so(request, "thang", 1, 12) if "thang" in request.GET else None
    co_thang = sorted(GridSnapshot.objects.filter(kind="thang", year=year).values_list("month", flat=True))
    ngay = []
    if thang:
        da_tinh = set(GridSnapshot.objects.filter(kind="ngay", year=year, month=thang).values_list("date", flat=True))
        theo_ngay = defaultdict(dict)
        for o in DailyObservation.objects.filter(date__year=year, date__month=thang).order_by("date"):
            theo_ngay[o.date][o.region] = o.valid_pct
        ngay = [{"ngay": d.isoformat(), "pct": v.get("all", 0),
                 "pct_tinh": {k: v[k] for k in v if k != "all"}, "da_tinh": d in da_tinh} for d, v in sorted(theo_ngay.items())]
    den = tinh_trang_cap_nhat()["cap_nhat_den"]
    return Response({"year": year, "thang": thang, "thang_da_tinh": co_thang, "ngay": ngay, "la_admin": la_admin(request),
                     "cap_nhat_den": den.isoformat() if den else None})


_THEO_THANG = {}


@api_view(["GET"])
def api_theo_thang(request):
    """GET /api/map/theo-thang/?scope=all|province:<ADM1>|district:<id> — trung bình các ô 1 km theo từng tháng của mọi năm."""
    scope = request.GET.get("scope", "all")
    cuoi = nam_cuoi(request)
    if scope == "all":
        chon = None
    elif scope.startswith("district:"):
        try:
            chon = {int(scope.split(":", 1)[1])}
        except ValueError:
            raise ValidationError({"detail": "scope không hợp lệ"})
    elif scope.startswith("province:"):
        chon = set(District.objects.filter(province=scope.split(":", 1)[1]).values_list("id", flat=True))
    else:
        raise ValidationError({"detail": "scope không hợp lệ"})
    qs = GridSnapshot.objects.filter(kind="thang", year__lte=cuoi)
    k = (scope, cuoi, tuple(qs.values_list("id", "created_at")))
    if k not in _THEO_THANG:
        rows = []
        for s in qs.order_by("year", "month"):
            tvdi, _ = _tvdi(s)
            cs = [c + [tvdi[j] if tvdi else None] for j, c in enumerate(s.cells) if chon is None or c[7] in chon]
            tb = {}
            for i, ten in ((2, "lst"), (3, "ndvi"), (4, "ndbi"), (5, "ndwi"), (8, "tvdi")):
                v = [c[i] for c in cs if c[i] is not None]
                tb[ten] = sum(v) / len(v) if v else None
            rows.append({"year": s.year, "month": s.month, **tb, "so_o": len(cs), "so_canh": s.n_images})
        _THEO_THANG[k] = rows
    return Response({"scope": scope, "series": _THEO_THANG[k],
                     "nguon": "Trung bình các ô 1 km (ảnh ghép trung vị các cảnh Landsat trong tháng, che mây theo pixel)"})
