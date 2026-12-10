"""Tính sẵn lưới ô 1 km theo từng tháng (GridSnapshot) từ Google Earth Engine.

  python manage.py tinh_luoi_thang                    # 2020 → tháng hiện tại, bỏ qua tháng đã có
  python manage.py tinh_luoi_thang --nam 2024 --lam-lai
  python manage.py tinh_luoi_thang --song-song 6      # số tháng tính cùng lúc (mặc định 6)
"""
import datetime as dt
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from dashboard.luoi_thoi_gian import tinh
from dashboard.models import GridSnapshot


def _mot_thang(y, m):
    t = time.time()
    try:
        s = tinh("thang", y, m)
        return f"{m:02d}/{y}: {len(s.cells)} ô, {s.n_images} cảnh, LST TB {s.lst_mean:.2f}°C ({time.time() - t:.0f} giây)"
    except Exception as e:
        return f"{m:02d}/{y}: LỖI {type(e).__name__}: {e}"
    finally:
        close_old_connections()


class Command(BaseCommand):
    help = "Tính lưới 1 km theo tháng từ Google Earth Engine"

    def add_arguments(self, parser):
        parser.add_argument("--nam", type=int, nargs="*", help="chỉ tính các năm này")
        parser.add_argument("--lam-lai", action="store_true", help="tính lại cả tháng đã có")
        parser.add_argument("--song-song", type=int, default=6, help="số tháng tính cùng lúc")

    def handle(self, *args, **o):
        hom_nay = dt.date.today()
        co = set(GridSnapshot.objects.filter(kind="thang").values_list("year", "month"))
        viec = [(y, m) for y in (o["nam"] or range(2020, hom_nay.year + 1)) for m in range(1, 13)
                if (y, m) <= (hom_nay.year, hom_nay.month) and (o["lam_lai"] or (y, m) not in co)]
        # tính gần đây trước (2026, 2025, ...) để trang web có dữ liệu mới nhất sớm
        viec.sort(reverse=True)
        self.stdout.write(f"Cần tính {len(viec)} tháng, {o['song_song']} tháng cùng lúc")
        self.stdout.flush()
        with ThreadPoolExecutor(max_workers=o["song_song"]) as ex:
            for f in as_completed([ex.submit(_mot_thang, y, m) for y, m in viec]):
                self.stdout.write(f.result())
                self.stdout.flush()
