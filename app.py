import base64
from pathlib import Path
import plotly.express as px
import streamlit as st
from fb_collector import fetch_facebook_posts

st.set_page_config(
    page_title="Yogurt Garden - Market Intelligence",
    page_icon="🍓",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent


def find_image_base64(candidates: list[str]) -> tuple[str, str]:
    """Tìm file ảnh đầu tiên tồn tại theo danh sách tên ứng viên, trả về (base64, mime_type)."""
    for name in candidates:
        p = BASE_DIR / name
        if p.exists() and p.is_file():
            ext = p.suffix.lower()
            mime = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
            return base64.b64encode(p.read_bytes()).decode("utf-8"), mime
    # Dự phòng: tự tìm bất kỳ file nào chứa 'logo' hoặc 'cover'
    prefix = "logo" if "logo" in "".join(candidates).lower() else "cover"
    for p in BASE_DIR.iterdir():
        if p.is_file() and prefix in p.stem.lower() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
            ext = p.suffix.lower()
            mime = "image/png" if ext == ".png" else "image/webp" if ext == ".webp" else "image/jpeg"
            return base64.b64encode(p.read_bytes()).decode("utf-8"), mime
    return "", "image/jpeg"


st.markdown(
    """
    <style>
    .stApp {
        background-color: #FAF5EA;
        color: #4A2C20;
    }
    section[data-testid="stSidebar"] {
        background-color: #F4EAD5;
        border-right: 1px solid #E5D4B3;
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #EADBC8;
        border-left: 5px solid #B8292F;
        border-radius: 14px;
        padding: 14px 18px;
        box-shadow: 0 2px 6px rgba(74, 44, 32, 0.05);
    }
    div[data-testid="stMetricLabel"] {
        color: #7A5444 !important;
        font-weight: 600;
    }
    div[data-testid="stMetricValue"] {
        color: #B8292F !important;
        font-weight: 700;
    }
    .stButton > button[kind="primary"] {
        background-color: #B8292F;
        color: #FFFFFF;
        border: none;
        border-radius: 10px;
        font-weight: 600;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #961E23;
        color: #FFFFFF;
    }
    .cover-box {
        width: 100%;
        border-radius: 18px;
        overflow: hidden;
        border: 2px solid #EADBC8;
        box-shadow: 0 4px 14px rgba(74, 44, 32, 0.12);
        margin-bottom: 12px;
        background: #FFFDF9;
    }
    .cover-box img {
        width: 100%;
        max-height: 250px;
        object-fit: cover;
        object-position: center;
        display: block;
    }
    .title-bar {
        background: linear-gradient(90deg, #4A2C20 0%, #B8292F 100%);
        color: #FFFDF9;
        padding: 14px 20px;
        border-radius: 14px;
        margin-bottom: 16px;
    }
    .title-bar h2 {
        margin: 0;
        font-size: 1.35rem;
        color: #FFFDF9;
    }
    .title-bar p {
        margin: 4px 0 0 0;
        font-size: 0.9rem;
        color: #FCECD2;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

logo_b64, logo_mime = find_image_base64(["logo.jpg", "logo.png", "logo.jpeg", "logo.webp"])
cover_b64, cover_mime = find_image_base64(["cover.jpg", "cover.png", "cover.jpeg", "cover.webp"])

with st.sidebar:
    if logo_b64:
        st.markdown(
            f"""
            <div style="text-align: center; margin-bottom: 12px;">
                <img src="data:{logo_mime};base64,{logo_b64}"
                     style="width: 118px; height: 118px; object-fit: cover; border-radius: 50%;
                            border: 3px solid #B8292F; box-shadow: 0 3px 10px rgba(74,44,32,0.15);" />
                <div style="font-weight: 700; font-size: 1.05rem; color: #B8292F; margin-top: 8px;">
                    YOGURT GARDEN
                </div>
                <div style="font-size: 0.82rem; color: #6E4B3A;">
                    Market & Competitor Tracker
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()

    st.markdown("### Cài đặt API Key")
    apify_token = st.text_input(
        "Apify API Token",
        type="password",
        placeholder="Để trống để xem dữ liệu mẫu...",
    )

    st.markdown("### Fanpage Của Quán (Benchmark)")
    my_page = st.text_input(
        "Link Fanpage quán",
        value="https://www.facebook.com/profile.php?id=61558845712653",
    )

    st.markdown("### Fanpage Đối Thủ Theo Dõi")
    competitors_raw = st.text_area(
        "Danh sách link Fanpage đối thủ (mỗi dòng 1 link)",
        value="https://www.facebook.com/lucasgreekyogurt\nhttps://www.facebook.com/suachuahylapbubble",
        height=115,
    )

    max_posts = st.slider("Số bài quét mỗi Page", min_value=5, max_value=50, value=15, step=5)
    run_btn = st.button("Quét & Phân Tích", type="primary", use_container_width=True)

if cover_b64:
    st.markdown(
        f"""
        <div class="cover-box">
            <img src="data:{cover_mime};base64,{cover_b64}" alt="Ảnh bìa Yogurt Garden" />
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    """
    <div class="title-bar">
        <h2>YOGURT GARDEN — FACEBOOK MARKET INTELLIGENCE</h2>
        <p>Hệ thống theo dõi đối thủ ngành Sữa Chua Hy Lạp, đo lường tương tác & phân tích góc nội dung</p>
    </div>
    """,
    unsafe_allow_html=True,
)
