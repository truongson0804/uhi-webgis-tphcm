"""Tài khoản người dùng: đăng ký, đăng nhập, trang cá nhân (khu vực quan tâm, bản đồ đã lưu), đổi mật khẩu.

Người dùng đăng nhập vẫn chỉ có quyền XEM; quyền cập nhật dữ liệu từ GEE chỉ dành cho quản trị viên (quyen.py).
"""
from django import forms
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, PasswordResetForm, SetPasswordForm, UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth.views import (LoginView, PasswordChangeView, PasswordResetCompleteView, PasswordResetConfirmView,
                                       PasswordResetDoneView, PasswordResetView)
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import PROVINCE_VI, District, SavedMap, UserProfile
from .du_bao import NAM_MOI, nam_cuoi
from .quyen import la_admin, tinh_trang_cap_nhat
from urllib.parse import parse_qs

# tên + dải màu của 6 lớp (giống chú giải trên trang Bản đồ) để vẽ thẻ "bản đồ đã lưu"
LOP_BD = {
    "lst": ("Nhiệt độ bề mặt", "LST", ["#FFF7BC", "#FEC44F", "#EC7014", "#8C2D04"]),
    "ndvi": ("Chỉ số thực vật", "NDVI", ["#8C510A", "#DFC27D", "#7FBC41", "#1B5E20"]),
    "ndbi": ("Chỉ số xây dựng", "NDBI", ["#2166AC", "#92C5DE", "#F4A261", "#B2182B"]),
    "ndwi": ("Chỉ số nước", "NDWI", ["#A6611A", "#D9C98F", "#5AB4A6", "#01665E"]),
    "utfvi": ("Cường độ đảo nhiệt", "UTFVI", ["#0E9488", "#EAB308", "#C77B12", "#9F1C2E"]),
    "tvdi": ("Chỉ số khô hạn", "TVDI", ["#1A9850", "#A6D96A", "#FDAE61", "#D73027"]),
}


def _mo_ta_ban_do(b, khu_vuc):
    """Tách tham số đã lưu (layer, year/thang/ngay, area) thành nhãn dễ đọc cho thẻ bản đồ."""
    q = {k: v[0] for k, v in parse_qs(b.tham_so).items()}
    ten_lop, ma, mau = LOP_BD.get(q.get("layer", "lst"), LOP_BD["lst"])
    if q.get("ngay"):
        y, m, d = (q["ngay"].split("-") + ["", "", ""])[:3]
        ky, loai_ky = f"Ngày {d}/{m}/{y}", "Theo ngày"
    elif q.get("thang"):
        ky, loai_ky = f"Tháng {q['thang']}/{q.get('year', '')}", "Theo tháng"
    else:
        ky, loai_ky = f"Mùa khô {q.get('year', '')}", "Theo năm"
    return {"b": b, "lop": ten_lop, "ma": ma, "ky": ky, "loai_ky": loai_ky,
            "khu_vuc": khu_vuc.get(q.get("area", "all"), "Toàn vùng").strip(),
            "dai_mau": "linear-gradient(90deg," + ",".join(mau) + ")"}

KIEU_O = {"class": "o-nhap"}


class DangKyForm(UserCreationForm):
    email = forms.EmailField(label="Email", required=False, help_text="Không bắt buộc.")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")
        labels = {"username": "Tên đăng nhập"}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for f in self.fields.values():
            f.widget.attrs.update(KIEU_O)

    def save(self, commit=True):
        u = super().save(commit=False)
        u.email = self.cleaned_data.get("email", "")
        if commit:
            u.save()
        return u


class DangNhapForm(AuthenticationForm):
    """Một cửa đăng nhập chung: quyền được phân sau khi đăng nhập (admin → /admin/, người dùng → trang cá nhân)."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fields["username"].label = "Tên đăng nhập"
        for f in self.fields.values():
            f.widget.attrs.update(KIEU_O)


class DoiMatKhauForm(PasswordChangeForm):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for f in self.fields.values():
            f.widget.attrs.update(KIEU_O)


# ---------------- Quên mật khẩu: nhập email -> nhận đường link (hiệu lực 24 giờ, dùng một lần) -> đặt mật khẩu mới
class QuenMatKhauForm(PasswordResetForm):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fields["email"].label = "Email đã đăng ký"
        self.fields["email"].widget.attrs.update({**KIEU_O, "placeholder": "vd: ten@gmail.com", "autofocus": True})


class DatLaiMatKhauForm(SetPasswordForm):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for f in self.fields.values():
            f.widget.attrs.update(KIEU_O)


class QuenMatKhauView(PasswordResetView):
    # Luôn báo "đã gửi" dù email có tồn tại hay không, để người khác không dò được email nào đã đăng ký
    template_name = "tai_khoan/quen_mat_khau.html"
    form_class = QuenMatKhauForm
    email_template_name = "tai_khoan/email_dat_lai.txt"
    subject_template_name = "tai_khoan/email_tieu_de.txt"
    success_url = reverse_lazy("quen-mat-khau-da-gui")


class QuenMatKhauDaGuiView(PasswordResetDoneView):
    template_name = "tai_khoan/quen_mat_khau_da_gui.html"


class DatLaiMatKhauView(PasswordResetConfirmView):
    template_name = "tai_khoan/dat_lai_mat_khau.html"
    form_class = DatLaiMatKhauForm
    success_url = reverse_lazy("dat-lai-mat-khau-xong")


class DatLaiMatKhauXongView(PasswordResetCompleteView):
    template_name = "tai_khoan/dat_lai_mat_khau_xong.html"


class DangNhapView(LoginView):
    template_name = "tai_khoan/dang_nhap.html"
    authentication_form = DangNhapForm
    redirect_authenticated_user = True

    def get_success_url(self):
        # phân quyền sau khi đăng nhập: quản trị viên vào trang quản trị dữ liệu, người dùng vào trang cá nhân
        # (bỏ qua ?next= trỏ tới trang của vai trò khác)
        nxt = self.get_redirect_url()
        if self.request.user.is_staff:
            return nxt if nxt.startswith("/admin/") else str(reverse_lazy("admin:index"))
        return nxt if nxt and not nxt.startswith("/admin/") else str(reverse_lazy("tai-khoan"))


class DoiMatKhauView(PasswordChangeView):
    template_name = "tai_khoan/doi_mat_khau.html"
    form_class = DoiMatKhauForm
    success_url = reverse_lazy("tai-khoan")

    def form_valid(self, form):
        messages.success(self.request, "Đã đổi mật khẩu.")
        return super().form_valid(form)


def dang_ky(request):
    if request.user.is_authenticated:
        return redirect("admin:index" if request.user.is_staff else "tai-khoan")
    form = DangKyForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        u = form.save()
        UserProfile.objects.create(user=u)
        login(request, u)
        messages.success(request, f"Chào mừng {u.username}! Tài khoản đã được tạo.")
        return redirect("tai-khoan")
    return render(request, "tai_khoan/dang_ky.html", {"form": form})


def _cac_khu_vuc():
    ds = [("all", "Toàn vùng (3 tỉnh cũ)")]
    for p, ten in PROVINCE_VI.items():
        ds.append((f"province:{p}", f"Toàn {ten}"))
        ds += [(f"district:{d.id}", f"  {d.name_vi} ({ten})") for d in District.objects.filter(province=p).order_by("name_vi")]
    return ds


@login_required
def tai_khoan(request):
    if request.user.is_staff:   # quản trị viên quản lý dữ liệu ở /admin/, không có trang cá nhân người dùng
        return redirect("admin:index")
    ho_so, _ = UserProfile.objects.get_or_create(user=request.user)
    khu_vuc = dict(_cac_khu_vuc())
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        kv = request.POST.get("khu_vuc", "all")
        try:
            forms.EmailField(required=False).clean(email)
        except forms.ValidationError:
            messages.error(request, "Email không hợp lệ.")
            return redirect("tai-khoan")
        request.user.email = email
        request.user.save(update_fields=["email"])
        ho_so.khu_vuc = kv if kv in khu_vuc else "all"
        ho_so.save(update_fields=["khu_vuc"])
        messages.success(request, "Đã lưu thông tin tài khoản.")
        return redirect("tai-khoan")
    ban_do = [_mo_ta_ban_do(b, khu_vuc) for b in request.user.ban_do_da_luu.all()]
    return render(request, "tai_khoan/tai_khoan.html", {
        "ho_so": ho_so, "khu_vuc": _cac_khu_vuc(), "ten_khu_vuc": khu_vuc.get(ho_so.khu_vuc, "Toàn vùng").strip(),
        "ban_do": ban_do, "so_ap2026": sum(1 for x in ban_do if x["b"].ap2026),
        "dang_ap2026": nam_cuoi(request) == NAM_MOI, "la_admin": la_admin(request), **tinh_trang_cap_nhat()})


# ---------------- API bản đồ đã lưu (chỉ người dùng đã đăng nhập, mỗi người chỉ thấy / xoá của mình)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_luu_ban_do(request):
    if request.user.is_staff:
        return Response({"detail": "Lưu bản đồ là chức năng của tài khoản người dùng, không dành cho tài khoản quản trị."}, status=403)
    ten = (request.data.get("ten") or "").strip()[:120]
    tham_so = (request.data.get("tham_so") or "").strip().lstrip("?")[:300]
    if not ten or not tham_so:
        return Response({"detail": "Thiếu tên hoặc tham số bản đồ."}, status=400)
    if request.user.ban_do_da_luu.count() >= 50:
        return Response({"detail": "Mỗi tài khoản lưu tối đa 50 bản đồ — hãy xoá bớt ở trang cá nhân."}, status=400)
    b = SavedMap.objects.create(user=request.user, ten=ten, tham_so=tham_so, ap2026=bool(request.data.get("ap2026")))
    return Response({"id": b.id, "ten": b.ten, "thong_bao": f"Đã lưu “{b.ten}” vào trang cá nhân."}, status=201)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def api_xoa_ban_do(request, pk):
    n, _ = SavedMap.objects.filter(pk=pk, user=request.user).delete()
    return Response(status=204 if n else 404)
