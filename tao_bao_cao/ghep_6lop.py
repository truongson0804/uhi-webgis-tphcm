"""Ghép ảnh bản đồ + chú giải của 6 lớp chỉ số (trang bản đồ, năm 2026) thành lưới 3 × 2."""
import sys
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding='utf-8')
L = [('lst', 'a) Nhiệt độ bề mặt LST'), ('utfvi', 'b) Đảo nhiệt UTFVI'), ('ndvi', 'c) Cây xanh NDVI'),
     ('ndbi', 'd) Bê tông NDBI'), ('ndwi', 'e) Độ ẩm NDWI'), ('tvdi', 'f) Khô hạn TVDI')]
font = ImageFont.truetype('C:/Windows/Fonts/times.ttf', 44)
tiles = []
for k, title in L:
    m = Image.open(f'img/l_{k}.png').convert('RGB'); g = Image.open(f'img/lg_{k}.png').convert('RGB')
    m = m.crop((0, int(m.height * .04), int(m.width * .78), int(m.height * .96)))   # bỏ phần biển trống bên phải
    W = 900; m = m.resize((W, int(m.height * W / m.width))); g = g.resize((W, int(g.height * W / g.width)))
    t = Image.new('RGB', (W, 70 + m.height + g.height), 'white'); d = ImageDraw.Draw(t)
    d.text((W // 2, 35), title, font=font, fill='black', anchor='mm'); t.paste(m, (0, 70)); t.paste(g, (0, 70 + m.height)); tiles.append(t)
H = max(t.height for t in tiles); gap = 30
out = Image.new('RGB', (3 * 900 + 2 * gap, 2 * H + gap), 'white')
for i, t in enumerate(tiles): out.paste(t, ((i % 3) * (900 + gap), (i // 3) * (H + gap)))
out.save('img/w_6lop.png'); print(out.size)
