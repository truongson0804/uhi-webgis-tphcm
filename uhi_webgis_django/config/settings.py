"""
Django settings for config project.
"""

import os
from pathlib import Path

# --- Cấu hình GDAL/GEOS/PROJ cho GeoDjango trên Windows ---
os.environ['PATH'] = r'C:\Users\Legion\anaconda3\envs\gdalenv\Library\bin' + os.pathsep + os.environ['PATH']
os.environ['PROJ_LIB'] = r'C:\Users\Legion\anaconda3\envs\gdalenv\Library\share\proj'
GDAL_LIBRARY_PATH = r'C:\Users\Legion\anaconda3\envs\gdalenv\Library\bin\gdal.dll'
GEOS_LIBRARY_PATH = r'C:\Users\Legion\anaconda3\envs\gdalenv\Library\bin\geos_c.dll'
# ------------------------------------------------------------

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "django-insecure-h3@ux91$(fuk4%27k#ofiyu&g2pn*gm55=b=h2)v57m12()q!3"

DEBUG = True

ALLOWED_HOSTS = ["*"]


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.gis",
    "rest_framework",
    "dashboard",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],   # ghi đè giao diện trang quản trị (templates/admin/)
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


DATABASES = {
    "default": {
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "NAME": "uhi_webgis",
        "USER": "uhi_user",
        "PASSWORD": "123",
        "HOST": "127.0.0.1",
        "PORT": "5432",
    }
}


AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


LANGUAGE_CODE = "vi"

TIME_ZONE = "Asia/Ho_Chi_Minh"

USE_I18N = True

USE_TZ = True


STATIC_URL = "static/"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
# --- Cập nhật dữ liệu thực tế từ Google Earth Engine (dashboard/cap_nhat.py) ---
GEE_PROJECT = "wired-tea-470916-u2"
CAP_NHAT_TU_DONG = False    # True: khi chạy runserver tự kiểm tra ảnh Landsat mới theo lịch (mặc định tắt: quản trị viên tự cập nhật)
CAP_NHAT_MOI_GIO = 12       # khoảng cách giữa 2 lần tự cập nhật (giờ)
NGUONG_DU_LIEU_PCT = 30     # ngày có dưới ngưỡng này % diện tích có dữ liệu (mây che) bị coi là kém tin cậy

# --- Tài khoản người dùng (dashboard/views_tai_khoan.py) ---
LOGIN_URL = "/dang-nhap/"
LOGIN_REDIRECT_URL = "/tai-khoan/"
LOGOUT_REDIRECT_URL = "/"

# --- Quên mật khẩu: gửi email chứa đường link đặt lại mật khẩu (dashboard/views_tai_khoan.py) ---
# Mặc định (chạy trên máy cá nhân, chưa có máy chủ email): nội dung email được in ra cửa sổ chạy runserver.
# Để gửi email thật qua Gmail: đặt biến môi trường EMAIL_HOST_USER (địa chỉ Gmail) và EMAIL_HOST_PASSWORD
# (mật khẩu ứng dụng 16 ký tự tạo ở myaccount.google.com/apppasswords) trước khi chạy runserver.
import os as _os
if _os.environ.get("EMAIL_HOST_USER"):
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = _os.environ.get("EMAIL_HOST", "smtp.gmail.com")
    EMAIL_PORT = int(_os.environ.get("EMAIL_PORT", "587"))
    EMAIL_USE_TLS = True
    EMAIL_HOST_USER = _os.environ["EMAIL_HOST_USER"]
    EMAIL_HOST_PASSWORD = _os.environ.get("EMAIL_HOST_PASSWORD", "")
    DEFAULT_FROM_EMAIL = f"Atlas nhiệt đô thị TP.HCM <{EMAIL_HOST_USER}>"
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    DEFAULT_FROM_EMAIL = "Atlas nhiệt đô thị TP.HCM <no-reply@localhost>"
PASSWORD_RESET_TIMEOUT = 60 * 60 * 24      # đường link đặt lại mật khẩu có hiệu lực 24 giờ, dùng được một lần
