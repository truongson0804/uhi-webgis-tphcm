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
}
vn = lambda n, dp=0: (f"{n:,.{dp}f}".replace(",", "_").replace(".", ",").replace("_", ".")).replace("-", "−")


@register.simple_tag
def uhi_tom_tat():
    hoa_dau = lambda s: s[:1].upper() + s[1:]   # không dùng capitalize() vì làm mất chữ hoa của LST, UTFVI, GAUL
    bang = []
    for m in apps.get_app_config("dashboard").get_models():
        name = m._meta.model_name
        bang.append({"ten": hoa_dau(str(m._meta.verbose_name_plural)), "so_dong": m.objects.count(), "mo_ta": MO_TA.get(name, ""),
                     "url": reverse(f"admin:dashboard_{name}_changelist"), "url_them": reverse(f"admin:dashboard_{name}_add")})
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
        "chi_so": [{"nam": m.year, "lst": vn(m.avg_lst, 2), "ndvi": vn(m.avg_ndvi, 3), "tvdi": vn(m.avg_tvdi, 3) if m.avg_tvdi is not None else "—",
                    "r": vn(m.r_lst_ndbi, 2) if m.r_lst_ndbi is not None else "—",
                    "url": reverse("admin:dashboard_yearlymetric_change", args=[m.pk])} for m in nam],
    }
