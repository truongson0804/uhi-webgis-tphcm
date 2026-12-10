from django.contrib.gis.db import models

# Tên tiếng Việt của 3 tỉnh cũ (ADM1_NAME trong FAO GAUL 2015) — chỉ dùng để hiển thị
PROVINCE_VI = {"Ho Chi Minh City": "TP.HCM cũ", "Binh Duong": "Bình Dương cũ", "Ba Ria-Vung Tau": "Bà Rịa – Vũng Tàu cũ"}


class Region(models.Model):
    """Vùng nghiên cứu (ranh giới TP.HCM sau sáp nhập, 01/07/2025)."""

    name = models.CharField(verbose_name="tên", max_length=200)
    description = models.TextField(verbose_name="mô tả", blank=True)
    # Ranh giới hành chính thật (gộp 3 tỉnh cũ từ geoBoundaries), dạng PostGIS Polygon.
    boundary = models.PolygonField(verbose_name="ranh giới", srid=4326)
    area_km2 = models.FloatField(verbose_name="diện tích (km²)", help_text="Diện tích ranh giới hiển thị (km², tính bằng PostGIS)")

    class Meta:
        verbose_name = "vùng nghiên cứu"
        verbose_name_plural = "vùng nghiên cứu"

    def __str__(self):
        return self.name


class YearlyMetric(models.Model):
    """Chỉ số môi trường trung bình toàn vùng nghiên cứu theo từng năm."""

    region = models.ForeignKey(Region, verbose_name="vùng nghiên cứu", on_delete=models.CASCADE, related_name="yearly_metrics")
    year = models.IntegerField(verbose_name="năm", unique=True)
    avg_lst = models.FloatField(verbose_name="LST TB (°C)", help_text="Nhiệt độ bề mặt trung bình (°C)")
    avg_ndvi = models.FloatField(verbose_name="NDVI TB", help_text="Chỉ số thực vật trung bình")
    avg_ndbi = models.FloatField(verbose_name="NDBI TB", help_text="Chỉ số xây dựng trung bình")
    avg_ndwi = models.FloatField(verbose_name="NDWI TB", help_text="Chỉ số nước trung bình")
    # Ảnh bản đồ nhiệt render sẵn từ notebook (nếu có), lưu đường dẫn static.
    heatmap_image = models.CharField(verbose_name="ảnh bản đồ", max_length=300, blank=True)
    # Hệ số tương quan Pearson theo năm, tính trong notebook trên ~2.000 điểm mẫu
    # (sample scale=100, seed=42) — file tuong_quan_theo_nam.csv. Null nếu chưa tính.
    r_lst_ndbi = models.FloatField(verbose_name="r (LST ~ NDBI)", null=True, blank=True, help_text="Pearson r giữa LST và NDBI")
    r_lst_ndvi = models.FloatField(verbose_name="r (LST ~ NDVI)", null=True, blank=True, help_text="Pearson r giữa LST và NDVI")
    corr_n_points = models.IntegerField(verbose_name="số điểm mẫu tính r", null=True, blank=True, help_text="Số điểm mẫu hợp lệ dùng tính r")
    # Chỉ số khô hạn TVDI (notebook mục 9e, tvdi_theo_nam.csv): trung bình toàn vùng + cạnh khô/ướt
    # của không gian LST–NDVI năm đó (LSTmax = dry_a + dry_b·NDVI, LSTmin = wet_a + wet_b·NDVI). Null nếu chưa tính.
    avg_tvdi = models.FloatField(verbose_name="TVDI TB", null=True, blank=True, help_text="TVDI trung bình (0 = ẩm, 1 = khô)")
    tvdi_dry_a = models.FloatField(verbose_name="cạnh khô a₁", null=True, blank=True)
    tvdi_dry_b = models.FloatField(verbose_name="cạnh khô b₁", null=True, blank=True)
    tvdi_dry_r2 = models.FloatField(verbose_name="R² cạnh khô", null=True, blank=True)
    tvdi_wet_a = models.FloatField(verbose_name="cạnh ướt a₂", null=True, blank=True)
    tvdi_wet_b = models.FloatField(verbose_name="cạnh ướt b₂", null=True, blank=True)
    tvdi_wet_r2 = models.FloatField(verbose_name="R² cạnh ướt", null=True, blank=True)

    class Meta:
        verbose_name = "chỉ số trung bình theo năm"
        verbose_name_plural = "chỉ số trung bình theo năm"
        ordering = ["year"]

    def __str__(self):
        return f"{self.year}: LST={self.avg_lst:.2f}°C"


class UTFVIZone(models.Model):
    """Phân vùng cường độ đảo nhiệt theo chỉ số UTFVI cho một năm cụ thể."""

    region = models.ForeignKey(Region, verbose_name="vùng nghiên cứu", on_delete=models.CASCADE, related_name="utfvi_zones")
    year = models.IntegerField(verbose_name="năm")
    class_name = models.CharField(verbose_name="mức", max_length=50)
    area_km2 = models.FloatField(verbose_name="diện tích (km²)")
    color_hex = models.CharField(verbose_name="màu", max_length=7, default="#9F1C2E")
    order = models.PositiveSmallIntegerField(verbose_name="thứ tự", default=0)

    class Meta:
        verbose_name = "diện tích mức UTFVI"
        verbose_name_plural = "diện tích mức UTFVI"
        ordering = ["year", "order"]

    def __str__(self):
        return f"{self.year} - {self.class_name}: {self.area_km2:.1f} km²"


class TVDIZone(models.Model):
    """Diện tích từng mức khô hạn TVDI theo năm (notebook mục 9e, tvdi_phan_cap.csv)."""

    year = models.IntegerField(verbose_name="năm")
    class_name = models.CharField(verbose_name="mức", max_length=50)
    area_km2 = models.FloatField(verbose_name="diện tích (km²)")
    color_hex = models.CharField(verbose_name="màu", max_length=7)
    order = models.PositiveSmallIntegerField(verbose_name="thứ tự", default=0)

    class Meta:
        verbose_name = "diện tích mức TVDI"
        verbose_name_plural = "diện tích mức TVDI"
        ordering = ["year", "order"]

    def __str__(self):
        return f"{self.year} - {self.class_name}: {self.area_km2:.1f} km²"


class UrbanizationForecast(models.Model):
    """Kết quả mô phỏng chuỗi Markov về tỉ lệ đô thị hóa."""

    region = models.ForeignKey(Region, verbose_name="vùng nghiên cứu", on_delete=models.CASCADE, related_name="urbanization_forecasts")
    year = models.IntegerField(verbose_name="năm", unique=True)
    urban_ratio_percent = models.FloatField(verbose_name="tỉ lệ đô thị (%)", help_text="Tỉ lệ diện tích đô thị hóa (%)")
    is_forecast = models.BooleanField(verbose_name="là mô phỏng", default=False, help_text="True nếu là giá trị ngoại suy, False nếu là giá trị quan trắc")

    class Meta:
        verbose_name = "tỉ lệ đô thị hoá (Markov)"
        verbose_name_plural = "tỉ lệ đô thị hoá (Markov)"
        ordering = ["year"]

    def __str__(self):
        kind = "dự báo" if self.is_forecast else "quan trắc"
        return f"{self.year} ({kind}): {self.urban_ratio_percent:.1f}%"


class HeatSamplePoint(models.Model):
    """Điểm mẫu pixel thật (LST/NDVI/NDBI) xuất từ notebook bằng
    ee.Image.sample(..., scale=100, numPixels=2000, seed=42, geometries=True)."""

    year = models.IntegerField(verbose_name="năm", db_index=True)
    location = models.PointField(verbose_name="vị trí", srid=4326)
    lst = models.FloatField(verbose_name="LST (°C)", help_text="Nhiệt độ bề mặt (°C)")
    ndvi = models.FloatField(verbose_name="NDVI")
    ndbi = models.FloatField(verbose_name="NDBI")
    n_obs = models.IntegerField(verbose_name="số ảnh hợp lệ", null=True, blank=True, help_text="Số ảnh Landsat hợp lệ tại pixel (sau che mây)")
    # Quận/huyện GAUL chứa điểm (gán bằng ST_Within khi nạp dữ liệu); null nếu nằm ngoài các quận/huyện
    district = models.ForeignKey("District", verbose_name="quận/huyện", null=True, blank=True, on_delete=models.SET_NULL, related_name="sample_points")

    class Meta:
        verbose_name = "điểm đo mẫu 100 m"
        verbose_name_plural = "điểm đo mẫu 100 m"
        ordering = ["year", "id"]

    def __str__(self):
        return f"{self.year} ({self.location.y:.4f}, {self.location.x:.4f}): {self.lst:.1f}°C"


class District(models.Model):
    """Quận/huyện theo FAO GAUL 2015 cấp 2 (cùng bộ dữ liệu với AOI của notebook).

    Lưu ý: ranh giới năm 2015 — một số đơn vị đã đổi sau đó, và cấp huyện bị bãi bỏ từ 01/07/2025.
    """

    code = models.IntegerField(verbose_name="mã GAUL", unique=True, help_text="ADM2_CODE của GAUL")
    name_gaul = models.CharField(verbose_name="tên GAUL", max_length=100)
    name_vi = models.CharField(verbose_name="tên tiếng Việt", max_length=100)
    province = models.CharField(verbose_name="tỉnh cũ", max_length=100, help_text="Tỉnh/thành cũ (ADM1_NAME)")
    boundary = models.MultiPolygonField(verbose_name="ranh giới", srid=4326)

    class Meta:
        verbose_name = "quận/huyện (GAUL 2015)"
        verbose_name_plural = "quận/huyện (GAUL 2015)"
        ordering = ["province", "name_vi"]

    def __str__(self):
        return f"{self.name_vi} ({PROVINCE_VI.get(self.province, self.province)})"


class DistrictYearStat(models.Model):
    """Trung bình toàn bộ pixel 100 m trong quận/huyện theo năm (reduceRegions, notebook mục 9d)."""

    district = models.ForeignKey(District, verbose_name="quận/huyện", on_delete=models.CASCADE, related_name="stats")
    year = models.IntegerField(verbose_name="năm")
    lst = models.FloatField(verbose_name="LST (°C)", null=True)
    ndvi = models.FloatField(verbose_name="NDVI", null=True)
    ndbi = models.FloatField(verbose_name="NDBI", null=True)
    ndwi = models.FloatField(verbose_name="NDWI", null=True)
    tvdi = models.FloatField(verbose_name="TVDI", null=True, help_text="TVDI trung bình (notebook mục 9e)")

    class Meta:
        verbose_name = "thống kê quận/huyện theo năm"
        verbose_name_plural = "thống kê quận/huyện theo năm"
        ordering = ["year", "district"]
        unique_together = [("district", "year")]

    def __str__(self):
        return f"{self.district} – năm {self.year}"

class GridCell(models.Model):
    """Ô lưới 1 km: trung bình các pixel 30 m hợp lệ trong ô (reduceResolution, notebook mục 9d)."""

    year = models.IntegerField(verbose_name="năm", db_index=True)
    center = models.PointField(verbose_name="tâm ô", srid=4326)
    lst = models.FloatField(verbose_name="LST (°C)", null=True)
    ndvi = models.FloatField(verbose_name="NDVI", null=True)
    ndbi = models.FloatField(verbose_name="NDBI", null=True)
    ndwi = models.FloatField(verbose_name="NDWI", null=True)
    tvdi = models.FloatField(verbose_name="TVDI", null=True, help_text="TVDI trung bình trong ô (notebook mục 9e)")
    coverage = models.FloatField(verbose_name="tỉ lệ có dữ liệu", help_text="Tỉ lệ diện tích ô có pixel LST hợp lệ (0–1)")
    district = models.ForeignKey(District, verbose_name="quận/huyện", null=True, blank=True, on_delete=models.SET_NULL, related_name="cells")

    class Meta:
        verbose_name = "ô lưới 1 km"
        verbose_name_plural = "ô lưới 1 km"
        ordering = ["year", "id"]

    def __str__(self):
        return f"Ô 1 km ({self.center.y:.4f}; {self.center.x:.4f}) – năm {self.year}"

class LSTForecast(models.Model):
    """Dự báo LST trung bình toàn vùng 2027–2030 (notebook mục 11, xuất ở 11b)."""

    year = models.IntegerField(verbose_name="năm", unique=True)
    lst_linear = models.FloatField(verbose_name="LST tuyến tính (°C)")
    lst_poly = models.FloatField(verbose_name="LST đa thức (°C)")
    r2_linear = models.FloatField(verbose_name="R² tuyến tính")
    r2_poly = models.FloatField(verbose_name="R² đa thức")

    class Meta:
        verbose_name = "dự báo LST toàn vùng"
        verbose_name_plural = "dự báo LST toàn vùng"
        ordering = ["year"]

    def __str__(self):
        return f"Dự báo LST năm {self.year}"

class ForecastBacktest(models.Model):
    """Kiểm định ngược: huấn luyện trên 2020–2025, dự báo 2026, so với quan trắc thật (notebook 11b)."""

    model = models.CharField(verbose_name="mô hình", max_length=50, unique=True)
    train_years = models.CharField(verbose_name="năm huấn luyện", max_length=20)
    pred_2026 = models.FloatField(verbose_name="dự báo 2026")
    actual_2026 = models.FloatField(verbose_name="quan trắc 2026")
    error = models.FloatField(verbose_name="sai số")

    class Meta:
        verbose_name = "kiểm định ngược năm 2026"
        verbose_name_plural = "kiểm định ngược năm 2026"

    def __str__(self):
        return f"Kiểm định ngược – {self.model}"

class ForecastSeries(models.Model):
    """Dự báo 2027–2030 + kiểm định 2026 cho một chỉ số ở một phạm vi (notebook mục 11c).

    scope: 'all' (toàn vùng) hoặc 'gaul:<ADM2_CODE>' (quận/huyện); index: lst/ndvi/ndbi/ndwi.
    forecast: [{"year", "linear", "poly"}, ...]
    """

    scope = models.CharField(verbose_name="phạm vi", max_length=30)
    scope_name = models.CharField(verbose_name="tên phạm vi", max_length=100)
    index = models.CharField(verbose_name="chỉ số", max_length=10)
    district = models.ForeignKey("District", verbose_name="quận/huyện", null=True, blank=True, on_delete=models.CASCADE, related_name="forecasts")
    forecast = models.JSONField(verbose_name="chuỗi dự báo")
    r2_linear = models.FloatField(verbose_name="R² tuyến tính")
    r2_poly = models.FloatField(verbose_name="R² đa thức")
    bt_pred_linear = models.FloatField(verbose_name="kiểm định: tuyến tính")
    bt_pred_poly = models.FloatField(verbose_name="kiểm định: đa thức")
    actual_2026 = models.FloatField(verbose_name="quan trắc 2026", null=True)

    class Meta:
        verbose_name = "dự báo theo chỉ số và khu vực"
        verbose_name_plural = "dự báo theo chỉ số và khu vực"
        unique_together = [("scope", "index")]

    def __str__(self):
        return f"Dự báo {self.index} – {self.scope_name}"

class DailyObservation(models.Model):
    """Quan trắc theo từng ngày có ảnh Landsat 8/9 (cập nhật tự động từ Google Earth Engine).

    Mỗi dòng = một ngày chụp × một khu vực ('all' = toàn vùng, hoặc ADM1_NAME của tỉnh cũ).
    Ảnh các cảnh cùng ngày được ghép (mosaic) sau khi che mây đúng như notebook mục 3;
    giá trị là trung bình các pixel 100 m còn dữ liệu, kèm tỉ lệ diện tích có dữ liệu.
    """

    date = models.DateField(verbose_name="ngày chụp")
    region = models.CharField(verbose_name="khu vực", max_length=40, help_text="'all' hoặc ADM1_NAME của tỉnh cũ")
    lst = models.FloatField(verbose_name="LST TB (°C)", null=True)
    lst_p90 = models.FloatField(verbose_name="LST phân vị 90 (°C)", null=True)
    ndvi = models.FloatField(verbose_name="NDVI TB", null=True)
    ndbi = models.FloatField(verbose_name="NDBI TB", null=True)
    ndwi = models.FloatField(verbose_name="NDWI TB", null=True)
    valid_pct = models.FloatField(verbose_name="% diện tích có dữ liệu", help_text="Tỉ lệ pixel còn lại sau khi che mây (0–100)")
    cloud_cover = models.FloatField(verbose_name="mây TB các cảnh (%)", null=True)
    scenes = models.JSONField(verbose_name="mã cảnh Landsat", default=list)
    fetched_at = models.DateTimeField(verbose_name="lần lấy dữ liệu", auto_now=True)

    class Meta:
        verbose_name = "quan trắc theo ngày"
        verbose_name_plural = "quan trắc theo ngày"
        ordering = ["date", "region"]
        unique_together = [("date", "region")]

    def __str__(self):
        return f"{self.date} · {PROVINCE_VI.get(self.region, 'Toàn vùng')}"


class UpdateLog(models.Model):
    """Nhật ký mỗi lần cập nhật dữ liệu từ Google Earth Engine (bấm nút hoặc theo lịch)."""

    started_at = models.DateTimeField(verbose_name="bắt đầu", auto_now_add=True)
    finished_at = models.DateTimeField(verbose_name="kết thúc", null=True, blank=True)
    trigger = models.CharField(verbose_name="nguồn kích hoạt", max_length=20, help_text="nut / lich / lenh")
    date_from = models.DateField(verbose_name="từ ngày")
    date_to = models.DateField(verbose_name="đến ngày")
    status = models.CharField(verbose_name="trạng thái", max_length=20, default="dang_chay", help_text="dang_chay / xong / loi")
    n_dates = models.IntegerField(verbose_name="số ngày có ảnh", default=0)
    n_new = models.IntegerField(verbose_name="số ngày mới", default=0)
    message = models.TextField(verbose_name="ghi chú", blank=True)
    chi_tiet = models.JSONField(verbose_name="chi tiết", default=dict, blank=True,
                                help_text="{ngay: [từng ngày chụp: trạng thái mới / cập nhật lại / không đổi, chỉ số], luoi: [lưới 1 km đã tính]}")

    class Meta:
        verbose_name = "nhật ký cập nhật dữ liệu"
        verbose_name_plural = "nhật ký cập nhật dữ liệu"
        ordering = ["-started_at"]

    def __str__(self):
        from django.utils import timezone
        tt = {"xong": "hoàn tất", "loi": "lỗi", "dang_chay": "đang chạy"}.get(self.status, self.status)
        return f"Cập nhật lúc {timezone.localtime(self.started_at):%H:%M %d/%m/%Y} · {tt}"


class GridSnapshot(models.Model):
    """Lưới ô 1 km của một THÁNG (ảnh ghép trung vị các cảnh trong tháng) hoặc một NGÀY chụp (ghép các cảnh cùng ngày).

    Tính bằng Google Earth Engine đúng cách notebook mục 9d (reduceResolution trung bình pixel 30 m -> ô 1 km,
    UTM 48N), trên cùng lưới ô của GridCell. cells: [[lat, lon, lst, ndvi, ndbi, ndwi, coverage, district_id], ...]
    """

    kind = models.CharField(verbose_name="loại", max_length=10, help_text="thang / ngay")
    year = models.IntegerField(verbose_name="năm")
    month = models.IntegerField(verbose_name="tháng")
    date = models.DateField(verbose_name="ngày chụp", null=True, blank=True)
    cells = models.JSONField(verbose_name="ô lưới", default=list)
    n_images = models.IntegerField(verbose_name="số cảnh Landsat", default=0)
    lst_mean = models.FloatField(verbose_name="LST TB các ô (°C)", null=True)
    valid_pct = models.FloatField(verbose_name="% ô có dữ liệu", default=0)
    created_at = models.DateTimeField(verbose_name="lúc tính", auto_now=True)

    class Meta:
        verbose_name = "lưới 1 km theo tháng/ngày"
        verbose_name_plural = "lưới 1 km theo tháng/ngày"
        ordering = ["year", "month", "date"]
        # NULLS NOT DISTINCT: lưới tháng (date trống) cũng không được trùng (PostgreSQL ≥ 15)
        constraints = [models.UniqueConstraint(fields=["kind", "year", "month", "date"], nulls_distinct=False,
                                               name="gridsnapshot_mot_ky_mot_dong")]

    def __str__(self):
        return f"{self.date:%d/%m/%Y}" if self.date else f"Tháng {self.month}/{self.year}"


class UserProfile(models.Model):
    """Hồ sơ người dùng (tài khoản đăng ký ở /dang-ky/): khu vực quan tâm mở sẵn trên trang bản đồ."""

    user = models.OneToOneField("auth.User", verbose_name="tài khoản", on_delete=models.CASCADE, related_name="ho_so")
    khu_vuc = models.CharField(verbose_name="khu vực quan tâm", max_length=60, default="all",
                               help_text="'all', 'province:<ADM1_NAME>' hoặc 'district:<id>'")
    created_at = models.DateTimeField(verbose_name="ngày tạo", auto_now_add=True)

    class Meta:
        verbose_name = "hồ sơ người dùng"
        verbose_name_plural = "hồ sơ người dùng"

    def __str__(self):
        return self.user.username


class SavedMap(models.Model):
    """Một trạng thái bản đồ người dùng đã lưu (chỉ số, khu vực, thời gian) để mở lại từ trang cá nhân."""

    user = models.ForeignKey("auth.User", verbose_name="tài khoản", on_delete=models.CASCADE, related_name="ban_do_da_luu")
    ten = models.CharField(verbose_name="tên", max_length=120)
    tham_so = models.CharField(verbose_name="tham số", max_length=300, help_text="chuỗi truy vấn của /ban-do/, vd. year=2026&layer=lst&thang=4")
    ap2026 = models.BooleanField(verbose_name="áp dữ liệu 2026", default=False)
    created_at = models.DateTimeField(verbose_name="ngày lưu", auto_now_add=True)

    class Meta:
        verbose_name = "bản đồ đã lưu"
        verbose_name_plural = "bản đồ đã lưu"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username}: {self.ten}"
