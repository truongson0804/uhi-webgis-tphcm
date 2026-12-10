"""Trang lỗi 404 phong cách bản đồ (templates/404.html).

- handler404: dùng khi chạy thật (DEBUG = False).
- trang_khong_tim_thay: bắt mọi đường dẫn lạ ở cuối urls.py để khi DEBUG = True vẫn thấy trang 404 đẹp
  (thay vì trang báo lỗi kỹ thuật của Django). Vẫn giữ việc tự thêm dấu "/" ở cuối (APPEND_SLASH).
"""
from django.http import HttpResponsePermanentRedirect
from django.shortcuts import render
from django.urls import Resolver404, resolve


def handler404(request, exception=None):
    return render(request, "404.html", status=404)


def trang_khong_tim_thay(request, duong_dan=""):
    if not request.path.endswith("/"):
        try:
            khop = resolve(request.path + "/")
            if khop.url_name != "trang-404":
                q = request.META.get("QUERY_STRING", "")
                return HttpResponsePermanentRedirect(request.path + "/" + (f"?{q}" if q else ""))
        except Resolver404:
            pass
    return handler404(request)
