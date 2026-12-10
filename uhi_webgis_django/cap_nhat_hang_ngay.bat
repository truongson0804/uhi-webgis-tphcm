@echo off
REM Cập nhật dữ liệu Landsat mới nhất từ Google Earth Engine (dùng cho Task Scheduler của Windows)
cd /d "%~dp0"
venv\Scripts\python.exe manage.py cap_nhat_du_lieu --nguon lich >> cap_nhat.log 2>&1
