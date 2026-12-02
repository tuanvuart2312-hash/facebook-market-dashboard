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

    st.markdown("### Fanpage Đối Thủ Theo Dõi (Tối đa 10 Page)")
    competitors_raw = st.text_area(
        "Dán link Fanpage đối thủ (mỗi dòng 1 link)",
        value="\n".join(
            [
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
            ]
        ),
        height=175,
    )

    days_back = st.selectbox("Khung thời gian quét", [7, 14, 30], index=0, format_func=lambda d: f"{d} ngày gần nhất")
    max_posts = st.slider("Số bài tối đa / Page", min_value=5, max_value=50, value=15, step=5)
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

competitor_list = [line.strip() for line in competitors_raw.splitlines() if line.strip()]

if "fb_df" not in st.session_state or run_btn:
    with st.spinner("Đang thu thập và phân tích dữ liệu bài viết..."):
        try:
            st.session_state["fb_df"] = fetch_facebook_posts(
                my_page_url=my_page,
                competitor_urls=competitor_list[:10],
                apify_token=apify_token,
                max_posts=max_posts,
                days_back=days_back,
            )
        except Exception as e:
            st.error(f"Lỗi khi lấy dữ liệu: {e}")
            st.session_state["fb_df"] = fetch_facebook_posts(my_page, competitor_list[:10], "", max_posts, days_back)

df = st.session_state["fb_df"]

if df.empty:
    st.warning("Chưa có dữ liệu bài viết trong khung thời gian đã chọn. Hãy kiểm tra lại đường link Fanpage hoặc API Token.")
    st.stop()

f1, f2 = st.columns(2)
with f1:
    role_filter = st.selectbox("Lọc Page Quán / Đối Thủ", ["Tất cả", "Page Nhà", "Đối thủ"])
with f2:
    topic_filter = st.selectbox("Lọc theo Nhóm Nội Dung", ["Tất cả"] + sorted(df["Nhóm Nội Dung"].unique().tolist()))

filtered_df = df.copy()
if role_filter != "Tất cả":
    filtered_df = filtered_df[filtered_df["Phân loại"] == role_filter]
if topic_filter != "Tất cả":
    filtered_df = filtered_df[filtered_df["Nhóm Nội Dung"] == topic_filter]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Tổng bài viết quét được", f"{len(filtered_df)} bài")
c2.metric("Tương tác TB / bài", f"{int(filtered_df['Tổng tương tác'].mean()):,}" if not filtered_df.empty else "0")
c3.metric("Bài tương tác cao nhất", f"{int(filtered_df['Tổng tương tác'].max()):,}" if not filtered_df.empty else "0")
c4.metric("Tổng lượt chia sẻ", f"{int(filtered_df['Shares'].sum()):,}" if not filtered_df.empty else "0")

st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["Bảng Xếp Hạng Bài Viết", "So Sánh Page Quán vs Đối Thủ", "Phân Tích Góc Nội Dung"])

BRAND_COLORS = {"Page Nhà": "#B8292F", "Đối thủ": "#2E6F40"}

with tab1:
    ranked_df = filtered_df.sort_values(by="Tổng tương tác", ascending=False).reset_index(drop=True)
    ranked_df.index += 1
    st.dataframe(
        ranked_df,
        use_container_width=True,
        column_config={
            "Link Page": st.column_config.LinkColumn("Link Page", display_text="Mở Page"),
            "Link bài viết": st.column_config.LinkColumn("Bài gốc", display_text="Xem bài"),
        },
    )

with tab2:
    if not filtered_df.empty:
        summary_page = (
            filtered_df.groupby(["Page / Thương hiệu", "Phân loại"], as_index=False)[
                ["Likes", "Comments", "Shares", "Tổng tương tác"]
            ]
            .mean()
            .round(1)
        )
        fig_compare = px.bar(
            summary_page,
            x="Page / Thương hiệu",
            y="Tổng tương tác",
            color="Phân loại",
            color_discrete_map=BRAND_COLORS,
            text_auto=True,
            title="Tương tác trung bình mỗi bài: Page Quán vs Đối Thủ",
        )
        fig_compare.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#FFFDF9")
        st.plotly_chart(fig_compare, use_container_width=True)
    else:
        st.info("Không có dữ liệu khớp với bộ lọc hiện tại.")

with tab3:
    if not filtered_df.empty:
        topic_perf = (
            filtered_df.groupby("Nhóm Nội Dung", as_index=False)
            .agg(So_bai=("Nội dung bài đăng", "count"), Tuong_tac_TB=("Tổng tương tác", "mean"))
            .round(1)
        )
        fig_topic = px.bar(
            topic_perf,
            x="Nhóm Nội Dung",
            y="Tuong_tac_TB",
            color="So_bai",
            color_continuous_scale=["#F3C6C8", "#B8292F"],
            text_auto=True,
            title="Hiệu quả tương tác trung bình theo từng Nhóm Nội Dung",
        )
        fig_topic.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#FFFDF9")
        st.plotly_chart(fig_topic, use_container_width=True)
    else:
        st.info("Không có dữ liệu để vẽ biểu đồ chủ đề.")
