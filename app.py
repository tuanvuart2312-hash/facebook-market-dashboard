import plotly.express as px
import streamlit as st
from fb_collector import fetch_facebook_posts

st.set_page_config(page_title="Phân Tích Thị Trường Sữa Chua Hy Lạp - Facebook", layout="wide")

with st.sidebar:
    st.markdown("### Cài đặt API Key")
    apify_token = st.text_input(
        "Apify API Token",
        type="password",
        placeholder="Để trống để xem dữ liệu mẫu...",
    )

    st.markdown("### Fanpage Của Tôi (Benchmark)")
    my_page = st.text_input(
        "Link Fanpage nhà",
        value="https://www.facebook.com/profile.php?id=61558845712653",
    )

    st.markdown("### Fanpage Đối Thủ Theo Dõi")
    competitors_raw = st.text_area(
        "Danh sách link Fanpage đối thủ (mỗi dòng 1 link)",
        value="https://www.facebook.com/lucasgreekyogurt\nhttps://www.facebook.com/suachuahylapbubble",
        height=120,
    )

    max_posts = st.slider("Số bài quét mỗi Page", min_value=5, max_value=50, value=15, step=5)
    run_btn = st.button("Quét & Phân Tích", type="primary", use_container_width=True)

st.title("MARKET INTELLIGENCE - NGÀNH SỮA CHUA HY LẠP")
st.caption("Theo dõi bài đăng, góc tiếp cận nội dung và mức độ tương tác của đối thủ trên Facebook")

competitor_list = [line.strip() for line in competitors_raw.splitlines() if line.strip()]

if "fb_df" not in st.session_state or run_btn:
    with st.spinner("Đang thu thập và phân tích dữ liệu bài viết..."):
        try:
            st.session_state["fb_df"] = fetch_facebook_posts(
                my_page_url=my_page,
                competitor_urls=competitor_list,
                apify_token=apify_token,
                max_posts=max_posts,
            )
        except Exception as e:
            st.error(f"Lỗi khi lấy dữ liệu: {e}")
            st.session_state["fb_df"] = fetch_facebook_posts(my_page, competitor_list, "", max_posts)

df = st.session_state["fb_df"]

if df.empty:
    st.warning("Chưa có dữ liệu bài viết. Hãy kiểm tra lại đường link Fanpage hoặc API Token.")
    st.stop()

# Bộ lọc nhanh
f1, f2 = st.columns(2)
with f1:
    role_filter = st.selectbox("Lọc Page Nhà / Đối Thủ", ["Tất cả", "Page Nhà", "Đối thủ"])
with f2:
    topic_filter = st.selectbox("Lọc theo Nhóm Nội Dung", ["Tất cả"] + sorted(df["Nhóm Nội Dung"].unique().tolist()))

filtered_df = df.copy()
if role_filter != "Tất cả":
    filtered_df = filtered_df[filtered_df["Phân loại"] == role_filter]
if topic_filter != "Tất cả":
    filtered_df = filtered_df[filtered_df["Nhóm Nội Dung"] == topic_filter]

# 4 thẻ chỉ số KPI
c1, c2, c3, c4 = st.columns(4)
c1.metric("Tổng bài viết quét được", f"{len(filtered_df)} bài")
c2.metric("Tương tác TB / bài", f"{int(filtered_df['Tổng tương tác'].mean()):,}" if not filtered_df.empty else "0")
c3.metric("Bài tương tác cao nhất", f"{int(filtered_df['Tổng tương tác'].max()):,}" if not filtered_df.empty else "0")
c4.metric("Tổng lượt chia sẻ", f"{int(filtered_df['Shares'].sum()):,}" if not filtered_df.empty else "0")

tab1, tab2, tab3 = st.tabs(["Bảng Xếp Hạng Bài Viết", "So Sánh Page Nhà vs Đối Thủ", "Phân Tích Góc Nội Dung"])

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
    summary_page = (
        filtered_df.groupby(["Page / Thương hiệu", "Phân loại"], as_index=False)[["Likes", "Comments", "Shares", "Tổng tương tác"]]
        .mean()
        .round(1)
    )
    fig_compare = px.bar(
        summary_page,
        x="Page / Thương hiệu",
        y="Tổng tương tác",
        color="Phân loại",
        text_auto=True,
        title="Tương tác trung bình mỗi bài: Page Nhà vs Đối Thủ",
    )
    st.plotly_chart(fig_compare, use_container_width=True)

with tab3:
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
        text_auto=True,
        title="Hiệu quả tương tác trung bình theo từng Nhóm Nội Dung",
    )
    st.plotly_chart(fig_topic, use_container_width=True)
