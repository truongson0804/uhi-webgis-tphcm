"""Phân quyền: người dùng (không đăng nhập) chỉ XEM; quản trị viên (đăng nhập /admin/, is_staff) được CẬP NHẬT dữ liệu
từ Google Earth Engine (lấy ngày chụp mới, tính lưới tháng/ngày)."""
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission

from .models import DailyObservation, UpdateLog


def la_admin(request):
    u = getattr(request, "user", None)
    return bool(u and u.is_authenticated and u.is_staff)


class ChiQuanTri(BasePermission):
    message = "Chỉ quản trị viên mới được cập nhật dữ liệu. Hãy đăng nhập trang quản trị."

    def has_permission(self, request, view):
        if not la_admin(request):   # báo lỗi tiếng Việt (mặc định DRF trả "Authentication credentials were not provided.")
            raise PermissionDenied(self.message)
        return True


def tinh_trang_cap_nhat():
    """Dữ liệu theo ngày đã được quản trị viên cập nhật đến ngày nào, lần cập nhật thành công gần nhất lúc nào."""
    den = DailyObservation.objects.order_by("-date").values_list("date", flat=True).first()
    ok = UpdateLog.objects.filter(status="xong").order_by("-finished_at").first()
    return {"cap_nhat_den": den, "cap_nhat_luc": ok.finished_at if ok else None}
