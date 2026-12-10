from django.urls import path

from django.contrib.auth.views import LogoutView

from . import views, views_2026, views_tai_khoan, views_thoi_gian

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("api/region/", views.api_region, name="api-region"),
    path("api/yearly-metrics/", views.api_yearly_metrics, name="api-yearly-metrics"),
    path("api/yearly-metrics/<int:year>/", views.api_yearly_metric_detail, name="api-yearly-metric-detail"),
    path("api/utfvi-zones/", views.api_utfvi_zones, name="api-utfvi-zones"),
    path("api/tvdi-zones/", views.api_tvdi_zones, name="api-tvdi-zones"),
    path("api/urbanization/", views.api_urbanization, name="api-urbanization"),
    path("api/heat-points/", views.api_heat_points, name="api-heat-points"),
    path("api/heat-points/nearest/", views.api_heat_point_nearest, name="api-heat-point-nearest"),
    path("ban-do/", views.map_view, name="map"),
    path("api/map/grid/", views.api_map_grid, name="api-map-grid"),
    path("api/map/districts/", views.api_map_districts, name="api-map-districts"),
    path("api/map/district-stats/", views.api_map_district_stats, name="api-map-district-stats"),
    path("api/map/history/", views.api_map_history, name="api-map-history"),
    path("api/map/utfvi-history/", views.api_map_utfvi_history, name="api-map-utfvi-history"),
    path("api/data-quality/", views.api_data_quality, name="api-data-quality"),
    path("api/map/forecast/", views.api_map_forecast, name="api-map-forecast"),
    path("api/map/forecast-series/", views.api_map_forecast_series, name="api-map-forecast-series"),
    path("api/map/aoi/", views.api_map_aoi, name="api-map-aoi"),
    path("api/map/thoi-gian/", views_thoi_gian.api_thoi_gian, name="api-thoi-gian"),
    path("api/map/theo-thang/", views_thoi_gian.api_theo_thang, name="api-theo-thang"),
    # Dữ liệu 2026: tác động lên kết quả 2020–2025 + cập nhật thực tế theo ngày từ Google Earth Engine
    path("du-lieu-2026/", views_2026.du_lieu_2026_view, name="du-lieu-2026"),
    path("api/2026/tac-dong/", views_2026.api_tac_dong_2026, name="api-tac-dong-2026"),
    path("api/2026/quan-trac/", views_2026.api_quan_trac_ngay, name="api-quan-trac-ngay"),
    path("api/2026/trang-thai/", views_2026.api_trang_thai_cap_nhat, name="api-trang-thai-cap-nhat"),
    path("api/2026/cap-nhat/", views_2026.api_cap_nhat_ngay, name="api-cap-nhat-ngay"),
    path("api/quan-tri/luoi/", views_2026.api_luoi_con_thieu, name="api-luoi-con-thieu"),
    # Tài khoản người dùng (khác trang quản trị /admin/)
    path("dang-ky/", views_tai_khoan.dang_ky, name="dang-ky"),
    path("dang-nhap/", views_tai_khoan.DangNhapView.as_view(), name="dang-nhap"),
    path("dang-xuat/", LogoutView.as_view(next_page="/"), name="dang-xuat"),
    path("tai-khoan/", views_tai_khoan.tai_khoan, name="tai-khoan"),
    path("tai-khoan/doi-mat-khau/", views_tai_khoan.DoiMatKhauView.as_view(), name="doi-mat-khau"),
    path("quen-mat-khau/", views_tai_khoan.QuenMatKhauView.as_view(), name="quen-mat-khau"),
    path("quen-mat-khau/da-gui/", views_tai_khoan.QuenMatKhauDaGuiView.as_view(), name="quen-mat-khau-da-gui"),
    path("dat-lai-mat-khau/<uidb64>/<token>/", views_tai_khoan.DatLaiMatKhauView.as_view(), name="dat-lai-mat-khau"),
    path("dat-lai-mat-khau/xong/", views_tai_khoan.DatLaiMatKhauXongView.as_view(), name="dat-lai-mat-khau-xong"),
    path("api/ban-do-da-luu/", views_tai_khoan.api_luu_ban_do, name="api-luu-ban-do"),
    path("api/ban-do-da-luu/<int:pk>/", views_tai_khoan.api_xoa_ban_do, name="api-xoa-ban-do"),
]
