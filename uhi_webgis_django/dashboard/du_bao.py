"""Dự báo theo năm bằng 2 mô hình của notebook mục 11/11c (hồi quy tuyến tính và đa thức bậc 2,
bình phương tối thiểu), tính lại trên web cho giai đoạn đang chọn (2020–2025 hoặc có áp năm 2026).

Kiểm định ngược: học các năm trước năm cuối, đoán năm cuối, so với giá trị đo thật.
Khi giai đoạn là 2020–2026, kết quả trùng với notebook (đã kiểm tra trong kiem_thu).
"""
import statistics as st

NAM_GOC_CUOI = 2025   # giai đoạn phân tích chính 2020–2025
NAM_MOI = 2026        # năm cập nhật liên tục, chỉ đưa vào khi bật "Áp dữ liệu 2026"
NAM_DU_BAO_CUOI = 2030


def nam_cuoi(request):
    """Năm cuối của giai đoạn đang xem: 2026 nếu bật công tắc (cookie hoặc ?ap2026=1), ngược lại 2025."""
    v = request.GET.get("ap2026", request.COOKIES.get("ap2026"))
    return NAM_MOI if v == "1" else NAM_GOC_CUOI


def _giai(a, b):
    """Giải hệ tuyến tính nhỏ a·x = b (khử Gauss có chọn trụ)."""
    n = len(b)
    m = [list(a[i]) + [b[i]] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c:
                f = m[r][c] / m[c][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] for i in range(n)]


def khop(nam, gia_tri, bac):
    """Hệ số đa thức bậc `bac` (0..bac) theo biến x = năm − 2020 (dời gốc cho ổn định số học)."""
    xs = [y - 2020 for y in nam]
    a = [[sum(x ** (i + j) for x in xs) for j in range(bac + 1)] for i in range(bac + 1)]
    b = [sum(v * x ** i for x, v in zip(xs, gia_tri)) for i in range(bac + 1)]
    return _giai(a, b)


def tinh(he_so, nam):
    x = nam - 2020
    return sum(c * x ** i for i, c in enumerate(he_so))


def r2(he_so, nam, gia_tri):
    tb = st.fmean(gia_tri)
    ss = sum((v - tb) ** 2 for v in gia_tri)
    return 1 - sum((v - tinh(he_so, y)) ** 2 for y, v in zip(nam, gia_tri)) / ss if ss else None


def du_bao(chuoi, cuoi):
    """chuoi: [(năm, giá trị)]; dùng các năm ≤ cuoi. Trả về None nếu quá ít điểm."""
    s = sorted((y, v) for y, v in chuoi if v is not None and y <= cuoi)
    if len(s) < 4:
        return None
    nam, gt = [y for y, _ in s], [v for _, v in s]
    lin, pol = khop(nam, gt, 1), khop(nam, gt, 2)
    hoc, cuoi_that = s[:-1], s[-1]   # kiểm định ngược: bỏ năm cuối khi học
    nh, gh = [y for y, _ in hoc], [v for _, v in hoc]
    bl, bp = khop(nh, gh, 1), khop(nh, gh, 2)
    return {
        "giai_doan": [nam[0], nam[-1]], "so_nam": len(nam),
        "forecast": [{"year": y, "linear": tinh(lin, y), "poly": tinh(pol, y)} for y in range(nam[-1] + 1, NAM_DU_BAO_CUOI + 1)],
        "r2_linear": r2(lin, nam, gt), "r2_poly": r2(pol, nam, gt),
        "xu_huong": lin[1],   # hệ số góc tuyến tính (đơn vị/năm)
        "trung_binh": st.fmean(gt),
        "backtest": {"year": cuoi_that[0], "train": [nh[0], nh[-1]], "actual": cuoi_that[1],
                     "pred_linear": tinh(bl, cuoi_that[0]), "pred_poly": tinh(bp, cuoi_that[0])},
    }


def tom_tat(kq):
    """Phần rút gọn để so sánh 'chưa áp 2026' với 'đã áp 2026'."""
    if not kq:
        return None
    f = {r["year"]: r for r in kq["forecast"]}
    return {"giai_doan": kq["giai_doan"], "trung_binh": kq["trung_binh"], "xu_huong": kq["xu_huong"],
            "r2_linear": kq["r2_linear"], "r2_poly": kq["r2_poly"],
            "linear_2030": f[NAM_DU_BAO_CUOI]["linear"], "poly_2030": f[NAM_DU_BAO_CUOI]["poly"]}
