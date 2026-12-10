import json
import os

from django.conf import settings
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import (
    Region, YearlyMetric, UTFVIZone, UrbanizationForecast, HeatSamplePoint,
    District, DistrictYearStat, GridCell, LSTForecast, ForecastBacktest, TVDIZone,
)
from .du_bao import NAM_GOC_CUOI, NAM_MOI, du_bao, nam_cuoi, tom_tat
from .quyen import la_admin, tinh_trang_cap_nhat
from .serializers import (
    RegionGeoSerializer,
    YearlyMetricSerializer,
    UTFVIZoneSerializer,
    UrbanizationForecastSerializer,
)


def _year(request, default=None):
    """Đọc ?year= từ URL (mặc định: năm cuối của giai đoạn đang xem); không phải số -> lỗi 400 thay vì 500."""
    try:
        return int(request.GET.get("year", default or nam_cuoi(request)))
    except (TypeError, ValueError):
        raise ValidationError({"detail": "Tham số year phải là số năm, vd: ?year=2026."})


def _ngu_canh(request):
    """Giai đoạn đang xem: 2020–2025 (mặc định) hoặc 2020–2026 khi bật công tắc "Áp dữ liệu 2026"."""
    cuoi = nam_cuoi(request)
    return {"nam_cuoi": cuoi, "ky": f"2020–{cuoi}", "ap2026": cuoi == NAM_MOI, "so_nam": cuoi - 2019,
            "la_admin": la_admin(request), **tinh_trang_cap_nhat(),
            "khu_vuc_mac_dinh": _khu_vuc_quan_tam(request)}


def _khu_vuc_quan_tam(request):
    """Khu vực quan tâm trong hồ sơ người dùng (mở sẵn trên trang bản đồ); khách chưa đăng nhập: toàn vùng."""
    if request.user.is_authenticated:
        from .models import UserProfile
        hs = UserProfile.objects.filter(user=request.user).first()
        if hs:
            return hs.khu_vuc
    return "all"


def _ghi_cookie_ap2026(request, response):
    """Mở trang kèm ?ap2026=1/0 (vd. từ “Bản đồ đã lưu”): ghi cookie để các API trên trang dùng cùng giai đoạn."""
    v = request.GET.get("ap2026")
    if v in ("0", "1"):
        response.set_cookie("ap2026", v, max_age=31536000, samesite="Lax")
    return response


def dashboard_view(request):
    """Trang WebGIS chính — HTML template render bằng Django, dữ liệu lấy qua API."""
    return _ghi_cookie_ap2026(request, render(request, "dashboard/index.html", _ngu_canh(request)))


@api_view(["GET"])
def api_region(request):
    """GET /api/region/ — ranh giới vùng nghiên cứu (GeoJSON) từ PostGIS."""
    region = Region.objects.first()
    if not region:
        return Response({"detail": "Chưa có dữ liệu Region."}, status=404)
    return Response(RegionGeoSerializer(region).data)


@api_view(["GET"])
def api_yearly_metrics(request):
    """GET /api/yearly-metrics/ — chuỗi LST/NDVI/NDBI/NDWI theo năm (2020-2026)."""
    qs = YearlyMetric.objects.filter(year__lte=nam_cuoi(request)).order_by("year")
    return Response(YearlyMetricSerializer(qs, many=True).data)


@api_view(["GET"])
def api_yearly_metric_detail(request, year):
    """GET /api/yearly-metrics/<year>/ — chỉ số + trạng thái ảnh bản đồ của một năm cụ thể."""
    try:
        m = YearlyMetric.objects.get(year=year)
    except YearlyMetric.DoesNotExist:
        return Response({"detail": f"Không có dữ liệu cho năm {year}."}, status=404)

    data = YearlyMetricSerializer(m).data
    static_path = os.path.join(settings.BASE_DIR, "dashboard", "static", m.heatmap_image)
    data["heatmap_available"] = os.path.exists(static_path)
    return Response(data)


@api_view(["GET"])
def api_utfvi_zones(request):
    """GET /api/utfvi-zones/?year=2026 — phân vùng cường độ đảo nhiệt UTFVI."""
    year = _year(request)
    qs = UTFVIZone.objects.filter(year=year).order_by("order")
    return Response(UTFVIZoneSerializer(qs, many=True).data)


@api_view(["GET"])
def api_urbanization(request):
    """GET /api/urbanization/ — kết quả mô phỏng chuỗi Markov (tỉ lệ đô thị hóa)."""
    qs = UrbanizationForecast.objects.all().order_by("year")
    return Response(UrbanizationForecastSerializer(qs, many=True).data)


def _utfvi_class(lst, lst_mean):
    """Phân mức UTFVI = (LST - LST_TB) / LST_TB, đúng ngưỡng Bước 8 của notebook."""
    utfvi = (lst - lst_mean) / lst_mean
    bins = [(0, "Không UHI"), (0.005, "Yếu"), (0.010, "Trung bình"),
            (0.015, "Mạnh"), (0.020, "Rất mạnh")]
    for upper, name in bins:
        if utfvi < upper:
            return utfvi, name
    return utfvi, "Nghiêm trọng"


@api_view(["GET"])
def api_heat_points(request):
    """GET /api/heat-points/?year=2026 — điểm mẫu pixel thật + thống kê tính từ chính các điểm đó.

    points: [[lat, lon, lst, ndvi, ndbi, n_obs, district_id], ...] (gọn để vẽ heatmap).
    """
    year = _year(request)
    qs = HeatSamplePoint.objects.filter(year=year)
    pts = [[p.location.y, p.location.x, p.lst, p.ndvi, p.ndbi, p.n_obs, p.district_id] for p in qs]
    if not pts:
        return Response({"year": year, "count": 0, "points": [], "stats": None})

    lsts = sorted(p[2] for p in pts)
    n = len(lsts)
    hottest = max(pts, key=lambda p: p[2])
    stats = {
        "count": n,
        "lst_min": lsts[0],
        "lst_max": lsts[-1],
        "lst_mean": sum(lsts) / n,
        "lst_p95": lsts[min(n - 1, int(round(0.95 * (n - 1))))],
        "n_over_40": sum(1 for v in lsts if v >= 40),
        # số điểm mà pixel chỉ có 1–2 ảnh Landsat hợp lệ sau che mây (trung vị kém tin cậy)
        "n_low_obs": sum(1 for p in pts if p[5] is not None and p[5] <= 2),
        "n_with_obs": sum(1 for p in pts if p[5] is not None),
        "hottest": {"lat": hottest[0], "lon": hottest[1], "lst": hottest[2],
                    "ndvi": hottest[3], "ndbi": hottest[4], "n_obs": hottest[5]},
    }
    return Response({"year": year, "count": n, "points": pts, "stats": stats})


@api_view(["GET"])
def api_heat_point_nearest(request):
    """GET /api/heat-points/nearest/?lat=..&lon=..&year=2026 — điểm mẫu thật gần nhất (PostGIS).

    Không nội suy: trả về đúng giá trị của điểm mẫu gần nhất kèm khoảng cách tới vị trí bấm.
    """
    from django.contrib.gis.db.models.functions import Distance
    from django.contrib.gis.geos import Point

    try:
        lat = float(request.GET["lat"])
        lon = float(request.GET["lon"])
    except (KeyError, ValueError):
        return Response({"detail": "Cần tham số lat và lon hợp lệ."}, status=400)
    year = _year(request)

    target = Point(lon, lat, srid=4326)
    p = (HeatSamplePoint.objects.filter(year=year)
         .annotate(dist=Distance("location", target))
         .order_by("dist").first())
    if not p:
        return Response({"detail": f"Không có điểm mẫu cho năm {year}."}, status=404)

    data = {
        "year": year, "lat": p.location.y, "lon": p.location.x,
        "lst": p.lst, "ndvi": p.ndvi, "ndbi": p.ndbi, "n_obs": p.n_obs,
        "distance_m": p.dist.m,
    }
    metric = YearlyMetric.objects.filter(year=year).first()
    if metric:
        utfvi, cls = _utfvi_class(p.lst, metric.avg_lst)
        data.update({"utfvi": utfvi, "utfvi_class": cls, "lst_mean_year": metric.avg_lst})
    return Response(data)


# ======================= Trang Bản đồ tương tác (/ban-do/) =======================

GRID_LAYERS = ("lst", "ndvi", "ndbi", "ndwi", "tvdi")


@ensure_csrf_cookie   # nút “Lưu bản đồ” gửi POST cần cookie csrftoken
def map_view(request):
    """Trang bản đồ riêng: lưới 1 km, lọc theo năm/khu vực/lớp, xếp hạng quận/huyện, dự báo."""
    return _ghi_cookie_ap2026(request, render(request, "dashboard/map.html", _ngu_canh(request)))


def _percentile(sorted_vals, q):
    if not sorted_vals:
        return None
    return sorted_vals[min(len(sorted_vals) - 1, int(round(q * (len(sorted_vals) - 1))))]


_RANGE_ALL_CACHE = {}


def _range_all_years(cuoi):
    """Khoảng p2–p98 của từng lớp trên toàn bộ ô lưới của giai đoạn đang xem (thang màu "cố định toàn kỳ")."""
    qs = GridCell.objects.filter(year__lte=cuoi)
    n = (cuoi, qs.count(), qs.filter(tvdi__isnull=False).count())
    if n not in _RANGE_ALL_CACHE:
        rng = {}
        for layer in GRID_LAYERS:
            vals = sorted(v for v in qs.values_list(layer, flat=True) if v is not None)
            rng[layer] = [_percentile(vals, 0.02), _percentile(vals, 0.98)]
        _RANGE_ALL_CACHE[n] = rng
    return _RANGE_ALL_CACHE[n]


@api_view(["GET"])
def api_map_grid(request):
    """GET /api/map/grid/?year=2026 — ô lưới 1 km (notebook mục 9d).

    cells: [[lat, lon, lst, ndvi, ndbi, ndwi, coverage, district_id, tvdi], ...]  (tvdi: notebook mục 9e)
    Thêm ?thang=1..12 (ảnh ghép tháng) hoặc ?ngay=YYYY-MM-DD (một ngày chụp): xem views_thoi_gian.
    """
    if "thang" in request.GET or "ngay" in request.GET:
        from .views_thoi_gian import luoi_thoi_gian
        return luoi_thoi_gian(request)
    year = _year(request)
    rows = GridCell.objects.filter(year=year).values_list(
        "center", "lst", "ndvi", "ndbi", "ndwi", "coverage", "district_id", "tvdi")
    cells = [[c.y, c.x, lst, ndvi, ndbi, ndwi, cov, did, tvdi] for c, lst, ndvi, ndbi, ndwi, cov, did, tvdi in rows]
    metric = YearlyMetric.objects.filter(year=year).first()
    return Response({
        "year": year, "cell_m": 1000, "count": len(cells), "cells": cells,
        "lst_mean_year": metric.avg_lst if metric else None,
        "range_all": _range_all_years(nam_cuoi(request)) if cells else None,
        "years_available": sorted(set(GridCell.objects.filter(year__lte=nam_cuoi(request)).values_list("year", flat=True))),
    })


@api_view(["GET"])
def api_map_districts(request):
    """GET /api/map/districts/ — ranh giới quận/huyện GAUL 2015 (GeoJSON)."""
    feats = [{
        "type": "Feature", "id": d.id,
        "properties": {"id": d.id, "name_vi": d.name_vi, "name_gaul": d.name_gaul, "province": d.province},
        "geometry": json.loads(d.boundary.geojson),
    } for d in District.objects.all()]
    return Response({"type": "FeatureCollection", "features": feats})


@api_view(["GET"])
def api_map_district_stats(request):
    """GET /api/map/district-stats/?year=2026 — trung bình toàn bộ pixel trong từng quận/huyện."""
    year = _year(request)
    qs = DistrictYearStat.objects.filter(year=year).select_related("district")
    return Response([{
        "id": s.district_id, "name_vi": s.district.name_vi, "province": s.district.province,
        "lst": s.lst, "ndvi": s.ndvi, "ndbi": s.ndbi, "ndwi": s.ndwi, "tvdi": s.tvdi,
    } for s in qs])


@api_view(["GET"])
def api_map_history(request):
    """GET /api/map/history/?scope=all | province:<ADM1_NAME> | district:<id>

    all      -> YearlyMetric (reduceRegion toàn vùng, notebook mục 5)
    district -> DistrictYearStat (reduceRegions, notebook mục 9d)
    province -> trung bình các ô lưới 1 km thuộc tỉnh (tính trên web từ GridCell)
    """
    from django.db.models import Avg

    scope = request.GET.get("scope", "all")
    cuoi = nam_cuoi(request)
    if scope == "all":
        series = [{"year": m.year, "lst": m.avg_lst, "ndvi": m.avg_ndvi, "ndbi": m.avg_ndbi, "ndwi": m.avg_ndwi,
                   "tvdi": m.avg_tvdi} for m in YearlyMetric.objects.filter(year__lte=cuoi).order_by("year")]
        source = "Trung bình toàn vùng (reduceRegion, notebook mục 5)"
    elif scope.startswith("district:"):
        did = int(scope.split(":", 1)[1])
        series = [{"year": s.year, "lst": s.lst, "ndvi": s.ndvi, "ndbi": s.ndbi, "ndwi": s.ndwi, "tvdi": s.tvdi}
                  for s in DistrictYearStat.objects.filter(district_id=did, year__lte=cuoi).order_by("year")]
        source = "Trung bình quận/huyện (reduceRegions, notebook mục 9d)"
    elif scope.startswith("province:"):
        prov = scope.split(":", 1)[1]
        agg = (GridCell.objects.filter(district__province=prov, year__lte=cuoi).values("year")
               .annotate(lst=Avg("lst"), ndvi=Avg("ndvi"), ndbi=Avg("ndbi"), ndwi=Avg("ndwi"), tvdi=Avg("tvdi"))
               .order_by("year"))
        series = list(agg)
        source = "Trung bình các ô lưới 1 km thuộc tỉnh (tính trên web)"
    else:
        return Response({"detail": "scope không hợp lệ"}, status=400)
    return Response({"scope": scope, "source": source, "series": series})


@api_view(["GET"])
def api_tvdi_zones(request):
    """GET /api/tvdi-zones/?year=2026 — diện tích 5 mức khô hạn TVDI (+ mặt nước/không có dữ liệu), notebook mục 9e.
    Bỏ ?year= để lấy mọi năm."""
    qs = TVDIZone.objects.filter(year__lte=nam_cuoi(request))
    if "year" in request.GET:
        qs = qs.filter(year=_year(request))
    return Response([{"year": z.year, "order": z.order, "class_name": z.class_name,
                      "area_km2": z.area_km2, "color_hex": z.color_hex} for z in qs])


@api_view(["GET"])
def api_map_forecast_series(request):
    """GET /api/map/forecast-series/?scope=all|district:<id>&index=lst|ndvi|ndbi|ndwi

    Dự báo đến 2030 + kiểm định ngược năm cuối, tính lại theo giai đoạn đang xem bằng 2 mô hình của
    notebook mục 11c (du_bao.py; khi giai đoạn là 2020–2026 kết quả trùng notebook).
    Khi đã áp 2026, kèm "chua_ap_2026" = cùng phép tính trên 2020–2025 để thấy dữ liệu thay đổi thế nào.
    """
    scope = request.GET.get("scope", "all")
    index = request.GET.get("index", "lst")
    if index not in ("lst", "ndvi", "ndbi", "ndwi"):
        return Response({"available": False, "reason": "index"})
    if scope == "all":
        ten = "Toàn vùng"
        chuoi = [(m.year, getattr(m, f"avg_{index}")) for m in YearlyMetric.objects.order_by("year")]
    elif scope.startswith("district:"):
        try:
            d = District.objects.get(id=int(scope.split(":", 1)[1]))
        except (ValueError, District.DoesNotExist):
            return Response({"available": False, "reason": "scope"})
        ten = d.name_vi
        chuoi = [(s.year, getattr(s, index)) for s in d.stats.order_by("year")]
    else:
        return Response({"available": False, "reason": "scope"})
    cuoi = nam_cuoi(request)
    kq = du_bao(chuoi, cuoi)
    if not kq:
        return Response({"available": False, "reason": "missing"})
    return Response({
        "available": True, "scope": scope, "scope_name": ten, "index": index,
        "observed": [{"year": y, "value": v} for y, v in chuoi if y <= cuoi],
        **kq, "chua_ap_2026": tom_tat(du_bao(chuoi, NAM_GOC_CUOI)) if cuoi == NAM_MOI else None,
    })


@api_view(["GET"])
def api_map_forecast(request):
    """GET /api/map/forecast/ — dự báo LST toàn vùng đến 2030 + kiểm định ngược năm cuối (notebook mục 11, 11b)."""
    cuoi = nam_cuoi(request)
    chuoi = [(m.year, m.avg_lst) for m in YearlyMetric.objects.order_by("year")]
    kq = du_bao(chuoi, cuoi)
    if not kq:
        return Response({"detail": "Chưa đủ dữ liệu để dự báo."}, status=404)
    bt = kq["backtest"]
    return Response({
        "observed": [{"year": y, "lst": v} for y, v in chuoi if y <= cuoi],
        "forecast": [{"year": f["year"], "lst_linear": f["linear"], "lst_poly": f["poly"],
                      "r2_linear": kq["r2_linear"], "r2_poly": kq["r2_poly"]} for f in kq["forecast"]],
        "backtest": [{"model": m, "train_years": f"{bt['train'][0]}-{bt['train'][1]}", "year": bt["year"],
                      "pred": bt[k], "actual": bt["actual"], "error": bt[k] - bt["actual"]}
                     for m, k in (("tuyen_tinh", "pred_linear"), ("da_thuc_bac_2", "pred_poly"))],
        "giai_doan": kq["giai_doan"],
        "chua_ap_2026": tom_tat(du_bao(chuoi, NAM_GOC_CUOI)) if cuoi == NAM_MOI else None,
    })


_AOI_CACHE = {}


@api_view(["GET"])
def api_map_aoi(request):
    """GET /api/map/aoi/ — ranh giới AOI đúng như notebook dùng: hợp (ST_Union) 38 quận/huyện FAO GAUL 2015.

    Dùng để vẽ viền chồng lên ảnh LST (ảnh được clip theo chính AOI GAUL này).
    """
    from django.contrib.gis.db.models import Union

    n = District.objects.count()
    if _AOI_CACHE.get("n") != n:
        geom = District.objects.aggregate(u=Union("boundary"))["u"]
        _AOI_CACHE.clear()
        _AOI_CACHE.update({"n": n, "geojson": json.loads(geom.geojson) if geom else None})
    if not _AOI_CACHE["geojson"]:
        return Response({"detail": "Chưa có quận/huyện GAUL."}, status=404)
    return Response({"type": "Feature", "properties": {"source": "FAO GAUL 2015 cấp 2 (hợp 38 quận/huyện)"},
                     "geometry": _AOI_CACHE["geojson"]})


UTFVI_LEVELS = ["Không UHI", "Yếu", "Trung bình", "Mạnh", "Rất mạnh", "Nghiêm trọng"]


@api_view(["GET"])
def api_map_utfvi_history(request):
    """GET /api/map/utfvi-history/?scope=all | province:<ADM1_NAME> | district:<id>

    Tỉ lệ % diện tích (trên phần có dữ liệu) của 6 mức UTFVI theo từng năm.
    all      -> bảng UTFVIZone (notebook mục 8b, tính trên pixel 100 m toàn vùng)
    khác     -> đếm ô lưới 1 km trong khu vực, UTFVI = (LST ô − LST TB năm toàn vùng) / LST TB năm,
                cùng ngưỡng 0 / 0,005 / 0,010 / 0,015 / 0,020 như notebook mục 8.
    """
    scope = request.GET.get("scope", "all")
    cuoi = nam_cuoi(request)
    series = []
    if scope == "all":
        for y in sorted(set(UTFVIZone.objects.filter(year__lte=cuoi).values_list("year", flat=True))):
            rows = {z.class_name: z.area_km2 for z in UTFVIZone.objects.filter(year=y) if z.class_name in UTFVI_LEVELS}
            tot = sum(rows.values()) or 1
            series.append({"year": y, "shares": [100 * rows.get(c, 0) / tot for c in UTFVI_LEVELS], "n": round(tot)})
        source = "Diện tích theo pixel 100 m toàn vùng (notebook mục 8b)"
        unit = "km²"
    else:
        qs = GridCell.objects.filter(lst__isnull=False, year__lte=cuoi)
        if scope.startswith("district:"):
            qs = qs.filter(district_id=int(scope.split(":", 1)[1]))
        elif scope.startswith("province:"):
            qs = qs.filter(district__province=scope.split(":", 1)[1])
        else:
            return Response({"detail": "scope không hợp lệ"}, status=400)
        means = dict(YearlyMetric.objects.values_list("year", "avg_lst"))
        bins = [0, 0.005, 0.010, 0.015, 0.020]
        by_year = {}
        for y, lst in qs.values_list("year", "lst"):
            m = means.get(y)
            if not m:
                continue
            u = (lst - m) / m
            k = sum(1 for b in bins if u >= b)
            by_year.setdefault(y, [0] * 6)[k] += 1
        for y in sorted(by_year):
            c = by_year[y]; tot = sum(c) or 1
            series.append({"year": y, "shares": [100 * x / tot for x in c], "n": tot})
        source = "Đếm ô lưới 1 km trong khu vực, so với LST trung bình năm toàn vùng (cùng ngưỡng notebook mục 8)"
        unit = "ô 1 km"
    return Response({"scope": scope, "levels": UTFVI_LEVELS, "source": source, "unit": unit, "series": series})


@api_view(["GET"])
def api_data_quality(request):
    """GET /api/data-quality/ — chất lượng dữ liệu theo năm (báo cáo mục 3.2).

    n_points: số điểm đo mẫu hợp lệ; good_pct: % điểm có ≥ 3 ảnh Landsat hợp lệ sau che mây;
    nodata_km2: diện tích không phân loại được UTFVI do bị che mây (notebook mục 8b).
    """
    from django.db.models import Count, Q

    rows = (HeatSamplePoint.objects.filter(year__lte=nam_cuoi(request)).values("year")
            .annotate(n=Count("id"), good=Count("id", filter=Q(n_obs__gt=2)), with_obs=Count("id", filter=Q(n_obs__isnull=False)))
            .order_by("year"))
    nodata = dict(UTFVIZone.objects.filter(class_name="Không có dữ liệu").values_list("year", "area_km2"))
    return Response([{
        "year": r["year"], "n_points": r["n"],
        "good_pct": 100 * r["good"] / r["with_obs"] if r["with_obs"] else None,
        "nodata_km2": nodata.get(r["year"]),
    } for r in rows])
