from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from django.utils.html import format_html

from .models import (
    PROVINCE_VI, Region, YearlyMetric, UTFVIZone, UrbanizationForecast, HeatSamplePoint,
    District, DistrictYearStat, GridCell, LSTForecast, ForecastBacktest, ForecastSeries, TVDIZone,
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


class BaseAdmin(admin.ModelAdmin):
    show_facets = admin.ShowFacets.NEVER


class BaseGISAdmin(GISModelAdmin):
    show_facets = admin.ShowFacets.NEVER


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
