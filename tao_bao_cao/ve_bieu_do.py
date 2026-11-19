"""Vẽ biểu đồ kết quả cho báo cáo từ đúng các tệp kết quả của notebook (dashboard/data) và API điểm mẫu."""
import csv, json, sys, urllib.request
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')
D = Path(r'D:/Do An Chuyen Nganh/uhi_webgis_django/dashboard/data')
OUT = Path(__file__).parent / 'img'
plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 12, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': '#dddddd', 'grid.linewidth': 0.6, 'savefig.dpi': 220, 'savefig.bbox': 'tight'})
rd = lambda f: list(csv.DictReader(open(D / f, encoding='utf-8-sig')))
vn = lambda x, d=2: f'{x:.{d}f}'.replace('.', ',').replace('-', '−')
sg = lambda x: ('− ' if x < 0 else '+ ') + vn(abs(x))

# 1. Xu hướng LST và NDVI
t = rd('bang_tong_hop_UHI_TPHCM_2020_2026.csv')
y = [int(r['year']) for r in t]; lst = [float(r['LST']) for r in t]; ndvi = [float(r['NDVI']) for r in t]
fig, a1 = plt.subplots(figsize=(8, 4.2))
a1.plot(y, lst, '-o', color='#c2410c', lw=2.2, label='LST trung bình (°C)')
for xx, v in zip(y, lst): a1.annotate(vn(v), (xx, v), textcoords='offset points', xytext=(0, 8), ha='center', fontsize=10)
a1.set_ylabel('LST (°C)'); a1.set_xlabel('Năm')
a2 = a1.twinx(); a2.plot(y, ndvi, '--s', color='#2e7d32', lw=1.6, label='NDVI trung bình'); a2.set_ylabel('NDVI'); a2.grid(False)
a2.spines['right'].set_visible(True)
h = a1.get_legend_handles_labels(); h2 = a2.get_legend_handles_labels()
a1.legend(h[0] + h2[0], h[1] + h2[1], loc='lower left', frameon=False)
fig.savefig(OUT / 'k_xuhuong.png'); plt.close(fig)

# 2. Tương quan năm 2026 (điểm mẫu thật từ API)
pts = json.load(urllib.request.urlopen('http://127.0.0.1:8000/api/heat-points/?year=2026'))['points']
P = np.array([[p[2], p[3], p[4]] for p in pts if None not in p[2:5]])
fig, ax = plt.subplots(1, 2, figsize=(10, 4.2))
for a, col, name, c in [(ax[0], 1, 'NDVI', '#2e7d32'), (ax[1], 2, 'NDBI', '#b2182b')]:
    x, yy = P[:, col], P[:, 0]; r = np.corrcoef(x, yy)[0, 1]; k, b = np.polyfit(x, yy, 1)
    a.scatter(x, yy, s=5, alpha=.35, color=c, edgecolors='none')
    xs = np.linspace(x.min(), x.max(), 10); a.plot(xs, k * xs + b, color='#111', lw=1.6)
    a.set_xlabel(name); a.set_ylabel('LST (°C)'); a.set_title(f'LST theo {name} (r = {vn(r)}, n = {len(x)})', fontsize=12)
fig.tight_layout(); fig.savefig(OUT / 'k_tuongquan.png'); plt.close(fig)

# 3. Dự báo LST
f = rd('du_bao_lst.csv')
fy = [int(r['year']) for r in f]
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.plot(y, lst, '-o', color='#c2410c', lw=2.2, label='Quan trắc 2020–2026')
ax.plot([y[-1]] + fy, [lst[-1]] + [float(r['lst_linear']) for r in f], '--s', color='#111', label=f"Tuyến tính (R² = {vn(float(f[0]['r2_linear']), 3)})")
ax.plot([y[-1]] + fy, [lst[-1]] + [float(r['lst_poly']) for r in f], ':^', color='#777', label=f"Đa thức bậc 2 (R² = {vn(float(f[0]['r2_poly']), 3)})")
ax.axvline(2026.5, color='#999', lw=.8); ax.set_xlabel('Năm'); ax.set_ylabel('LST (°C)'); ax.legend(frameon=False, loc='lower left')
fig.savefig(OUT / 'k_dubao.png'); plt.close(fig)

# 4. Đô thị hoá Markov
u = rd('do_thi_hoa_markov.csv')
uo = [r for r in u if r['is_forecast'].lower() != 'true']; us = [r for r in u if r['is_forecast'].lower() == 'true']
fig, ax = plt.subplots(figsize=(8, 3.8))
ax.plot([int(r['year']) for r in uo], [float(r['urban_ratio_percent']) for r in uo], '-o', color='#111', lw=2.2, label='Quan trắc (ESA WorldCover)')
ax.plot([int(uo[-1]['year'])] + [int(r['year']) for r in us], [float(uo[-1]['urban_ratio_percent'])] + [float(r['urban_ratio_percent']) for r in us],
        '--o', color='#777', ms=4, label='Mô phỏng chuỗi Markov')
for r in [uo[0], uo[-1], *[x for x in us if x['year'] in ('2026', '2030')]]:
    ax.annotate(vn(float(r['urban_ratio_percent'])) + '%', (int(r['year']), float(r['urban_ratio_percent'])), textcoords='offset points', xytext=(0, 8), ha='center', fontsize=10)
ax.set_xlabel('Năm'); ax.set_ylabel('% diện tích đô thị'); ax.legend(frameon=False, loc='lower right')
fig.savefig(OUT / 'k_markov.png'); plt.close(fig)

# 5. Không gian LST–NDVI và cạnh khô / ướt TVDI năm 2026
e = {int(r['year']): r for r in rd('tvdi_theo_nam.csv')}[2026]
fig, ax = plt.subplots(figsize=(8, 4.6))
ax.scatter(P[:, 1], P[:, 0], s=5, alpha=.35, color='#555', edgecolors='none', label='Điểm mẫu 100 m năm 2026')
xs = np.linspace(0.1, 0.8, 10)
ax.plot(xs, float(e['dry_a']) + float(e['dry_b']) * xs, color='#d73027', lw=2,
        label=f"Cạnh khô: LSTmax = {vn(float(e['dry_a']))} {sg(float(e['dry_b']))}·NDVI (R² = {vn(float(e['dry_r2']))})")
ax.plot(xs, float(e['wet_a']) + float(e['wet_b']) * xs, color='#1a9850', lw=2,
        label=f"Cạnh ướt: LSTmin = {vn(float(e['wet_a']))} {sg(float(e['wet_b']))}·NDVI (R² = {vn(float(e['wet_r2']))})")
ax.set_xlabel('NDVI'); ax.set_ylabel('LST (°C)'); ax.legend(frameon=False, fontsize=10, loc='upper right')
fig.savefig(OUT / 'k_tvdi_khonggian.png'); plt.close(fig)

# 6. Tỉ lệ diện tích các mức TVDI theo năm
z = rd('tvdi_phan_cap.csv')
labels = ['Rất ẩm', 'Ẩm', 'Bình thường', 'Khô', 'Rất khô']; colors = ['#1a9850', '#91cf60', '#fee08b', '#fc8d59', '#d73027']
share = {k: [] for k in labels}
for yy in y:
    rows = {r['class_name']: float(r['area_km2']) for r in z if int(r['year']) == yy}
    tot = sum(rows[k] for k in labels)
    for k in labels: share[k].append(rows[k] / tot * 100)
fig, ax = plt.subplots(figsize=(8, 4.2)); bottom = np.zeros(len(y))
for k, c in zip(labels, colors):
    ax.bar(y, share[k], bottom=bottom, color=c, label=k, width=.65, edgecolor='white', lw=.5); bottom += share[k]
ax.set_ylabel('% diện tích đất có dữ liệu'); ax.set_xlabel('Năm'); ax.set_ylim(0, 100); ax.grid(axis='x', visible=False)
ax.legend(frameon=False, ncol=5, loc='upper center', bbox_to_anchor=(.5, 1.12), fontsize=10)
fig.savefig(OUT / 'k_tvdi_phancap.png'); plt.close(fig)
print('xong', sorted(p.name for p in OUT.glob('k_*.png')))
