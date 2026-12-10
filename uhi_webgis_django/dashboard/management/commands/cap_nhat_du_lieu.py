"""Lấy dữ liệu Landsat 8/9 theo từng ngày chụp từ Google Earth Engine vào CSDL.

Ví dụ:
  python manage.py cap_nhat_du_lieu                          # các ngày mới của năm 2026 (mặc định)
  python manage.py cap_nhat_du_lieu --tu 2020-01-01 --den 2026-01-01   # lịch sử 2020–2025 (làm mốc so sánh theo tháng)
Dùng được với Task Scheduler của Windows (xem tệp cap_nhat_hang_ngay.bat).
"""
import datetime as dt

from django.core.management.base import BaseCommand

from dashboard.cap_nhat import cap_nhat


class Command(BaseCommand):
    help = "Cập nhật quan trắc theo ngày từ Google Earth Engine"

    def add_arguments(self, parser):
        parser.add_argument("--tu", type=dt.date.fromisoformat, help="từ ngày (YYYY-MM-DD)")
        parser.add_argument("--den", type=dt.date.fromisoformat, help="đến trước ngày (YYYY-MM-DD)")
        parser.add_argument("--nguon", default="lenh", help="ghi vào nhật ký: lenh / lich")

    def handle(self, *args, **o):
        nk = cap_nhat(tu=o["tu"], den=o["den"], trigger=o["nguon"])
        self.stdout.write(f"[{nk.status}] {nk.date_from} → {nk.date_to}: {nk.n_dates} ngày có ảnh, {nk.n_new} ngày mới. {nk.message}")
