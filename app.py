import base64
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pandas as pd
import plotly.express as px
import requests
import streamlit as st

st.set_page_config(page_title="Yogurt Garden - Market Intelligence", page_icon="🍓", layout="wide")
BASE_DIR = Path(__file__).resolve().parent


def load_img(names):
    for n in names:
        p = BASE_DIR / n
        if p.exists() and p.is_file():
            ext = p.suffix.lower()
            mime = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
            return base64.b64encode(p.read_bytes()).decode("utf-8"), mime
    return "", "image/jpeg"


def parse_dt(val):
    if not val:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    s = str(val).strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        try:
            return datetime.strptime(s[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except Exception:
            return None


def get_topic(text):
    t = (text or "").lower()
    if any(k in t for k in ["giảm", "ưu đãi", "freeship", "combo", "tặng", "voucher", "khuyến mãi", "noel", "giáng sinh", "sale"]):
        return "Ưu đãi & Combo bán hàng"
    if any(k in t for k in ["healthy", "eat clean", "giảm cân", "dinh dưỡng", "protein", "tiêu hóa", "lợi khuẩn", "72h", "nguyên chất"]):
        return "Dinh dưỡng & Quy trình"
    if any(k in t for k in ["granola", "trái cây", "topping", "mật ong", "matcha", "socola", "dâu", "xoài", "hồng", "lê"]):
        return "Công thức & Hương vị mới"
    return "Thương hiệu & Đời sống"


def get_data(my_page, comp_urls, token, max_posts, days_back):
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days_back)
    all_pages = []
    if my_page.strip():
        all_pages.append((my_page.strip(), "Page Nhà"))
    for u in comp_urls[:10]:
        if u.strip():
            all_pages.append((u.strip(), "Đối thủ"))
    if not all_pages:
        return pd.DataFrame()

    if not token.strip():
        sample = [
            (0, "Page Nhà", "Yogurt Garden (Page Nhà)", my_page or "https://www.facebook.com/profile.php?id=61558845712653", "Công thức & Hương vị mới", "Sữa chua Hy Lạp vị dâu tây & hồng lê sánh mịn, đặt hũ ăn xế văn phòng hôm nay", 210, 28, 15),
            (1, "Đối thủ", "Lucas Greek Yogurt Vietnam", "https://www.facebook.com/lucasgreekyogurt", "Dinh dưỡng & Quy trình", "Quy trình ủ tách whey chuẩn vị Hy Lạp, giữ trọn đạm tự nhiên và độ dẻo mịn", 465, 62, 41),
            (2, "Đối thủ", "Sữa chua Hy Lạp Bubble", "https://www.facebook.com/suachuahylapbubble", "Công thức & Hương vị mới", "Hũ Greek Yogurt mix granola hạt dinh dưỡng và trái cây tươi theo mùa", 330, 44, 22),
            (4, "Đối thủ", "Việt Healthy", "https://www.facebook.com/viethealthy", "Ưu đãi & Combo bán hàng", "Combo bữa sáng eat-clean kèm sữa chua Hy Lạp giảm 15% cho đơn đặt trước", 275, 31, 19),
            (6, "Đối thủ", "Sữa chua dẻo Ting Tong", "https://www.facebook.com/suachuadeotingtong", "Thương hiệu & Đời sống", "Góc tụ tập cuối tuần cùng sữa chua dẻo cacao, matcha và trái cây tươi", 198, 25, 11),
        ]
        rows = []
        for d_ago, role, brand, purl, topic, txt, lk, cm, sh in sample:
            pdt = now - timedelta(days=d_ago)
            if pdt >= cutoff:
                rows.append({
                    "Phân loại": role, "Page / Thương hiệu": brand, "Link Page": purl,
                    "Nhóm Nội Dung": topic, "Nội dung bài đăng": txt,
                    "Likes": lk, "Comments": cm, "Shares": sh,
                    "Tổng tương tác": lk + cm + sh, "Ngày đăng": pdt.strftime("%Y-%m-%d"), "Link bài viết": purl,
                })
        return pd.DataFrame(rows)

    url = f"https://api.apify.com/v2/acts/apify~facebook-posts-scraper/run-sync-get-dataset-items?token={token.strip()}"
    role_map = {p.rstrip("/"): r for p, r in all_pages}
    payload = {"startUrls": [{"url": p} for p, _ in all_pages], "resultsLimit": max_posts, "onlyPostsNewerThan": cutoff.strftime("%Y-%m-%d")}
    resp = requests.post(url, json=payload, timeout=180)
    resp.raise_for_status()
    rows = []
    for item in resp.json():
        pdt = parse_dt(item.get("time") or item.get("timestamp"))
        if pdt is not None and pdt < cutoff:
            continue
        purl = (item.get("pageUrl") or item.get("facebookUrl") or "").rstrip("/")
        txt = item.get("text") or ""
        lk = int(item.get("likes") or 0)
        cm = int(item.get("comments") or 0)
        sh = int(item.get("shares") or 0)
        rows.append({
            "Phân loại": role_map.get(purl, "Đối thủ"),
            "Page / Thương hiệu": item.get("pageName") or purl,
            "Link Page": purl,
            "Nhóm Nội Dung": get_topic(txt),
            "Nội dung bài đăng": txt[:160] + ("..." if len(txt) > 160 else ""),
            "Likes": lk, "Comments": cm, "Shares": sh,
            "Tổng tương tác": lk + cm + sh,
            "Ngày đăng": pdt.strftime("%Y-%m-%d") if pdt else str(item.get("time") or "")[:10],
            "Link bài viết": item.get("url") or purl,
        })
    return pd.DataFrame(rows)


st.markdown("""
<style>
.stApp { background-color: #FAF5EA; color: #4A2C20; }
section[data-testid="stSidebar"] { background-color: #F4EAD5; border-right: 1px solid #E5D4B3; }
div[data-testid="stMetric"] { background-color: #FFFFFF; border: 1px solid #EADBC8; border-left: 5px solid #B8292F; border-radius: 14px; padding: 14px 18px; }
div[data-testid="stMetricLabel"] { color: #7A5444 !important; font-weight: 600; }
div[data-testid="stMetricValue"] { color: #B8292F !important; font-weight: 700; }
.stButton > button[kind="primary"] { background-color: #B8292F; color: #FFFFFF; border: none; border-radius: 10px; font-weight: 600; }
.cover-box { width: 100%; border-radius: 18px; overflow: hidden; border: 2px solid #EADBC8; margin-bottom: 12px; }
.cover-box img { width: 100%; max-height: 250px; object-fit: cover; display: block; }
.title-bar { background: linear-gradient(90deg, #4A2C20 0%, #B8292F 100%); color: #FFFDF9; padding: 14px 20px; border-radius: 14px; margin-bottom: 16px; }
.title-bar h2, .title-bar p { color: #FFFDF9; margin: 0; }
.title-bar p { font-size: 0.9rem; color: #FCECD2; margin-top: 4px; }
</style>
""", unsafe_allow_html=True)

logo_b64, logo_mime = load_img(["logo.jpg", "logo.png", "logo.jpeg"])
cover_b64, cover_mime = load_img
