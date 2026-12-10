"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include, re_path
from django.views.generic import RedirectView

from dashboard.views_loi import trang_khong_tim_thay

urlpatterns = [
    # không dùng trang đăng nhập riêng của Django admin: chuyển sang trang đăng nhập chung (giữ ?next=)
    path("admin/login/", RedirectView.as_view(url="/dang-nhap/", query_string=True), name="admin-login-chung"),
    path("admin/", admin.site.urls),
    path("", include("dashboard.urls")),
    # đường dẫn lạ → trang 404 phong cách bản đồ (đặt cuối cùng; không chặn /static/ vì runserver phục vụ tĩnh trước)
    re_path(r"^(?P<duong_dan>.*)$", trang_khong_tim_thay, name="trang-404"),
]

handler404 = "dashboard.views_loi.handler404"
