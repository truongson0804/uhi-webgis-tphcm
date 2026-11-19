"""Ghép ảnh bản đồ LST 7 năm (notebook mục 7b, thang 25–45°C) thành một hình cho phụ lục."""
import csv, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
M = r'D:/Do An Chuyen Nganh/uhi_webgis_django/dashboard/static/dashboard/maps'
rows = {int(r['year']): float(r['LST']) for r in csv.DictReader(open(r'D:/Do An Chuyen Nganh/uhi_webgis_django/dashboard/data/bang_tong_hop_UHI_TPHCM_2020_2026.csv', encoding='utf-8-sig'))}
plt.rcParams['font.family'] = 'Times New Roman'
fig, ax = plt.subplots(2, 4, figsize=(12, 6.8))
for i, y in enumerate(range(2020, 2027)):
    a = ax.flat[i]; im = Image.open(f'{M}/lst_{y}.png').convert('RGBA')
    bg = Image.new('RGBA', im.size, (235, 238, 242, 255)); bg.alpha_composite(im)
    a.imshow(bg); a.set_axis_off()
    a.set_title(f'{y} · LST TB {rows[y]:.2f}°C'.replace('.', ','), fontsize=13)
ax.flat[7].set_axis_off()
cm = LinearSegmentedColormap.from_list('lst', ['#040274', '#2b83ba', '#abdda4', '#ffffbf', '#fdae61', '#d7191c', '#780000'])
cax = fig.add_axes([0.77, 0.25, 0.02, 0.2])
cb = fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(25, 45), cmap=cm), cax=cax)
cb.set_label('LST (°C)', fontsize=12)
fig.text(0.86, 0.13, 'Thang màu cố định\n25–45°C cho mọi năm', ha='center', fontsize=11, style='italic')
fig.subplots_adjust(wspace=0.04, hspace=0.12, left=0.01, right=0.99, top=0.95, bottom=0.02)
fig.savefig('img/k_lst_7nam.png', dpi=200, bbox_inches='tight'); print('ok')
