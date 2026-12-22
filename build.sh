#!/usr/bin/env bash
# 只要任何一行指令失敗，立即停止建置並報錯（避免帶著錯誤上線）
set -o errexit

# 1. 安裝專案所有 Python 依賴套件
pip install -r requirements.txt

# 2. 收集並壓縮所有 CSS / JS / 圖片到 STATIC_ROOT（供 WhiteNoise 託管）
python manage.py collectstatic --no-input

# 3. 自動執行資料庫遷移（在 Supabase 建立或更新資料表）
python manage.py migrate

# 4. （選用）自動匯入你的初始 CSV 資料（因為你有寫 ON CONFLICT DO NOTHING，重複執行也完全安全）
# python manage.py import_data