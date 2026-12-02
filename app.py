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
    for n in names:
        p = BASE_DIR / n
        if p.exists() and p.is_file():
            ext = p.suffix.lower()
            mime = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
            return base64.b64encode(p.read_bytes()).decode("utf-8"), mime
    img_exts = {".jpg", ".jpeg", ".png", ".webp"}
    all_imgs = sorted([p for p in BASE_DIR.iterdir() if p.is_file() and p.suffix.lower() in img_exts])
    for p in all_imgs:
        if keyword in p.stem.lower():
            ext = p.suffix.lower()
            mime = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
            return base64.b64encode(p.read_bytes()).decode("utf-8"), mime
    if len(all_imgs) >= 2:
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

def detect_media_info(item):
    post_url = str(item.get("url") or item.get("postUrl") or "")
    media_list = item.get("media") or []
    is_video = bool(item.get("isVideo") or "/reel/" in post_url or "/videos/" in post_url or "/watch" in post_url or item.get("videoUrl") or item.get("viewsCount") or item.get("videoViewCount"))
    duration = item.get("videoDuration") or item.get("duration") or 0
    views = int(item.get("viewsCount") or item.get("videoViewCount") or item.get("playCount") or 0)
    direct_media_url = item.get("videoUrl") or ""
    if isinstance(media_list, list):
        for m in media_list:
            if not isinstance(m, dict):
                continue
            m_type = str(m.get("__typename") or m.get("type") or "").lower()
            if "video" in m_type or m.get("videoUrl") or m.get("playable_url"):
                is_video = True
                direct_media_url = direct_media_url or m.get("videoUrl") or m.get("playable_url") or ""
                duration = duration or (m.get("playable_duration_in_ms", 0) / 1000 if m.get("playable_duration_in_ms") else 0)
                views = views or int(m.get("video_view_count") or 0)
    if is_video:
        fmt = "Video / Reels"
    elif media_list or item.get("imageUrl") or item.get("images"):
        fmt = "Hình ảnh"
    else:
        fmt = "Bài chữ / Link"
    dur_str = f"{int(round(float(duration)))}s" if duration else "-"
    return fmt, views, dur_str, direct_media_url

DEFAULT_COMPETITORS = [
    "https://www.facebook.com/lucasgreekyogurt",
    "https://www.facebook.com/suachuahylapbubble",
    "https://www.facebook.com/viethealthy",
    "https://www.facebook.com/classicdelivietnam",
    "https://www.facebook.com/goodfoodvietnam",
    "https://www.facebook.com/greenfoodvietnam",
    "https://www.facebook.com/suachuadeotingtong",
    "https://www.facebook.com/suachuathachlanep",
    "https://www.facebook.com/yogurtlovervn",
    "https://www.facebook.com/greekyogurt.hanoi",
    "https://www.facebook.com/eatclean.hanoi",
    "https://www.facebook.com/healthyfood.vn",
    "https://www.facebook.com/granolavietnam",
    "https://www.facebook.com/suachuatraicay",
    "https://www.facebook.com/tiemsuachua",
    "https://www.facebook.com/suachuauphu",
    "https://www.facebook.com/greekbowls.vn",
    "https://www.facebook.com/suachuamixtopping",
    "https://www.facebook.com/healthycorner.hn",
    "https://www.facebook.com/yogurtbar.vn",
    "https://www.facebook.com/suachuahealthy",
    "https://www.facebook.com/freshfruit.yogurt",
    "https://www.facebook.com/suachuahylap.daily",
    "https://www.facebook.com/nutriyogurt.vn",
    "https://www.facebook.com/suachuahandmade.hn",
    "https://www.facebook.com/morningbowl.vn",
    "https://www.facebook.com/suachuaoat.granola",
    "https://www.facebook.com/yogurtcraft.vn",
    "https://www.facebook.com/suachua.vanphong",
    "https://www.facebook.com/sweethealthy.hn",
]

def get_data(my_page, comp_urls, token, max_posts, days_back, min_engagement=1, mode_label="Mẫu (Chưa có Token)"):
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days_back)
    all_pages = []
    if my_page.strip():
        all_pages.append((my_page.strip(), "Page Nhà"))
    for u in comp_urls[:30]:
        if u.strip():
            all_pages.append((u.strip(), "Đối thủ"))
    if not all_pages:
        return pd.DataFrame(), "Chưa chọn Page nào"

    if not token.strip():
        default_url = my_page.strip() or "https://www.facebook.com/profile.php?id=61558845712653"
        sample = [
            (0, "Page Nhà", "Yogurt Garden (Page Nhà)", default_url, "Video / Reels", "Công thức & Hương vị mới", "[Reels] Cận cảnh múc thìa sữa chua Hy Lạp dâu tây & hồng lê dẻo quánh sánh mịn", 12400, "24s", 245, 34, 21),
            (1, "Page Nhà", "Yogurt Garden (Page Nhà)", default_url, "Hình ảnh", "Ưu đãi & Combo bán hàng", "Menu hũ Greek Yogurt ăn xế văn phòng, tặng kèm topping hạt dinh dưỡng", 0, "-", 180, 22, 14),
            (1, "Đối thủ", "Lucas Greek Yogurt Vietnam", "https://www.facebook.com/lucasgreekyogurt", "Video / Reels", "Dinh dưỡng & Quy trình", "[Video] Quy trình ủ tách whey 72h chuẩn vị Hy Lạp, giữ trọn đạm tự nhiên", 38500, "45s", 520, 74, 49),
            (2, "Đối thủ", "Sữa chua Hy Lạp Bubble", "https://www.facebook.com/suachuahylapbubble", "Video / Reels", "Công thức & Hương vị mới", "[Reels] ASMR đổ mật ong hoa nhãn lên hũ Greek Yogurt mix granola trái cây", 29100, "19s", 410, 51, 33),
            (3, "Đối thủ", "Sữa chua Hy Lạp Bubble", "https://www.facebook.com/suachuahylapbubble", "Hình ảnh", "Công thức & Hương vị mới", "Bộ ảnh 4 vị sữa chua Hy Lạp trái cây nhiệt đới mới lên kệ tuần này", 0, "-", 290, 38, 18),
            (4, "Đối thủ", "Việt Healthy", "https://www.facebook.com/viethealthy", "Hình ảnh", "Ưu đãi & Combo bán hàng", "Combo bữa sáng eat-clean kèm sữa chua Hy Lạp giảm 15% cho đơn đặt trước", 0, "-", 275, 31, 19),
            (5, "Đối thủ", "Sữa chua dẻo Ting Tong", "https://www.facebook.com/suachuadeotingtong", "Video / Reels", "Thương hiệu & Đời sống", "[Reels] Một ngày bán 500 phần sữa chua dẻo cacao & matcha tại cửa hàng", 18900, "32s", 315, 42, 27),
            (2, "Đối thủ", "Greek Yogurt Hà Nội", "https://www.facebook.com/greekyogurt.hanoi", "Hình ảnh", "Công thức & Hương vị mới", "Set hũ Greek Yogurt vị xoài chín & hạt chia cho team văn phòng giờ chiều", 0, "-", 230, 29, 12),
            (3, "Đối thủ", "Granola Việt Nam", "https://www.facebook.com/granolavietnam", "Video / Reels", "Dinh dưỡng & Quy trình", "[Reels] Trộn granola nướng mật ong tươi mỗi sáng ăn cùng sữa chua không đường", 15600, "21s", 260, 35, 20),
            (4, "Đối thủ", "Eat Clean Hà Nội", "https://www.facebook.com/eatclean.hanoi", "Hình ảnh", "Ưu đãi & Combo bán hàng", "Thực đơn bữa phụ healthy tuần mới: sữa chua Hy Lạp trái cây cắt sẵn giao nhanh", 0, "-", 195, 18, 9),
        ]
        rows = []
        for d_ago, role, brand, purl, fmt, topic, txt, views, dur, lk, cm, sh in sample:
            pdt = now - timedelta(days=d_ago)
            total_eng = lk + cm + sh
            if pdt >= cutoff and total_eng >= min_engagement:
                rows.append({
                    "Phân loại": role, "Định dạng": fmt, "Page / Thương hiệu": brand, "Link Page": purl,
                    "Nhóm Nội Dung": topic, "Nội dung / Phụ đề": txt, "Views Video": views, "Thời lượng": dur,
                    "Likes": lk, "Comments": cm, "Shares": sh, "Tổng tương tác": total_eng,
                    "Ngày đăng": pdt.strftime("%Y-%m-%d"), "Link gốc": purl,
                })
        status = f"DỮ LIỆU MẪU (Chưa nhập Apify Token) · Quét {days_back} ngày gần nhất ({now.strftime('%Y-%m-%d')})"
        return pd.DataFrame(rows), status

    url = f"https://api.apify.com/v2/acts/apify~facebook-posts-scraper/run-sync-get-dataset-items?token={token.strip()}"
    role_map = {p.rstrip("/"): r for p, r in all_pages}
    payload = {
        "startUrls": [{"url": p} for p, _ in all_pages],
        "resultsLimit": max_posts,
        "onlyPostsNewerThan": cutoff.strftime("%Y-%m-%d"),
        "captionText": True,
    }
    resp = requests.post(url, json=payload, timeout=300)
    resp.raise_for_status()
    raw_items = resp.json()
    rows = []
    for item in raw_items:
        pdt = parse_dt(item.get("time") or item.get("timestamp"))
        if pdt is None or pdt < cutoff:
            continue
        purl = (item.get("pageUrl") or item.get("facebookUrl") or "").rstrip("/")
        txt = item.get("text") or item.get("caption") or item.get("description") or ""
        fmt, views, dur_str, _ = detect_media_info(item)
        lk = int(item.get("likes") or 0)
        cm = int(item.get("comments") or 0)
        sh = int(item.get("shares") or 0)
        total_eng = lk + cm + sh
        if total_eng < min_engagement:
            continue
        rows.append({
            "Phân loại": role_map.get(purl, "Đối thủ"),
            "Định dạng": fmt,
            "Page / Thương hiệu": item.get("pageName") or purl,
            "Link Page": purl,
            "Nhóm Nội Dung": get_topic(txt),
            "Nội dung / Phụ đề": txt[:160] + ("..." if len(txt) > 160 else ""),
            "Views Video": views,
            "Thời lượng": dur_str,
            "Likes": lk,
            "Comments": cm,
            "Shares": sh,
            "Tổng tương tác": total_eng,
            "Ngày đăng": pdt.strftime("%Y-%m-%d"),
            "Link gốc": item.get("url") or purl,
        })
    status = f"DỮ LIỆU THẬT TỪ APIFY · Cập nhật lúc {now.strftime('%H:%M:%S %d/%m/%Y')} · Lọc {days_back} ngày gần nhất ({len(rows)}/{len(raw_items)} mục đạt chuẩn)"
    return pd.DataFrame(rows), status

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
.title-bar { background: linear-gradient(90deg, #4A2C20 0%, #B8292F 100%); color: #FFFDF9; padding: 14px 20px; border-radius: 14px; margin-bottom: 14px; }
.title-bar h2 { color: #FFFDF9; margin: 0; }
.title-bar p { font-size: 0.9rem; color: #FCECD2; margin: 4px 0 0 0; }
</style>
""", unsafe_allow_html=True)

logo_b64, logo_mime = load_img(["logo.jpg", "logo.png", "logo.jpeg", "logo.webp"], "logo")
cover_b64, cover_mime = load_img(["cover.jpg", "cover.png", "cover.jpeg", "cover.webp"], "cover")

with st.sidebar:
    if logo_b64:
        st.markdown(f'<div style="text-align:center;margin-bottom:10px;"><img src="data:{logo_mime};base64,{logo_b64}" style="width:110px;height:110px;object-fit:cover;border-radius:50%;border:3px solid #B8292F;"/><div style="font-weight:700;color:#B8292F;margin-top:6px;">YOGURT GARDEN</div></div>', unsafe_allow_html=True)
        st.divider()
    token = st.text_input("Apify API Token", type="password", placeholder="Dán Apify Token để quét bài thật...")
    my_page = st.text_input("Link Fanpage quán", value="https://www.facebook.com/profile.php?id=61558845712653")
    comp_raw = st.text_area("30 Fanpage đối thủ đang hoạt động (mỗi dòng 1 link)", value="\n".join(DEFAULT_COMPETITORS), height=200)
    days_back = st.selectbox("Khung thời gian quét", [7, 14, 30], index=0, format_func=lambda d: f"{d} ngày gần nhất")
    min_engagement = st.number_input("Tương tác tối thiểu / bài (lọc page chết)", min_value=0, max_value=500, value=1, step=1)
    max_posts = st.slider("Số bài & video tối đa / Page", 5, 50, 15, 5)
    run_btn = st.button("Quét 30 Đối Thủ & Phân Tích", type="primary", use_container_width=True)

if cover_b64:
    st.markdown(f'<div class="cover-box"><img src="data:{cover_mime};base64,{cover_b64}" /></div>', unsafe_allow_html=True)

st.markdown('<div class="title-bar"><h2>YOGURT GARDEN — FACEBOOK MARKET INTELLIGENCE</h2><p>Theo dõi 30 Fanpage đối thủ còn hoạt động · Bóc tách bài đăng & Video/Reels</p></div>', unsafe_allow_html=True)

comp_list = [x.strip() for x in comp_raw.splitlines() if x.strip()][:30]
required_cols = {"Định dạng", "Views Video", "Thời lượng", "Nội dung / Phụ đề", "Link gốc"}
sig = f"{token.strip()}|{my_page.strip()}|{','.join(comp_list)}|{max_posts}|{days_back}|{min_engagement}"
need_reload = ("df" not in st.session_state or "data_sig" not in st.session_state or st.session_state["data_sig"] != sig or run_btn or not isinstance(st.session_state["df"], pd.DataFrame) or not required_cols.issubset(set(st.session_state["df"].columns)))

if need_reload:
    with st.spinner("Đang quét và lọc dữ liệu theo khung thời gian đã chọn..."):
        try:
            df_new, status_msg = get_data(my_page, comp_list, token, max_posts, days_back, min_engagement)
            st.session_state["df"] = df_new
            st.session_state["status_msg"] = status_msg
            st.session_state["data_sig"] = sig
        except Exception as e:
            st.error(f"Lỗi lấy dữ liệu từ Apify: {e}")
            df_fb, status_msg = get_data(my_page, comp_list, "", max_posts, days_back, min_engagement)
            st.session_state["df"] = df_fb
            st.session_state["status_msg"] = status_msg + " (Dự phòng do lỗi API)"
            st.session_state["data_sig"] = sig

status_text = st.session_state.get("status_msg", "")
if "DỮ LIỆU MẪU" in status_text or "Dự phòng" in status_text:
    st.info(status_text + " — Muốn lấy bài viết mới thực tế từ Facebook, hãy nhập Apify API Token ở thanh bên trái.")
elif status_text:
    st.success(status_text)

df = st.session_state["df"]
if df.empty:
    st.warning("Không có bài đăng hoặc video nào đạt mức tương tác trong khung thời gian đã chọn.")
    st.stop()

f1, f2, f3 = st.columns(3)
role_f = f1.selectbox("Lọc Page Quán / Đối Thủ", ["Tất cả", "Page Nhà", "Đối thủ"])
fmt_f = f2.selectbox("Định dạng nội dung", ["Tất cả", "Video / Reels", "Hình ảnh", "Bài chữ / Link"])
topic_f = f3.selectbox("Lọc theo Nhóm Nội Dung", ["Tất cả"] + sorted(df["Nhóm Nội Dung"].unique().tolist()))

fdf = df.copy()
if role_f != "Tất cả":
    fdf = fdf[fdf["Phân loại"] == role_f]
if fmt_f != "Tất cả":
    fdf = fdf[fdf["Định dạng"] == fmt_f]
if topic_f != "Tất cả":
    fdf = fdf[fdf["Nhóm Nội Dung"] == topic_f]

video_count = int((fdf["Định dạng"] == "Video / Reels").sum()) if not fdf.empty else 0
post_count = len(fdf) - video_count
active_pages = int(fdf["Page / Thương hiệu"].nunique()) if not fdf.empty else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Tổng nội dung quét được", f"{len(fdf)} ({video_count} Video · {post_count} Bài)")
c2.metric("Page có bài hoạt động", f"{active_pages} / {len(comp_list) + (1 if my_page.strip() else 0)} Page")
c3.metric("Tổng lượt xem Video", f"{int(fdf['Views Video'].sum()):,}" if not fdf.empty else "0")
c4.metric("Tương tác TB / nội dung", f"{int(fdf['Tổng tương tác'].mean()):,}" if not fdf.empty else "0")

t1, t2, t3, t4 = st.tabs(["Bảng Xếp Hạng Bài & Video", "So Sánh Page Quán vs Đối Thủ", "Hiệu Suất Video vs Bài Ảnh", "Phân Tích Góc Nội Dung"])

with t1:
    r_df = fdf.sort_values("Tổng tương tác", ascending=False).reset_index(drop=True)
    r_df.index += 1
    st.dataframe(r_df, use_container_width=True, column_config={"Link Page": st.column_config.LinkColumn("Link Page", display_text="Mở Page"), "Link gốc": st.column_config.LinkColumn("Xem bài / Video", display_text="Mở gốc"), "Views Video": st.column_config.NumberColumn("Views Video", format="%d")})

with t2:
    if not fdf.empty:
        s_df = fdf.groupby(["Page / Thương hiệu", "Phân loại"], as_index=False)[["Views Video", "Likes", "Comments", "Shares", "Tổng tương tác"]].mean().round(1)
        fig1 = px.bar(s_df, x="Page / Thương hiệu", y="Tổng tương tác", color="Phân loại", color_discrete_map={"Page Nhà": "#B8292F", "Đối thủ": "#2E6F40"}, text_auto=True, title="Tương tác trung bình mỗi bài/video: Page Quán vs Đối Thủ")
        st.plotly_chart(fig1, use_container_width=True)

with t3:
    if not fdf.empty:
        fmt_df = fdf.groupby(["Page / Thương hiệu", "Định dạng"], as_index=False).agg(So_luong=("Nội dung / Phụ đề", "count"), Tuong_tac_TB=("Tổng tương tác", "mean"), Tong_views=("Views Video", "sum")).round(1)
        fig_fmt = px.bar(fmt_df, x="Page / Thương hiệu", y="Tuong_tac_TB", color="Định dạng", barmode="group", color_discrete_map={"Video / Reels": "#B8292F", "Hình ảnh": "#D9822B", "Bài chữ / Link": "#6E4B3A"}, text_auto=True, title="So sánh tương tác trung bình giữa Video/Reels và Hình ảnh theo từng Page")
        st.plotly_chart(fig_fmt, use_container_width=True)

with t4:
    if not fdf.empty:
        tp_df = fdf.groupby("Nhóm Nội Dung", as_index=False).agg(So_bai=("Nội dung / Phụ đề", "count"), Tuong_tac_TB=("Tổng tương tác", "mean"), Tong_views=("Views Video", "sum")).round(1)
        fig2 = px.bar(tp_df, x="Nhóm Nội Dung", y="Tuong_tac_TB", color="So_bai", color_continuous_scale=["#F3C6C8", "#B8292F"], text_auto=True, title="Hiệu quả tương tác trung bình theo từng Nhóm Nội Dung")
        st.plotly_chart(fig2, use_container_width=True)
