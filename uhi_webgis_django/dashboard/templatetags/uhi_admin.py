"""Thẻ template cho trang chủ quản trị: tóm tắt dữ liệu đang có trong CSDL."""
from django import template
from django.apps import apps
from django.urls import reverse

from dashboard.models import District, GridCell, YearlyMetric

register = template.Library()

# Mô tả ngắn từng bảng (hiển thị trên thẻ ở trang chủ quản trị)
MO_TA = {
    "region": "Ranh giới vùng nghiên cứu (đa giác) và diện tích",
    "yearlymetric": "LST, NDVI, NDBI, NDWI, TVDI trung bình và hệ số r theo năm",
    "utfvizone": "Diện tích 6 mức cường độ đảo nhiệt theo năm",
    "tvdizone": "Diện tích 5 mức khô hạn theo năm",
    "urbanizationforecast": "Tỉ lệ đô thị hoá quan trắc và mô phỏng Markov",
    "heatsamplepoint": "Điểm ảnh 100 m lấy mẫu ngẫu nhiên, kèm số ảnh hợp lệ",
    "district": "38 quận/huyện FAO GAUL 2015 (đa giác)",
    "districtyearstat": "Trung bình các chỉ số của từng quận/huyện theo năm",
    "gridcell": "Ô lưới 1 km: các chỉ số, tỉ lệ dữ liệu, quận/huyện",
    "lstforecast": "Dự báo LST toàn vùng 2027–2030",
    "forecastbacktest": "Kiểm định ngược năm 2026 của hai mô hình",
    "forecastseries": "Dự báo và kiểm định theo chỉ số và khu vực",
    "dailyobservation": "Quan trắc theo từng ngày có ảnh Landsat (cập nhật tự động từ GEE)",
    "updatelog": "Nhật ký các lần cập nhật dữ liệu từ Google Earth Engine",
    "gridsnapshot": "Lưới ô 1 km theo tháng / theo ngày chụp (tính từ GEE)",
    "userprofile": "Hồ sơ người dùng đăng ký: khu vực quan tâm",
    "savedmap": "Bản đồ người dùng đã lưu (chỉ số, khu vực, thời gian)",
}
vn = lambda n, dp=0: (f"{n:,.{dp}f}".replace(",", "_").replace(".", ",").replace("_", ".")).replace("-", "−")


@register.simple_tag
def uhi_tom_tat():
    hoa_dau = lambda s: s[:1].upper() + s[1:]   # không dùng capitalize() vì làm mất chữ hoa của LST, UTFVI, GAUL
    bang = []
    for m in apps.get_app_config("dashboard").get_models():
        name = m._meta.model_name
        bang.append({"ten": hoa_dau(str(m._meta.verbose_name_plural)), "so_dong": m.objects.count(), "mo_ta": MO_TA.get(name, ""),
                     "url": reverse(f"admin:dashboard_{name}_changelist")})
    from dashboard.admin import NHOM_BANG
    nhom_cua = {m: ten for ten, ds in NHOM_BANG for m in ds}
    for b, m in zip(bang, apps.get_app_config("dashboard").get_models()):
        b["loai"], b["nguon"] = NGUON.get(m._meta.model_name, ("khac", ""))
        b["nhom"] = nhom_cua.get(m._meta.model_name, "Khác")
    bang.sort(key=lambda b: -b["so_dong"])
    lon_nhat = bang[0]["so_dong"] if bang else 1
    for b in bang:
        b["hien_thi"] = vn(b["so_dong"])
        b["ti_le"] = max(1, round(b["so_dong"] / lon_nhat * 100))
    nam = list(YearlyMetric.objects.order_by("year"))
    return {
        "bang": bang,
        "tong": vn(sum(b["so_dong"] for b in bang)),
        "nam": f"{nam[0].year}–{nam[-1].year}" if nam else "chưa có",
        "so_nam": len(nam),
        "so_quan": District.objects.count(),
        "o_moi_nam": vn(GridCell.objects.filter(year=nam[-1].year).count()) if nam else "0",
        "nguon_tong": [(ten, sum(b["so_dong"] for b in bang if b["loai"] == k)) for k, ten in
                       (("notebook", "Kết quả notebook"), ("gee", "Cập nhật từ GEE"), ("nguoidung", "Người dùng web"))],
        "bieu_do": {"nam": [m.year for m in nam], "lst": [round(m.avg_lst, 2) for m in nam], "ndvi": [round(m.avg_ndvi, 3) for m in nam],
                    "tvdi": [round(m.avg_tvdi, 3) if m.avg_tvdi is not None else None for m in nam]},
        "chi_so": [{"nam": m.year, "lst": vn(m.avg_lst, 2), "ndvi": vn(m.avg_ndvi, 3), "tvdi": vn(m.avg_tvdi, 3) if m.avg_tvdi is not None else "—",
                    "r": vn(m.r_lst_ndbi, 2) if m.r_lst_ndbi is not None else "—",
                    "url": reverse("admin:dashboard_yearlymetric_change", args=[m.pk])} for m in nam],
    }


@register.simple_tag
def uhi_van_hanh():
    """Số liệu vận hành cho trang chủ quản trị: cập nhật GEE, độ phủ lưới tháng/ngày, người dùng."""
    import datetime as dt
    from collections import Counter

    from django.contrib.auth.models import User
    from django.utils import timezone

    from dashboard.luoi_thoi_gian import viec_con_thieu
    from dashboard.models import PROVINCE_VI, DailyObservation, GridSnapshot, SavedMap, UpdateLog, UserProfile
    from dashboard.quyen import tinh_trang_cap_nhat

    tt = tinh_trang_cap_nhat()
    thang_thieu, ngay_thieu = viec_con_thieu()
    thang_co, ngay_co = GridSnapshot.objects.filter(kind="thang").count(), GridSnapshot.objects.filter(kind="ngay").count()
    nd = User.objects.filter(is_staff=False)
    ten_kv = {d.id: d.name_vi for d in District.objects.all()}
    def nhan(kv):
        if kv.startswith("district:"):
            return ten_kv.get(int(kv[9:]), kv)
        if kv.startswith("province:"):
            return PROVINCE_VI.get(kv[9:], kv)
        return "Toàn vùng"
    pho_bien = Counter(UserProfile.objects.filter(user__is_staff=False).values_list("khu_vuc", flat=True)).most_common(3)
    pct = lambda a, b: round(a / b * 100) if b else 0
    return {
        "cap_nhat_den": tt["cap_nhat_den"], "cap_nhat_luc": tt["cap_nhat_luc"],
        "so_ngay_2026": DailyObservation.objects.filter(region="all", date__year=2026).count(),
        "nhat_ky": list(UpdateLog.objects.order_by("-started_at")[:4]),
        "thang_co": thang_co, "thang_tong": thang_co + len(thang_thieu), "thang_pct": pct(thang_co, thang_co + len(thang_thieu)),
        "ngay_co": ngay_co, "ngay_tong": ngay_co + len(ngay_thieu), "ngay_pct": pct(ngay_co, ngay_co + len(ngay_thieu)),
        "nd_tong": nd.count(), "nd_moi": nd.filter(date_joined__gte=timezone.now() - dt.timedelta(days=7)).count(),
        "ban_do": SavedMap.objects.count(), "pho_bien": [(nhan(k), n) for k, n in pho_bien],
        "nd_gan_day": list(nd.order_by("-date_joined")[:5]),
        "hoat_dong": _hoat_dong(nd),
    }


def _hoat_dong(nd):
    """Dòng thời gian hoạt động gần đây: lần cập nhật GEE, người dùng mới, bản đồ được lưu (lấy từ CSDL)."""
    from dashboard.models import SavedMap, UpdateLog
    kieu = {"nut": "nút bấm", "lich": "lịch tự động", "lenh": "lệnh"}
    ds = [{"loai": "loi" if u.status == "loi" else "gee", "luc": u.started_at, "url": f"/admin/dashboard/updatelog/{u.pk}/change/",
           "tieu_de": "Cập nhật dữ liệu từ GEE" + (" — lỗi" if u.status == "loi" else " — đang chạy" if u.status == "dang_chay" else ""),
           "mo_ta": f"{u.n_dates} ngày có ảnh, {u.n_new} ngày mới · {kieu.get(u.trigger, u.trigger)}"} for u in UpdateLog.objects.order_by("-started_at")[:6]]
    ds += [{"loai": "nd", "luc": u.date_joined, "tieu_de": "Người dùng mới đăng ký", "mo_ta": u.username} for u in nd.order_by("-date_joined")[:4]]
    ds += [{"loai": "bd", "luc": b.created_at, "tieu_de": "Bản đồ được lưu", "mo_ta": f"{b.user.username} · {b.ten}"}
           for b in SavedMap.objects.select_related("user").order_by("-created_at")[:4]]
    return sorted(ds, key=lambda x: x["luc"], reverse=True)[:6]


NGUON = {
    **dict.fromkeys(["region", "yearlymetric", "utfvizone", "tvdizone", "urbanizationforecast", "heatsamplepoint", "district",
                     "districtyearstat", "gridcell", "lstforecast", "forecastbacktest", "forecastseries"], ("notebook", "Nạp từ notebook (load_uhi_data)")),
    **dict.fromkeys(["dailyobservation", "gridsnapshot", "updatelog"], ("gee", "Cập nhật từ Google Earth Engine")),
    **dict.fromkeys(["user", "userprofile", "savedmap", "group"], ("nguoidung", "Tài khoản đăng ký trên web")),
}
MO_TA.update({"user": "Tài khoản quản trị viên và người dùng đăng ký ở /dang-ky/", "group": "Nhóm phân quyền tài khoản"})


@register.simple_tag
def uhi_mo_ta_bang(opts, cl=None):
    """Thẻ giới thiệu đầu trang danh sách: mô tả, nguồn dữ liệu, số dòng."""
    name = opts.model_name
    loai, nguon = NGUON.get(name, ("khac", ""))
    return {"ten": str(opts.verbose_name_plural)[:1].upper() + str(opts.verbose_name_plural)[1:], "mo_ta": MO_TA.get(name, ""),
            "loai": loai, "nguon": nguon, "tong": vn(cl.full_result_count) if cl else None,
            "loc": vn(cl.result_count) if cl and cl.result_count != cl.full_result_count else None,
            "chi_xem": loai in ("notebook", "gee")}
