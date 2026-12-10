"""Trang "Dữ liệu 2026": (1) năm 2026 thay đổi kết quả phân tích 2020–2025 thế nào,
(2) cập nhật dữ liệu thực tế theo từng ngày có ảnh Landsat (Google Earth Engine)."""
import statistics as st
from collections import defaultdict

from django.conf import settings
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from . import cap_nhat
from .quyen import ChiQuanTri, la_admin, tinh_trang_cap_nhat
from rest_framework.decorators import permission_classes
from .models import (PROVINCE_VI, DailyObservation, DistrictYearStat, TVDIZone, UpdateLog, UTFVIZone,
                     YearlyMetric)

NAM_GOC = list(range(2020, 2026))     # giai đoạn phân tích chính
NAM_MOI = 2026
VUNG = {"all": "Toàn vùng", **PROVINCE_VI}


@ensure_csrf_cookie
def du_lieu_2026_view(request):
    return render(request, "dashboard/du_lieu_2026.html", {"vung": VUNG, "nguong": settings.NGUONG_DU_LIEU_PCT,
                                                           "la_admin": la_admin(request), **tinh_trang_cap_nhat()})


# ------------------------------------------------------------------ (1) tác động của năm 2026
def _hoi_quy(xs, ys):
    """Bình phương tối thiểu bậc 1 (giống LinearRegression của notebook mục 11). Trả về (hệ số góc, hệ số chặn)."""
    mx, my = st.fmean(xs), st.fmean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return b, my - b * mx


def _so_sanh(chuoi):
    """chuoi: {năm: giá trị}. So sánh giai đoạn 2020–2025 với 2020–2026."""
    goc = [(y, chuoi[y]) for y in NAM_GOC if chuoi.get(y) is not None]
    v26 = chuoi.get(NAM_MOI)
    if len(goc) < 3 or v26 is None:
        return None
    full = goc + [(NAM_MOI, v26)]
    xg, yg = zip(*goc)
    xf, yf = zip(*full)
    bg, ag = _hoi_quy(xg, yg)
    bf, af = _hoi_quy(xf, yf)
    tb_goc, sd_goc = st.fmean(yg), st.stdev(yg)
    return {
        "tb_goc": tb_goc, "tb_full": st.fmean(yf), "gia_tri_2026": v26,
        "min_goc": min(yg), "max_goc": max(yg), "nam_min": xg[yg.index(min(yg))], "nam_max": xg[yg.index(max(yg))],
        "z_2026": (v26 - tb_goc) / sd_goc if sd_goc else None,
        "xu_huong_goc": bg, "xu_huong_full": bf,
        "du_bao_2026_tu_goc": ag + bg * NAM_MOI,           # mô hình học 2020–2025 đoán 2026
        "du_bao_2030_goc": ag + bg * 2030, "du_bao_2030_full": af + bf * 2030,
        "chuoi": [{"nam": y, "gia_tri": v} for y, v in full],
    }


def _ti_le_muc(model, ten_muc, bo_qua=("Không có dữ liệu",)):
    """% diện tích (trên phần có dữ liệu) thuộc các mức ten_muc, theo năm."""
    tong, chon = defaultdict(float), defaultdict(float)
    for z in model.objects.all():
        if z.class_name in bo_qua:
            continue
        tong[z.year] += z.area_km2
        if z.class_name in ten_muc:
            chon[z.year] += z.area_km2
    return {y: chon[y] / tong[y] * 100 for y in tong if tong[y]}


@api_view(["GET"])
def api_tac_dong_2026(request):
    ym = {m.year: m for m in YearlyMetric.objects.all()}
    chi_so = [
        ("lst", "Nhiệt độ bề mặt LST", "°C", 2, "avg_lst"), ("ndvi", "Chỉ số cây xanh NDVI", "", 3, "avg_ndvi"),
        ("ndbi", "Chỉ số bê tông NDBI", "", 3, "avg_ndbi"), ("ndwi", "Chỉ số nước NDWI", "", 3, "avg_ndwi"),
        ("tvdi", "Chỉ số khô hạn TVDI", "", 3, "avg_tvdi"),
        ("r_ndbi", "Tương quan r (LST ~ NDBI)", "", 2, "r_lst_ndbi"), ("r_ndvi", "Tương quan r (LST ~ NDVI)", "", 2, "r_lst_ndvi"),
    ]
    bang = []
    for key, ten, dv, dp, truong in chi_so:
        kq = _so_sanh({y: getattr(m, truong) for y, m in ym.items()})
        if kq:
            bang.append({"key": key, "ten": ten, "don_vi": dv, "dp": dp, **kq})
    dien_tich = []
    for key, ten, model, muc in [("utfvi_nt", "Diện tích đảo nhiệt “Nghiêm trọng” (UTFVI > 0,020)", UTFVIZone, ("Nghiêm trọng",)),
                                 ("utfvi_khong", "Diện tích “Không có đảo nhiệt” (UTFVI < 0)", UTFVIZone, ("Không UHI",)),
                                 ("tvdi_kho", "Diện tích khô + rất khô (TVDI ≥ 0,6)", TVDIZone, ("Khô", "Rất khô"))]:
        kq = _so_sanh(_ti_le_muc(model, muc))
        if kq:
            dien_tich.append({"key": key, "ten": ten, "don_vi": "%", "dp": 1, **kq})

    # Quận/huyện: xếp hạng nóng nhất theo LST trung bình 2020–2025 và 2020–2026, mức lệch của năm 2026
    theo_quan = defaultdict(dict)
    ten_quan = {}
    for s in DistrictYearStat.objects.select_related("district"):
        if s.lst is not None:
            theo_quan[s.district_id][s.year] = s.lst
            ten_quan[s.district_id] = (s.district.name_vi, PROVINCE_VI.get(s.district.province, s.district.province))
    quan = []
    for did, c in theo_quan.items():
        goc = [c[y] for y in NAM_GOC if y in c]
        if len(goc) < 3 or NAM_MOI not in c:
            continue
        quan.append({"ten": ten_quan[did][0], "tinh": ten_quan[did][1], "tb_goc": st.fmean(goc),
                     "tb_full": st.fmean(goc + [c[NAM_MOI]]), "gia_tri_2026": c[NAM_MOI], "lech_2026": c[NAM_MOI] - st.fmean(goc)})
    for i, q in enumerate(sorted(quan, key=lambda q: -q["tb_goc"]), 1):
        q["hang_goc"] = i
    for i, q in enumerate(sorted(quan, key=lambda q: -q["tb_full"]), 1):
        q["hang_full"] = i
    quan.sort(key=lambda q: q["hang_goc"])
    doi_hang = sum(1 for q in quan if q["hang_goc"] != q["hang_full"])
    top10_goc = {q["ten"] for q in quan if q["hang_goc"] <= 10}
    top10_full = {q["ten"] for q in quan if q["hang_full"] <= 10}
    return Response({
        "giai_doan_goc": f"{NAM_GOC[0]}–{NAM_GOC[-1]}", "nam_moi": NAM_MOI,
        "chi_so": bang, "dien_tich": dien_tich,
        "quan_huyen": quan, "so_quan_doi_hang": doi_hang,
        "top10_vao": sorted(top10_full - top10_goc), "top10_ra": sorted(top10_goc - top10_full),
    })


# ------------------------------------------------------------------ (2) quan trắc theo ngày + cập nhật
def _trang_thai(request=None):
    nk = UpdateLog.objects.order_by("-started_at").first()
    ok = UpdateLog.objects.filter(status="xong").order_by("-started_at").first()
    moi_nhat = DailyObservation.objects.order_by("-date").values_list("date", flat=True).first()
    tg = lambda t: t.isoformat() if t else None
    return {
        "dang_chay": cap_nhat.TIEN_DO["dang_chay"], "buoc": cap_nhat.TIEN_DO["buoc"],
        "xong": cap_nhat.TIEN_DO["xong"], "tong": cap_nhat.TIEN_DO["tong"],
        "lan_gan_nhat": None if not nk else {
            "bat_dau": tg(nk.started_at), "ket_thuc": tg(nk.finished_at), "trang_thai": nk.status, "nguon": nk.trigger,
            "tu": tg(nk.date_from), "den": tg(nk.date_to), "so_ngay": nk.n_dates, "so_ngay_moi": nk.n_new, "ghi_chu": nk.message,
            "id": nk.id, "chi_tiet": cap_nhat.chi_tiet_nhat_ky(nk) if la_admin(request) else None},
        "lan_thanh_cong": tg(ok.finished_at) if ok else None,
        "ngay_anh_moi_nhat": tg(moi_nhat),
        "so_ngay_2026": DailyObservation.objects.filter(date__year=NAM_MOI, region="all").count(),
        "tu_dong": settings.CAP_NHAT_TU_DONG, "moi_gio": settings.CAP_NHAT_MOI_GIO,
        "la_admin": la_admin(request) if request else False,
        "nhat_ky": [{"bat_dau": tg(n.started_at), "trang_thai": n.status, "nguon": n.trigger, "so_ngay": n.n_dates,
                     "so_ngay_moi": n.n_new, "tu": tg(n.date_from), "den": tg(n.date_to)}
                    for n in UpdateLog.objects.order_by("-started_at")[:5]],
    }


@api_view(["GET"])
def api_quan_trac_ngay(request):
    vung = request.GET.get("region", "Ho Chi Minh City")
    if vung not in VUNG:
        raise ValidationError({"detail": "Khu vực không hợp lệ (all hoặc tên tỉnh cũ theo GAUL)."})
    nguong = settings.NGUONG_DU_LIEU_PCT
    rows = list(DailyObservation.objects.filter(region=vung).order_by("date"))
    # Mốc so sánh: trung bình theo tháng của các ngày đáng tin cậy 2020–2025
    goc = defaultdict(list)
    for r in rows:
        if NAM_GOC[0] <= r.date.year <= NAM_GOC[-1] and r.valid_pct >= nguong and r.lst is not None:
            goc[r.date.month].append(r.lst)
    moc = {m: {"lst_tb": st.fmean(v), "lst_min": min(v), "lst_max": max(v), "so_ngay": len(v)} for m, v in sorted(goc.items())}
    diem = []
    thang_2026 = defaultdict(list)
    for r in rows:
        if r.date.year != NAM_MOI:
            continue
        tin_cay = r.valid_pct >= nguong and r.lst is not None
        m = moc.get(r.date.month)
        diem.append({"ngay": r.date.isoformat(), "lst": r.lst, "lst_p90": r.lst_p90, "ndvi": r.ndvi, "ndbi": r.ndbi, "ndwi": r.ndwi,
                     "pct": r.valid_pct, "may": r.cloud_cover, "so_canh": len(r.scenes), "ve_tinh": sorted({s[:4] for s in r.scenes}),
                     "tin_cay": tin_cay, "moc_thang": m["lst_tb"] if m else None,
                     "lech": (r.lst - m["lst_tb"]) if (tin_cay and m) else None})
        if tin_cay:
            thang_2026[r.date.month].append(r.lst)
    theo_thang = [{"thang": t, "lst_2026": st.fmean(thang_2026[t]) if thang_2026.get(t) else None,
                   "so_ngay_2026": len(thang_2026.get(t, [])),
                   "lst_goc": moc[t]["lst_tb"] if t in moc else None, "so_ngay_goc": moc[t]["so_ngay"] if t in moc else 0}
                  for t in range(1, 13)]
    return Response({"region": vung, "ten": VUNG[vung], "nguong": nguong, "diem": diem, "theo_thang": theo_thang,
                     "co_moc": bool(moc), "trang_thai": _trang_thai(request)})


@api_view(["GET"])
def api_trang_thai_cap_nhat(request):
    return Response(_trang_thai(request))


@api_view(["POST"])
@permission_classes([ChiQuanTri])   # người dùng thường nhận 403: chỉ quản trị viên được cập nhật dữ liệu
def api_cap_nhat_ngay(request):
    da_chay = cap_nhat.chay_nen("nut")
    return Response({"bat_dau": da_chay, "thong_bao": "Đã bắt đầu cập nhật." if da_chay else "Đang có một lần cập nhật chạy, vui lòng đợi.",
                     **_trang_thai(request)}, status=202 if da_chay else 409)


# ------------------------------------------------------------------ vận hành dữ liệu (chỉ quản trị viên, trang /admin/)
@api_view(["GET", "POST"])
@permission_classes([ChiQuanTri])
def api_luoi_con_thieu(request):
    """GET: số lưới tháng/ngày đã có và còn thiếu + tiến độ. POST: bắt đầu tính phần còn thiếu trong luồng nền."""
    from . import luoi_thoi_gian as ltg
    bat_dau = ltg.tinh_con_thieu_nen() if request.method == "POST" else None
    thang, ngay = ltg.viec_con_thieu()
    from .models import GridSnapshot
    return Response({"bat_dau": bat_dau, "thang_thieu": len(thang), "ngay_thieu": len(ngay),
                     "thang_co": GridSnapshot.objects.filter(kind="thang").count(), "ngay_co": GridSnapshot.objects.filter(kind="ngay").count(),
                     "tien_do": ltg.TIEN_DO_LUOI})
