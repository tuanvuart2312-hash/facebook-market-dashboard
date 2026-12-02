import base64
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pandas as pd
import plotly.express as px
import requests
import streamlit as st

st.set_page_config(page_title="Yogurt Garden - Market Intelligence", page_icon="🍓", layout="wide")
BASE_DIR = Path(__file__).resolve().parent


def load_img(names, keyword):
    # 1. Tìm theo danh sách tên chuẩn
    for n in names:
        p = BASE_DIR / n
        if p.exists() and p.is_file():
            ext = p.suffix.lower()
            mime = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
            return base64.b64encode(p.read_bytes()).decode("utf-8"), mime

    # 2. Tự dò file ảnh có chứa từ khóa logo / cover
    img_exts = {".jpg", ".jpeg", ".png", ".webp"}
    all_imgs = sorted([p for p in BASE_DIR.iterdir() if p.is_file() and p.suffix.lower() in img_exts])
    for p in all_imgs:
        if keyword in p.stem.lower():
            ext = p.suffix.lower()
            mime = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
            return base64.b64encode(p.read_bytes()).decode("utf-8"), mime

    # 3. Dự phòng: tự nhận diện theo kích thước/tên nếu chỉ có 2 file ảnh gốc (tên dài từ Facebook)
    if len(all_imgs) >= 2:
        # File tên chứa 8770942601023751397 là logo, file chứa 1005836864963081051 là cover
        target_id = "8770942601023751397" if keyword == "logo" else "1005836864963081051"
        for p in all_imgs:
            if target_id in p.stem:
                ext = p.suffix.lower()
                mime = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
                return base64.b64encode(p.read_bytes()).decode("utf-8"), mime
        pick = all_imgs[1] if keyword == "logo" else all_imgs[0]
        ext = pick.suffix.lower()
        mime = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
        return base64.b64encode(pick.read_bytes()).decode("utf-8"), mime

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
        default_url = my_page.strip() or "https://www.facebook.com/profile.php?id=61558845712653"
        sample = [
            (0, "Page Nhà", "Yogurt Garden (Page Nhà)", default_url, "Công thức & Hương vị mới", "Sữa chua Hy Lạp vị dâu tây & hồng lê sánh mịn, đặt hũ ăn xế văn phòng hôm nay", 210, 28, 15),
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
                    "Phân loại": role,
                    "Page / Thương hiệu": brand,
                    "Link Page": purl,
                    "Nhóm Nội Dung": topic,
                    "Nội dung bài đăng": txt,
                    "Likes": lk,
                    "Comments": cm,
                    "Shares": sh,
                    "Tổng tương tác": lk + cm + sh,
                    "Ngày đăng": pdt.strftime("%Y-%m-%d"),
                    "Link bài viết": purl,
                })
        return pd.DataFrame(rows)

    url = f"https://api.apify.com/v2/acts/apify~facebook-posts-scraper/run-sync-get-dataset-items?token={token.strip()}"
    role_map = {p.rstrip("/"): r for p, r in all_pages}
    payload = {
        "startUrls": [{"url": p} for p, _ in all_pages],
        "resultsLimit": max_posts,
        "onlyPostsNewerThan": cutoff.strftime("%Y-%m-%d"),
    }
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
            "Likes": lk,
            "Comments": cm,
            "Shares": sh,
            "Tổng tương tác": lk + cm + sh,
            "Ngày đăng": pdt.strftime("%Y-%m-%d") if pdt else str(item.get("time") or "")[:10],
            "Link bài viết": item.get("url") or purl,
        })
    return pd.DataFrame(rows)


st.markdown(
    """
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
    .title-bar h2 { color: #FFFDF9; margin: 0; }
    .title-bar p { font-size: 0.9rem; color: #FCECD2; margin: 4px 0 0 0; }
    </style>
    """,
    unsafe_allow_html=True,
)

logo_b64, logo_mime = load_img(["logo.jpg", "logo.png", "logo.jpeg", "logo.webp"], "logo")
cover_b64, cover_mime = load_img(["cover.jpg", "cover.png", "cover.jpeg", "cover.webp"], "cover")

with st.sidebar:
    if logo_b64:
        st.markdown(
            f'<div style="text-align:center;margin-bottom:10px;"><img src="data:{logo_mime};base64,{logo_b64}" style="width:110px;height:110px;object-fit:cover;border-radius:50%;border:3px solid #B8292F;"/><div style="font-weight:700;color:#B8292F;margin-top:6px;">YOGURT GARDEN</div></div>',
            unsafe_allow_html=True,
        )
        st.divider()
    token = st.text_input("Apify API Token", type="password", placeholder="Để trống để xem dữ liệu mẫu...")
    my_page = st.text_input("Link Fanpage quán", value="https://www.facebook.com/profile.php?id=61558845712653")
    default_comps = "\n".join([
        "https://www.facebook.com/lucasgreekyogurt",
        "https://www.facebook.com/suachuahylapbubble",
        "https://www.facebook.com/viethealthy",
        "https://www.facebook.com/classicdelivietnam",
        "https://www.facebook.com/goodfoodvietnam",
        "https://www.facebook.com/greenfoodvietnam",
        "https://www.facebook.com/suachuadeotingtong",
        "https://www.facebook.com/suachuaonggiatocbac",
        "https://www.facebook.com/suachuanha",
        "https://www.facebook.com/suachuathachlanep",
    ])
    comp_raw = st.text_area("10 Fanpage đối thủ (mỗi dòng 1 link)", value=default_comps, height=160)
    days_back = st.selectbox("Khung thời gian quét", [7, 14, 30], index=0, format_func=lambda d: f"{d} ngày gần nhất")
    max_posts = st.slider("Số bài tối đa / Page", 5, 50, 15, 5)
    run_btn = st.button("Quét & Phân Tích", type="primary", use_container_width=True)

if cover_b64:
    st.markdown(f'<div class="cover-box"><img src="data:{cover_mime};base64,{cover_b64}" /></div>', unsafe_allow_html=True)

st.markdown(
    '<div class="title-bar"><h2>YOGURT GARDEN — FACEBOOK MARKET INTELLIGENCE</h2><p>Theo dõi 10 Fanpage đối thủ & bài đăng trong 7 ngày gần nhất</p></div>',
    unsafe_allow_html=True,
)

comp_list = [x.strip() for x in comp_raw.splitlines() if x.strip()]
if "df" not in st.session_state or run_btn:
    try:
        st.session_state["df"] = get_data(my_page, comp_list, token, max_posts, days_back)
    except Exception as e:
        st.error(f"Lỗi lấy dữ liệu: {e}")
        st.session_state["df"] = get_data(my_page, comp_list, "", max_posts, days_back)

df = st.session_state["df"]
if df.empty:
    st.warning("Không có bài viết nào trong khung thời gian đã chọn.")
    st.stop()

f1, f2 = st.columns(2)
role_f = f1.selectbox("Lọc Page Quán / Đối Thủ", ["Tất cả", "Page Nhà", "Đối thủ"])
topic_f = f2.selectbox("Lọc theo Nhóm Nội Dung", ["Tất cả"] + sorted(df["Nhóm Nội Dung"].unique().tolist()))

fdf = df.copy()
if role_f != "Tất cả":
    fdf = fdf[fdf["Phân loại"] == role_f]
if topic_f != "Tất cả":
    fdf = fdf[fdf["Nhóm Nội Dung"] == topic_f]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Tổng bài viết quét được", f"{len(fdf)} bài")
c2.metric("Tương tác TB / bài", f"{int(fdf['Tổng tương tác'].mean()):,}" if not fdf.empty else "0")
c3.metric("Bài tương tác cao nhất", f"{int(fdf['Tổng tương tác'].max()):,}" if not fdf.empty else "0")
c4.metric("Tổng lượt chia sẻ", f"{int(fdf['Shares'].sum()):,}" if not fdf.empty else "0")

t1, t2, t3 = st.tabs(["Bảng Xếp Hạng Bài Viết", "So Sánh Page Quán vs Đối Thủ", "Phân Tích Góc Nội Dung"])
with t1:
    r_df = fdf.sort_values("Tổng tương tác", ascending=False).reset_index(drop=True)
    r_df.index += 1
    st.dataframe(
        r_df,
        use_container_width=True,
        column_config={
            "Link Page": st.column_config.LinkColumn("Link Page", display_text="Mở Page"),
            "Link bài viết": st.column_config.LinkColumn("Bài gốc", display_text="Xem bài"),
        },
    )
with t2:
    if not fdf.empty:
        s_df = fdf.groupby(["Page / Thương hiệu", "Phân loại"], as_index=False)[["Likes", "Comments", "Shares", "Tổng tương tác"]].mean().round(1)
        fig1 = px.bar(s_df, x="Page / Thương hiệu", y="Tổng tương tác", color="Phân loại", color_discrete_map={"Page Nhà": "#B8292F", "Đối thủ": "#2E6F40"}, text_auto=True)
        st.plotly_chart(fig1, use_container_width=True)
with t3:
    if not fdf.empty:
        tp_df = fdf.groupby("Nhóm Nội Dung", as_index=False).agg(So_bai=("Nội dung bài đăng", "count"), Tuong_tac_TB=("Tổng tương tác", "mean")).round(1)
        fig2 = px.bar(tp_df, x="Nhóm Nội Dung", y="Tuong_tac_TB", color="So_bai", color_continuous_scale=["#F3C6C8", "#B8292F"], text_auto=True)
        st.plotly_chart(fig2, use_container_width=True)
