from datetime import datetime, timedelta, timezone
import pandas as pd
import requests


def _parse_post_date(raw_time) -> datetime | None:
    """Chuyển đổi chuỗi ngày giờ từ API/dữ liệu mẫu về datetime (UTC)."""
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
    """Tự động gắn nhãn nhóm nội dung ngành sữa chua để vẽ biểu đồ."""
    t = text.lower()
    if any(k in t for k in ["giảm", "ưu đãi", "freeship", "combo", "tặng", "voucher", "khuyến mãi", "noel", "giáng sinh", "sale"]):
        return "Ưu đãi & Combo bán hàng"
    if any(k in t for k in ["healthy", "eat clean", "giảm cân", "dinh dưỡng", "protein", "tiêu hóa", "lợi khuẩn", "72h", "nguyên chất"]):
        return "Dinh dưỡng & Quy trình"
    if any(k in t for k in ["granola", "trái cây", "topping", "mật ong", "matcha", "socola", "dâu", "xoài", "hồng", "lê"]):
        return "Công thức & Hương vị mới"
    return "Thương hiệu & Đời sống"


def fetch_facebook_posts(
    my_page_url: str,
    competitor_urls: list[str],
    apify_token: str,
    max_posts: int = 15,
    days_back: int = 7,
) -> pd.DataFrame:
    """Quét bài viết từ Fanpage quán và danh sách Fanpage đối thủ trong N ngày gần nhất (mặc định 7 ngày)."""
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

    # Dữ liệu mẫu trong 7 ngày gần nhất khi chưa nhập Apify Token
    if not apify_token.strip():
        d0 = now_utc.strftime("%Y-%m-%d")
        d1 = (now_utc - timedelta(days=1)).strftime("%Y-%m-%d")
        d2 = (now_utc - timedelta(days=2)).strftime("%Y-%m-%d")
        d4 = (now_utc - timedelta(days=4)).strftime("%Y-%m-%d")
        d6 = (now_utc - timedelta(days=6)).strftime("%Y-%m-%d")

        sample = [
            {
                "Phân loại": "Page Nhà",
                "Page / Thương hiệu": "Yogurt Garden (Page Nhà)",
                "Link Page": my_page_url or "https://www.facebook.com/profile.php?id=61558845712653",
                "Nhóm Nội Dung": "Công thức & Hương vị mới",
                "Nội dung bài đăng": "Sữa chua Hy Lạp vị dâu tây & hồng lê sánh mịn, đặt hũ ăn xế văn phòng hôm nay",
                "Likes": 210,
                "Comments": 28,
                "Shares": 15,
                "Ngày đăng": d0,
                "Link bài viết": my_page_url or "https://www.facebook.com/profile.php?id=61558845712653",
            },
            {
                "Phân loại": "Đối thủ",
                "Page / Thương hiệu": "Lucas Greek Yogurt Vietnam",
                "Link Page": "https://www.facebook.com/lucasgreekyogurt",
                "Nhóm Nội Dung": "Dinh dưỡng & Quy trình",
                "Nội dung bài đăng": "Quy trình ủ tách whey chuẩn vị Hy Lạp, giữ trọn đạm tự nhiên và độ dẻo mịn",
                "Likes": 465,
                "Comments": 62,
                "Shares": 41,
                "Ngày đăng": d1,
                "Link bài viết": "https://www.facebook.com/lucasgreekyogurt",
            },
            {
                "Phân loại": "Đối thủ",
                "Page / Thương hiệu": "Sữa chua Hy Lạp Bubble",
                "Link Page": "https://www.facebook.com/suachuahylapbubble",
                "Nhóm Nội Dung": "Công thức & Hương vị mới",
                "Nội dung bài đăng": "Hũ Greek Yogurt mix granola hạt dinh dưỡng và trái cây tươi theo mùa",
                "Likes": 330,
                "Comments": 44,
                "Shares": 22,
                "Ngày đăng": d2,
                "Link bài viết": "https://www.facebook.com/suachuahylapbubble",
            },
            {
                "Phân loại": "Đối thủ",
                "Page / Thương hiệu": "Việt Healthy",
                "Link Page": "https://www.facebook.com/viethealthy",
                "Nhóm Nội Dung": "Ưu đãi & Combo bán hàng",
                "Nội dung bài đăng": "Combo bữa sáng eat-clean kèm sữa chua Hy Lạp giảm 15% cho đơn đặt trước",
                "Likes": 275,
                "Comments": 31,
                "Shares": 19,
                "Ngày đăng": d4,
                "Link bài viết": "https://www.facebook.com/viethealthy",
            },
            {
                "Phân loại": "Đối thủ",
                "Page / Thương hiệu": "Sữa chua dẻo Ting Tong",
                "Link Page": "https://www.facebook.com/suachuadeotingtong",
                "Nhóm Nội Dung": "Thương hiệu & Đời sống",
                "Nội dung bài đăng": "Góc tụ tập cuối tuần cùng sữa chua dẻo cacao, matcha và trái cây tươi",
                "Likes": 198,
                "Comments": 25,
                "Shares": 11,
                "Ngày đăng": d6,
                "Link bài viết": "https://www.facebook.com/suachuadeotingtong",
            },
        ]
        df = pd.DataFrame(sample)
        df["Tổng
