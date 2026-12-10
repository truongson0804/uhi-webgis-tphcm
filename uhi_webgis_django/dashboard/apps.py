from django.apps import AppConfig


class DashboardConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "dashboard"
    verbose_name = "Dữ liệu đảo nhiệt đô thị"

    def ready(self):
        # Lịch tự cập nhật dữ liệu Landsat mới (chỉ khi chạy máy chủ web, không chạy với các lệnh manage.py khác)
        import os
        import sys
        import threading

        from django.conf import settings
        if not getattr(settings, "CAP_NHAT_TU_DONG", False) or "runserver" not in sys.argv:
            return
        if "--noreload" not in sys.argv and os.environ.get("RUN_MAIN") != "true":
            return   # runserver có tự nạp lại: chỉ chạy ở tiến trình phục vụ, tránh chạy 2 lần
        from .cap_nhat import lich_tu_dong
        threading.Thread(target=lich_tu_dong, daemon=True, name="lich-cap-nhat").start()
