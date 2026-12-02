import pandas as pd
import requests


def fetch_facebook_posts(my_page_url: str, competitor_urls: list[str], apify_token: str, max_posts: int = 15) -> pd.DataFrame:
    """Quét bài viết từ Fanpage nhà và danh sách Fanpage đối thủ qua Apify API."""
    all_urls = []
    if my_page_url.strip():
        all_urls.append({"url": my_page_url.strip(), "role": "Page Nhà"})
    for u in competitor_urls:
        if u.strip():
            all_urls.append({"url": u.strip(), "role": "Đối thủ"})

    if not all_urls:
        return pd.DataFrame()

    # Nếu chưa nhập Apify Token, trả về dữ liệu mẫu theo đúng cấu trúc để test giao diện
    if not apify_token.strip():
        sample = [
            {
                "Phân loại": "Page Nhà",
                "Page / Thương hiệu": "Page Sữa Chua Hy Lạp Của Tôi",
                "Link Page": my_page_url or "https://www.facebook.com/profile.php?id=61558845712653",
                "Nhóm Nội Dung": "Giới thiệu sản phẩm & Vị mới",
                "Nội dung bài đăng": "Sữa chua Hy Lạp ủ lạnh sánh mịn, ít đường kết hợp trái cây tươi cho bữa xế văn phòng",
                "Likes": 185,
                "Comments": 24,
                "Shares": 12,
                "Ngày đăng": "2026-11-30",
                "Link bài viết": "https://www.facebook.com/profile.php?id=61558845712653",
            },
            {
                "Phân loại": "Đối thủ",
                "Page / Thương hiệu": "Lucas Greek Yogurt Vietnam",
                "Link Page": "https://www.facebook.com/",
                "Nhóm Nội Dung": "Quy trình & Dinh dưỡng",
                "Nội dung bài đăng": "Bí quyết 72h tách nước tự nhiên tạo độ dẻo đặc trưng cho hũ Greek Yogurt nguyên chất",
                "Likes": 420,
                "Comments": 58,
                "Shares": 35,
                "Ngày đăng": "2026-11-29",
                "Link bài viết": "https://www.facebook.com/",
            },
            {
                "Phân loại": "Đối thủ",
                "Page / Thương hiệu": "Sữa chua Hy Lạp Bubble",
                "Link Page": "https://www.facebook.com/",
                "Nhóm Nội Dung": "Combo & Topping",
                "Nội dung bài đăng": "Mix vị granola hạt dinh dưỡng cùng sữa chua Hy Lạp mật ong chuẩn vị healthy",
                "Likes": 310,
                "Comments": 41,
                "Shares": 19,
                "Ngày đăng": "2026-11-28",
                "Link bài viết": "https://www.facebook.com/",
            },
        ]
        df = pd.DataFrame(sample)
        df["Tổng tương tác"] = df["Likes"] + df["Comments"] + df["Shares"]
        return df

    # Gọi Apify Actor: apify~facebook-posts-scraper khi có token thật
    endpoint = f"https://api.apify.com/v2/acts/apify~facebook-posts-scraper/run-sync-get-dataset-items?token={apify_token.strip()}"
    role_map = {item["url"].rstrip("/"): item["role"] for item in all_urls}
    payload = {
        "startUrls": [{"url": item["url"]} for item in all_urls],
        "resultsLimit": max_posts,
    }

    resp = requests.post(endpoint, json=payload, timeout=120)
    resp.raise_for_status()
    items = resp.json()

    rows = []
    for item in items:
        page_url = (item.get("pageUrl") or item.get("facebookUrl") or "").rstrip("/")
        role = role_map.get(page_url, "Đối thủ")
        text = item.get("text") or ""
        likes = int(item.get("likes") or 0)
        comments = int
