"""Tính sẵn lưới ô 1 km cho từng ngày chụp đã có trong bảng quan trắc theo ngày (GridSnapshot kind="ngay").

  python manage.py tinh_luoi_ngay                 # mọi ngày chưa có lưới, 6 ngày cùng lúc
  python manage.py tinh_luoi_ngay --nam 2026 --song-song 4
"""
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from dashboard.luoi_thoi_gian import tinh
from dashboard.models import DailyObservation, GridSnapshot


def _mot_ngay(d):
    t = time.time()
    try:
        s = tinh("ngay", d.year, d.month, d)
        return f"{d:%d/%m/%Y}: {len(s.cells)} ô, {s.n_images} cảnh ({time.time() - t:.0f} giây)"
    except Exception as e:
        return f"{d:%d/%m/%Y}: LỖI {type(e).__name__}: {e}"
    finally:
        close_old_connections()


class Command(BaseCommand):
    help = "Tính lưới 1 km cho các ngày chụp từ Google Earth Engine"

    def add_arguments(self, parser):
        parser.add_argument("--nam", type=int, nargs="*", help="chỉ tính các năm này")
        parser.add_argument("--song-song", type=int, default=6, help="số ngày tính cùng lúc")

    def handle(self, *args, **o):
        qs = DailyObservation.objects.filter(region="all")
        if o["nam"]:
            qs = qs.filter(date__year__in=o["nam"])
        co = set(GridSnapshot.objects.filter(kind="ngay").values_list("date", flat=True))
        viec = sorted({d for d in qs.values_list("date", flat=True) if d not in co}, reverse=True)
        self.stdout.write(f"Cần tính {len(viec)} ngày, {o['song_song']} ngày cùng lúc")
        self.stdout.flush()
        with ThreadPoolExecutor(max_workers=o["song_song"]) as ex:
            for f in as_completed([ex.submit(_mot_ngay, d) for d in viec]):
                self.stdout.write(f.result())
                self.stdout.flush()
