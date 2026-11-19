# Bộ tạo báo cáo Word (đồ án chuyên ngành)

Tạo lại tệp `1250080162_Đậu Trường Sơn_BaoCaoDoAn.docx` theo quy định trình bày của Khoa CNTT.
Mọi số liệu trong báo cáo được lấy từ CSDL/API của WebGIS và tệp kết quả notebook, nên phải chạy máy chủ web trước.

## Cấu trúc
| Tệp | Nội dung |
|---|---|
| `lib.js` | Định dạng chung: A4, lề 2-2-3-2 cm, Times New Roman 13, giãn dòng 1,5; hàm hình, bảng, mã nguồn |
| `phan_dau.js` | Bìa, bìa trong, lời cảm ơn, cam đoan, nhận xét GVHD/phản biện, lịch làm việc, tóm tắt, viết tắt, Mở đầu |
| `chuong1.js`, `chuong2.js`, `chuong3.js` | Ba chương nội dung |
| `phan_cuoi.js` | Kết luận, phụ lục, tài liệu tham khảo (số thứ tự trích dẫn tự sinh) |
| `build.js` | Ghép tài liệu, header/footer, mục lục, danh mục hình/bảng |
| `so_do.html` + `render_sodo.js` | Vẽ sơ đồ kiến trúc, use case, tuần tự, hoạt động, sitemap → `img/d_*.png` |
| `chup_web.js` | Chụp ảnh giao diện WebGIS → `img/w_*.png` |
| `ve_bieu_do.py` | Vẽ biểu đồ kết quả từ dữ liệu notebook → `img/k_*.png` |
| `prep.py` | Lấy số dòng các bảng, kết quả truy vấn mẫu từ CSDL → `data.json` |

## Cách chạy lại
```
cd "D:\Do An Chuyen Nganh\tao_bao_cao"
npm install                                  # lần đầu
# 1. Chạy máy chủ web (cửa sổ khác): python manage.py runserver
# 2. Số liệu CSDL:
..\uhi_webgis_django\venv\Scripts\python.exe ..\uhi_webgis_django\manage.py shell -c "exec(open(r'D:/Do An Chuyen Nganh/tao_bao_cao/prep.py', encoding='utf8').read())"
# 3. (tuỳ chọn) vẽ lại hình: node render_sodo.js ; node chup_web.js ; python ve_bieu_do.py
# 4. Tạo báo cáo:
node build.js BaoCao.docx
```
Sau đó mở `BaoCao.docx` bằng Word, bấm chuột phải vào Mục lục → **Update Field → Update entire table**
(làm tương tự với Danh mục hình, Danh mục bảng) rồi lưu.
