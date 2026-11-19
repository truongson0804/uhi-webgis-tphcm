"""Lấy số liệu thật từ CSDL cho báo cáo -> data.json (chạy bằng python của venv dự án qua manage.py shell)."""
import json
from django.apps import apps
from django.db import connection
import django, rest_framework, psycopg2

out = {'counts': {}}
for m in apps.get_app_config('dashboard').get_models():
    out['counts'][m._meta.db_table] = m.objects.count()
with connection.cursor() as c:
    c.execute("select split_part(version(), ' ', 2)"); out['pg'] = c.fetchone()[0]
    c.execute("select postgis_lib_version(), postgis_geos_version()"); pv = c.fetchone(); out['postgis'] = pv[0]; out['geos'] = pv[1].split('-')[0]
    c.execute("""SELECT d.name_vi, COUNT(*), ROUND(AVG(g.lst)::numeric, 1), ROUND(AVG(g.tvdi)::numeric, 2)
                 FROM dashboard_gridcell g JOIN dashboard_district d ON d.id = g.district_id
                 WHERE g.year = 2026 AND g.lst >= 40 AND g.tvdi >= 0.8
                 GROUP BY d.name_vi ORDER BY 2 DESC LIMIT 8""")
    out['q18'] = [[r[0], r[1], float(r[2]), float(r[3])] for r in c.fetchall()]
    c.execute("""SELECT d.name_vi, COUNT(p.id), ROUND(AVG(p.lst)::numeric, 2)
                 FROM dashboard_district d LEFT JOIN dashboard_heatsamplepoint p ON p.year = 2026 AND ST_Contains(d.boundary, p.location)
                 WHERE d.name_vi IN ('Quận 1', 'Quận 3', 'Bình Thạnh', 'Cần Giờ') GROUP BY d.name_vi ORDER BY 1""")
    out['q14'] = [[r[0], r[1], float(r[2]) if r[2] is not None else None] for r in c.fetchall()]
    c.execute("""SELECT year, round(corr(tvdi, lst)::numeric, 2), round(corr(tvdi, ndvi)::numeric, 2) FROM dashboard_gridcell GROUP BY year ORDER BY year""")
    out['corrTvdi'] = [[r[0], float(r[1]), float(r[2])] for r in c.fetchall()]
out['django'] = django.get_version(); out['drf'] = rest_framework.VERSION; out['psycopg'] = psycopg2.__version__.split(' ')[0]
json.dump(out, open(r'D:/Do An Chuyen Nganh/tao_bao_cao/data.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
print(out['counts'], out['pg'], out['postgis'], out['q18'][:2])
