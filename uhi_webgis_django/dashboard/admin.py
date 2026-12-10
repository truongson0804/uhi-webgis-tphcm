from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from django.contrib.gis.forms.widgets import OSMWidget
from django.utils.html import format_html

from .models import (
    PROVINCE_VI, Region, YearlyMetric, UTFVIZone, UrbanizationForecast, HeatSamplePoint,
    District, DistrictYearStat, GridCell, LSTForecast, ForecastBacktest, ForecastSeries, TVDIZone,
    DailyObservation, UpdateLog, GridSnapshot, UserProfile, SavedMap,
)

admin.site.site_header = "Quản trị dữ liệu WebGIS đảo nhiệt TP.HCM"
admin.site.site_title = "Quản trị WebGIS đảo nhiệt"
admin.site.index_title = "Dữ liệu trong cơ sở dữ liệu PostgreSQL/PostGIS"
admin.site.site_url = "/"
admin.site.empty_value_display = "—"


def so(field, dp, label):
    """Cột số làm tròn dp chữ số, dấu phẩy thập phân (giá trị gốc trong CSDL giữ nguyên độ chính xác)."""
    @admin.display(description=label, ordering=field)
    def cot(obj):   # hàm độc lập trong list_display được Django gọi với một tham số (bản ghi)
        v = getattr(obj, field)
        return None if v is None else f"{v:.{dp}f}".replace(".", ",").replace("-", "−")
    cot.__name__ = f"so_{field}"
    return cot


def _swatch(color, text):
    """Ô màu nhỏ + tên mức (dùng cho bảng UTFVI, TVDI)."""
    return format_html('<span style="display:inline-block;width:12px;height:12px;border-radius:3px;'
                       'background:{};margin-right:6px;vertical-align:-1px"></span>{}', color, text)


class TinhCuFilter(admin.SimpleListFilter):
    """Lọc theo tỉnh cũ, hiển thị tên tiếng Việt thay cho tên GAUL."""
    title = "tỉnh cũ"
    parameter_name = "tinh"
    field_path = "district__province"

    def lookups(self, request, model_admin):
        return list(PROVINCE_VI.items())

    def queryset(self, request, queryset):
        return queryset.filter(**{self.field_path: self.value()}) if self.value() else queryset


class TinhCuDistrictFilter(TinhCuFilter):
    field_path = "province"


class _KhongThemTay:
    """Dữ liệu nạp từ notebook (load_uhi_data) hoặc cập nhật từ GEE -> không thêm bản ghi bằng tay trên trang quản trị."""
    show_facets = admin.ShowFacets.NEVER
    list_per_page = 50

    def has_add_permission(self, request):
        return False


class BaseAdmin(_KhongThemTay, admin.ModelAdmin):
    pass


class BanDoEsri(OSMWidget):
    """Bản đồ trong form sửa hình học: nền Esri (máy chủ OpenStreetMap chặn ứng dụng tải ô bản đồ -> lỗi 403), mở sẵn ở TP.HCM."""
    template_name = "gis/openlayers-esri.html"
    default_lon, default_lat, default_zoom = 106.75, 10.80, 9


class BaseGISAdmin(_KhongThemTay, GISModelAdmin):
    gis_widget = BanDoEsri


# ---------------- Thanh bên: gom các bảng thành nhóm theo ý nghĩa (thay cho 1 danh sách dài theo app)
NHOM_BANG = [
    ("Kết quả phân tích theo năm", ["yearlymetric", "utfvizone", "tvdizone", "districtyearstat", "urbanizationforecast"]),
    ("Không gian: vùng, quận/huyện, lưới, điểm", ["region", "district", "gridcell", "heatsamplepoint"]),
    ("Dự báo và kiểm định", ["lstforecast", "forecastbacktest", "forecastseries"]),
    ("Cập nhật từ Google Earth Engine", ["dailyobservation", "gridsnapshot", "updatelog"]),
    ("Người dùng web", ["user", "userprofile", "savedmap", "group"]),
]
_get_app_list_goc = admin.AdminSite.get_app_list


def _get_app_list(self, request, app_label=None):
    apps = _get_app_list_goc(self, request, app_label)
    if app_label:   # trang của một app: giữ nguyên
        return apps
    theo_ten = {m["object_name"].lower(): (a, m) for a in apps for m in a["models"]}
    nhom, da_dung = [], set()
    for ten, ds in NHOM_BANG:
        ms = [theo_ten[k] for k in ds if k in theo_ten]
        if ms:
            a0 = ms[0][0]
            nhom.append({**a0, "name": ten, "models": [m for _, m in ms]})
            da_dung.update(k for k in ds if k in theo_ten)
    con_lai = [m for k, (a, m) in theo_ten.items() if k not in da_dung]
    if con_lai:
        nhom.append({**apps[0], "name": "Khác", "models": con_lai})
    return nhom


admin.AdminSite.get_app_list = _get_app_list


@admin.register(Region)
class RegionAdmin(BaseGISAdmin):
    list_display = ("name", so("area_km2", 1, "diện tích (km²)"))


@admin.register(YearlyMetric)
class YearlyMetricAdmin(BaseAdmin):
    list_display = ("year", so("avg_lst", 2, "LST TB (°C)"), so("avg_ndvi", 3, "NDVI TB"), so("avg_ndbi", 3, "NDBI TB"),
                    so("avg_ndwi", 3, "NDWI TB"), so("avg_tvdi", 3, "TVDI TB"), so("r_lst_ndbi", 3, "r (LST ~ NDBI)"),
                    so("r_lst_ndvi", 3, "r (LST ~ NDVI)"), "corr_n_points")
    ordering = ("year",)
    fieldsets = (
        (None, {"fields": ("region", "year", "heatmap_image")}),
        ("Chỉ số trung bình toàn vùng", {"fields": ("avg_lst", "avg_ndvi", "avg_ndbi", "avg_ndwi")}),
        ("Tương quan Pearson", {"fields": ("r_lst_ndbi", "r_lst_ndvi", "corr_n_points")}),
        ("Chỉ số khô hạn TVDI", {"fields": ("avg_tvdi", ("tvdi_dry_a", "tvdi_dry_b", "tvdi_dry_r2"), ("tvdi_wet_a", "tvdi_wet_b", "tvdi_wet_r2"))}),
    )


class ZoneAdmin(BaseAdmin):
    list_display = ("year", "muc", so("area_km2", 1, "diện tích (km²)"), "order")
    list_filter = ("year",)
    ordering = ("year", "order")

    @admin.display(description="mức", ordering="order")
    def muc(self, obj):
        return _swatch(obj.color_hex, obj.class_name)


admin.site.register(UTFVIZone, ZoneAdmin)
admin.site.register(TVDIZone, ZoneAdmin)


@admin.register(UrbanizationForecast)
class UrbanizationForecastAdmin(BaseAdmin):
    list_display = ("year", so("urban_ratio_percent", 2, "tỉ lệ đô thị (%)"), "is_forecast")
    list_filter = ("is_forecast",)


@admin.register(HeatSamplePoint)
class HeatSamplePointAdmin(BaseGISAdmin):
    list_display = ("year", "district", so("lst", 2, "LST (°C)"), so("ndvi", 3, "NDVI"), so("ndbi", 3, "NDBI"), "n_obs")
    list_filter = ("year", TinhCuFilter)
    search_fields = ("district__name_vi",)
    list_select_related = ("district",)
    list_per_page = 50


@admin.register(District)
class DistrictAdmin(BaseGISAdmin):
    list_display = ("name_vi", "name_gaul", "tinh", "code")
    list_filter = (TinhCuDistrictFilter,)
    search_fields = ("name_vi", "name_gaul")

    @admin.display(description="tỉnh cũ", ordering="province")
    def tinh(self, obj):
        return PROVINCE_VI.get(obj.province, obj.province)


@admin.register(DistrictYearStat)
class DistrictYearStatAdmin(BaseAdmin):
    list_display = ("district", "year", so("lst", 2, "LST (°C)"), so("ndvi", 3, "NDVI"), so("ndbi", 3, "NDBI"),
                    so("ndwi", 3, "NDWI"), so("tvdi", 3, "TVDI"))
    list_filter = ("year", TinhCuFilter)
    search_fields = ("district__name_vi",)
    list_select_related = ("district",)
    ordering = ("year", "-lst")


@admin.register(GridCell)
class GridCellAdmin(BaseGISAdmin):
    list_display = ("year", "district", so("lst", 2, "LST (°C)"), so("ndvi", 3, "NDVI"), so("ndbi", 3, "NDBI"),
                    so("ndwi", 3, "NDWI"), so("tvdi", 3, "TVDI"), so("coverage", 2, "tỉ lệ có dữ liệu"))
    list_filter = ("year", TinhCuFilter)
    search_fields = ("district__name_vi",)
    list_select_related = ("district",)
    list_per_page = 50


@admin.register(LSTForecast)
class LSTForecastAdmin(BaseAdmin):
    list_display = ("year", so("lst_linear", 2, "LST tuyến tính (°C)"), so("lst_poly", 2, "LST đa thức (°C)"),
                    so("r2_linear", 3, "R² tuyến tính"), so("r2_poly", 3, "R² đa thức"))


@admin.register(ForecastBacktest)
class ForecastBacktestAdmin(BaseAdmin):
    list_display = ("mo_hinh", "train_years", so("pred_2026", 2, "dự báo 2026"), so("actual_2026", 2, "quan trắc 2026"), so("error", 2, "sai số"))

    @admin.display(description="mô hình", ordering="model")
    def mo_hinh(self, obj):
        return {"tuyen_tinh": "Tuyến tính", "da_thuc_bac_2": "Đa thức bậc 2"}.get(obj.model, obj.model)


@admin.register(ForecastSeries)
class ForecastSeriesAdmin(BaseAdmin):
    list_display = ("scope_name", "index", so("r2_linear", 3, "R² tuyến tính"), so("r2_poly", 3, "R² đa thức"),
                    so("bt_pred_linear", 3, "kiểm định: tuyến tính"), so("bt_pred_poly", 3, "kiểm định: đa thức"), so("actual_2026", 3, "quan trắc 2026"))
    list_filter = ("index",)
    search_fields = ("scope_name",)


class VungDailyFilter(admin.SimpleListFilter):
    title = "khu vực"
    parameter_name = "vung"

    def lookups(self, request, model_admin):
        return [("all", "Toàn vùng"), *PROVINCE_VI.items()]

    def queryset(self, request, qs):
        return qs.filter(region=self.value()) if self.value() else qs


@admin.register(DailyObservation)
class DailyObservationAdmin(BaseAdmin):
    list_display = ("date", "khu_vuc", so("valid_pct", 1, "% có dữ liệu"), so("lst", 2, "LST TB (°C)"), so("lst_p90", 2, "LST P90 (°C)"),
                    so("ndvi", 3, "NDVI"), so("ndbi", 3, "NDBI"), so("ndwi", 3, "NDWI"), "fetched_at")
    list_filter = (VungDailyFilter,)
    date_hierarchy = "date"

    @admin.display(description="khu vực", ordering="region")
    def khu_vuc(self, obj):
        return PROVINCE_VI.get(obj.region, "Toàn vùng")


NGUON_CAP_NHAT = {"nut": "Nút bấm", "lich": "Lịch tự động", "lenh": "Lệnh"}


class TrangThaiCapNhatFilter(admin.SimpleListFilter):
    title = "trạng thái"
    parameter_name = "trang_thai"

    def lookups(self, request, model_admin):
        return [("xong", "Hoàn tất"), ("loi", "Lỗi"), ("dang_chay", "Đang chạy")]

    def queryset(self, request, qs):
        return qs.filter(status=self.value()) if self.value() else qs


class NguonCapNhatFilter(admin.SimpleListFilter):
    title = "nguồn kích hoạt"
    parameter_name = "nguon"

    def lookups(self, request, model_admin):
        return list(NGUON_CAP_NHAT.items())

    def queryset(self, request, qs):
        return qs.filter(trigger=self.value()) if self.value() else qs


@admin.register(UpdateLog)
class UpdateLogAdmin(BaseAdmin):
    list_display = ("started_at", "finished_at", "nguon", "trang_thai", "date_from", "date_to", "n_dates", "n_new")
    list_filter = (TrangThaiCapNhatFilter, NguonCapNhatFilter)

    fields = ("started_at", "finished_at", "nguon", "trang_thai", "date_from", "date_to", "n_dates", "n_new", "message", "bang_chi_tiet")
    readonly_fields = fields   # nhật ký chỉ để xem

    def has_change_permission(self, request, obj=None):
        return False

    @admin.display(description="chi tiết từng ngày chụp")
    def bang_chi_tiet(self, o):
        from django.utils.html import format_html_join, mark_safe
        from .cap_nhat import chi_tiet_nhat_ky
        c = chi_tiet_nhat_ky(o)
        nhan = {"moi": ("#DCFCE7", "#166534", "Ngày mới"), "doi": ("#FEF3C7", "#92400E", "Cập nhật lại"),
                "giu": ("#F1F5F9", "#64748B", "Không đổi"), "lay": ("#F1F5F9", "#64748B", "Đã lấy")}
        so = lambda v, dp: "—" if v is None else f"{v:,.{dp}f}".replace(",", " ").replace(".", ",")
        def dong(x):
            n = nhan.get(x["trang_thai"], ("#F1F5F9", "#64748B", x["trang_thai"]))
            cu = f" (trước {so(x['lst_cu'], 2)})" if x.get("lst_cu") is not None else ""
            return (x["ngay"][8:10] + "/" + x["ngay"][5:7] + "/" + x["ngay"][:4], n[0], n[1], n[2], so(x["valid_pct"], 1),
                    so(x["lst"], 2) + cu, so(x["ndvi"], 3), so(x["ndbi"], 3), so(x["ndwi"], 3), x["so_canh"])
        if not c["ngay"]:
            return "Không có ngày chụp nào trong khoảng này."
        th = "".join(f'<th style="text-align:{"left" if i < 2 else "right"}">{t}</th>' for i, t in enumerate(
            ["Ngày chụp", "Trạng thái", "% có dữ liệu", "LST °C", "NDVI", "NDBI", "NDWI", "Số cảnh"]))
        rows = format_html_join("", '<tr><td><b>{}</b></td><td><span style="background:{};color:{};padding:2px 8px;border-radius:4px;font-weight:700;font-size:.72rem">{}</span></td>'
                                    '<td style="text-align:right">{}%</td><td style="text-align:right">{}</td><td style="text-align:right">{}</td>'
                                    '<td style="text-align:right">{}</td><td style="text-align:right">{}</td><td style="text-align:right">{}</td></tr>',
                                (dong(x) for x in c["ngay"]))
        luoi = format_html_join(" · ", "{} ({} ô, LST {}°C)", ((g["nhan"], g["so_o"], so(g["lst_tb"], 2)) for g in c.get("luoi", [])))
        ghi = "Số liệu trung bình toàn vùng." + (" Lần chạy này có trước khi lưu chi tiết nên không có giá trị cũ để so sánh." if c["dung_lai"] else "")
        return format_html('<table style="width:100%;max-width:900px"><thead><tr>{}</tr></thead><tbody>{}</tbody></table>'
                           '<p style="margin:8px 0 0">{}{}</p>', mark_safe(th), rows,
                           format_html("<b>Lưới 1 km đã tính:</b> {}. ", luoi) if c.get("luoi") else "", ghi)

    @admin.display(description="nguồn kích hoạt", ordering="trigger")
    def nguon(self, o):
        return NGUON_CAP_NHAT.get(o.trigger, o.trigger)

    @admin.display(description="trạng thái", ordering="status")
    def trang_thai(self, o):
        mau = {"xong": ("nd", "Hoàn tất"), "loi": ("qt", "Lỗi"), "dang_chay": ("nd", "Đang chạy")}.get(o.status, ("nd", o.status))
        return format_html('<span class="nhan-vt {}">{}</span>', *mau)


@admin.register(GridSnapshot)
class GridSnapshotAdmin(BaseAdmin):
    list_display = ("__str__", "kind", "n_images", so("lst_mean", 2, "LST TB (°C)"), so("valid_pct", 1, "% ô có dữ liệu"), "created_at")
    list_filter = ("kind", "year", "month")
    exclude = ("cells",)   # vài nghìn ô — không hiện trong form

    def get_queryset(self, request):
        return super().get_queryset(request).defer("cells")   # không tải phần ô khi xem danh sách


@admin.register(UserProfile)
class UserProfileAdmin(BaseAdmin):
    list_display = ("user", "khu_vuc", "created_at")
    search_fields = ("user__username", "user__email")


@admin.register(SavedMap)
class SavedMapAdmin(BaseAdmin):
    list_display = ("ten", "user", "tham_so", "ap2026", "created_at")
    list_filter = ("ap2026",)
    search_fields = ("ten", "user__username")


# ---------------- Người dùng: vai trò, khu vực quan tâm, bản đồ đã lưu (thay giao diện User mặc định của Django)
from django.contrib.auth.admin import UserAdmin as _UserAdminGoc  # noqa: E402
from django.contrib.auth.models import User  # noqa: E402


class VaiTroFilter(admin.SimpleListFilter):
    title = "vai trò"
    parameter_name = "vai_tro"

    def lookups(self, request, model_admin):
        return [("nguoi_dung", "Người dùng"), ("quan_tri", "Quản trị viên")]

    def queryset(self, request, qs):
        return qs.filter(is_staff=self.value() == "quan_tri") if self.value() else qs


admin.site.unregister(User)


@admin.register(User)
class NguoiDungAdmin(_UserAdminGoc):
    show_facets = admin.ShowFacets.NEVER
    list_display = ("username", "email", "vai_tro", "khu_vuc", "so_ban_do", "tham_gia", "dang_nhap", "is_active")
    list_filter = (VaiTroFilter, "is_active")
    search_fields = ("username", "email")
    ordering = ("-date_joined",)

    @admin.display(description="vai trò", ordering="is_staff")
    def vai_tro(self, u):
        return format_html('<span class="nhan-vt {}">{}</span>', "qt" if u.is_staff else "nd", "Quản trị viên" if u.is_staff else "Người dùng")

    @admin.display(description="khu vực quan tâm")
    def khu_vuc(self, u):
        hs = getattr(u, "ho_so", None)
        if not hs or u.is_staff:
            return "—"
        kv = hs.khu_vuc
        if kv.startswith("district:"):
            d = District.objects.filter(id=kv[9:]).first()
            return d.name_vi if d else kv
        return PROVINCE_VI.get(kv[9:], kv) if kv.startswith("province:") else "Toàn vùng"

    @admin.display(description="ngày tham gia", ordering="date_joined")
    def tham_gia(self, u):
        return u.date_joined.strftime("%d/%m/%Y")

    @admin.display(description="đăng nhập gần nhất", ordering="last_login")
    def dang_nhap(self, u):
        from django.utils import timezone
        return timezone.localtime(u.last_login).strftime("%H:%M %d/%m/%Y") if u.last_login else "chưa"

    @admin.display(description="bản đồ đã lưu")
    def so_ban_do(self, u):
        return u.ban_do_da_luu.count() or "—"
