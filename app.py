import base64
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pandas as pd
import plotly.express as px
import requests
import streamlit as st

st.set_page_config(
    page_title="Yogurt Garden - Market Intelligence",
    page_icon="🍓",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent


def find_image_base64(candidates: list) -> tuple:
    for name in candidates:
        p = BASE_DIR / name
        if p.exists() and p.is_file():
            ext = p.suffix.lower()
            mime = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
            return base64.b64encode(p.read_bytes()).decode("utf-8"), mime
    prefix = "logo" if "logo" in "".join(candidates).lower() else "cover"
    for p in BASE_DIR.iterdir():
        if p.is_file() and prefix in p.stem.lower() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
            ext = p.suffix.lower()
            mime = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
            return base64.b64encode(p.read_bytes()).decode("utf-8"), mime
    return "", "image/jpeg"


def parse_post_date(raw_time):
    if not raw_time:
        return None
    if isinstance(raw_time, datetime):
        return raw_time if raw_time.tzinfo else raw_time.replace(tzinfo=timezone.utc)
    s = str(raw_time).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        try:
            dt = datetime.strptime(s[:10], "%Y-%m-%d")
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            return None


def classify_post_topic(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["giảm", "ưu đãi", "freeship", "combo", "tặng", "voucher", "khuyến mãi", "noel", "giáng sinh", "sale"]):
        return "Ưu đãi & Combo bán hàng"
    if any(k in t for k in ["healthy", "eat clean", "giảm cân", "dinh dưỡng", "protein", "tiêu hóa", "lợi khuẩn", "72h", "nguyên chất"]):
        return "Dinh dưỡng & Quy trình"
    if any(k in t for k in ["granola", "trái cây", "topping", "mật ong", "matcha", "socola", "dâu", "xoài", "hồng", "lê"]):
        return "Công thức & Hương vị mới"
    return "Thương hiệu & Đời sống"


def build_sample_df(my_page_url: str, now_utc: datetime, days_back: int = 7) -> pd.DataFrame:
    cutoff_dt = now_utc - timedelta(days=days_back)
    raw_items = [
        (0, "Page Nhà", "Yogurt Garden (Page Nhà)", my_page_url, "Công thức & Hương vị mới",
         "Sữa chua Hy Lạp vị dâu tây & hồng lê sánh mịn, đặt hũ ăn xế văn phòng hôm nay", 210, 28, 15, my_page_url),
        (1, "Đối thủ", "Lucas Greek Yogurt Vietnam", "https://www.facebook.com/lucasgreekyogurt", "Dinh dưỡng & Quy trình",
         "Quy trình ủ tách whey chuẩn vị Hy Lạp, giữ trọn đạm tự nhiên và độ dẻo mịn", 465, 62, 41, "https://www.facebook.com/lucasgreekyogurt"),
        (2, "Đối thủ", "Sữa chua Hy Lạp Bubble", "https://www.facebook.com/suachuahylapbubble", "Công thức & Hương vị mới",
         "Hũ Greek Yogurt mix granola hạt dinh dưỡng và trái cây tươi theo mùa", 330, 44, 22, "https://www.facebook.com/suachuahylapbubble"),
        (4, "Đối thủ", "Việt Healthy", "https://www.facebook.com/viethealthy", "Ưu đãi & Combo bán hàng",
         "Combo bữa sáng eat-clean kèm sữa chua Hy Lạp giảm 15% cho đơn đặt trước", 275, 31, 19, "https://www.facebook.com/viethealthy"),
        (6, "Đối thủ", "Sữa chua dẻo Ting Tong", "https://www.facebook.com/suachuadeotingtong", "Thương hiệu & Đời sống",
         "Góc tụ tập cuối tuần cùng sữa chua dẻo cacao, matcha và trái cây tươi", 198, 25, 11, "https://www.facebook.com/suachuadeotingtong"),
    ]
    rows = []
    for days_ago, role, brand, page_url, topic, content, likes, comments, shares, post_url in raw_items:
        post_dt = now_utc - timedelta(days=days_ago)
        if post_dt < cutoff_dt:
            continue
        rows.append({
            "Phân loại": role,
            "Page / Thương hiệu": brand,
            "Link Page": page_url,
            "Nhóm Nội Dung": topic,
            "Nội dung bài đăng": content,
            "Likes": likes,
            "Comments": comments,
            "Shares": shares,
            "Tổng tương tác": likes + comments + shares,
            "Ngày đăng": post_dt.strftime("%Y-%m-%d"),
            "Link bài viết": post_url,
        })
    return pd.DataFrame(rows)


def fetch_facebook_posts(my_page_url: str, competitor_urls: list, apify_token: str, max_posts: int = 15, days_back: int = 7) -> pd.DataFrame:
    now_utc = datetime.now(timezone.utc)
    cutoff_dt = now_utc - timedelta(days=days_back)
    cutoff_date_str = cutoff_dt.strftime("%Y-%m-%d")

    all_urls = []
    if my_page_url.strip():
        all_urls.append({"url": my_page_url.strip(), "role": "Page Nhà"})
    for u in competitor_urls[:10]:
        if u.strip():
            all_urls.append({"url": u.strip(), "role": "Đối thủ"})

    if not all_urls:
        return pd.DataFrame()
