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


def _build_sample_df(my_page_url: str, now_utc: datetime, days_back: int = 7) -> pd.DataFrame:
    """Tạo dữ liệu mẫu nằm gọn trong khoảng days_back ngày gần nhất."""
    cutoff_dt = now_utc - timedelta(days=days_back)
    raw_items = [
        (
            0,
            "Page Nhà",
            "Yogurt Garden (Page Nhà)",
            my_page_url or "https://www.facebook.com/profile.php?id=61558845712653",
            "Công thức & Hương vị mới",
            "Sữa chua Hy Lạp vị dâu tây & hồng lê sánh mịn, đặt hũ ăn xế văn phòng hôm nay",
            210,
            28,
            15,
            my_page_url or "https://www.facebook.com/profile.php?id=61558845712653",
        ),
        (
            1,
            "Đối thủ",
            "Lucas Greek Yogurt Vietnam",
            "https://www.facebook.com/lucasgreekyogurt",
            "Dinh dưỡng & Quy trình",
            "Quy trình ủ tách whey chuẩn vị Hy Lạp, giữ trọn đạm tự nhiên và độ dẻo mịn",
            465,
            62,
            41,
            "https://www.facebook.com/lucasgreekyogurt",
        ),
        (
            2,
            "Đối thủ",
            "Sữa chua Hy Lạp Bubble",
            "https://www.facebook.com/suachuahylapbubble",
            "Công thức & Hương vị mới",
            "Hũ Greek Yogurt mix granola hạt dinh dưỡng và trái cây tươi theo mùa",
            330,
            44,
            22,
            "https://www.facebook.com/suachuahylapbubble",
        ),
        (
            4,
            "Đối thủ",
            "Việt Healthy",
            "https://www.facebook.com/viethealthy",
            "Ưu đãi & Combo bán hàng",
            "Combo bữa sáng eat-clean kèm sữa chua Hy Lạp giảm 15% cho đơn đặt trước",
            275,
            31,
            19,
            "https://www.facebook.com/viethealthy",
        ),
        (
            6,
            "Đối thủ",
            "Sữa chua dẻo Ting Tong",
            "https://www.facebook.com/suachuadeotingtong",
            "Thương hiệu & Đời sống",
            "Góc tụ tập cuối tuần cùng sữa chua dẻo cacao, matcha và trái cây tươi",
            198,
            25,
            11,
            "https://www.facebook.com/suachuadeotingtong",
        ),
    ]

    rows = []
    for days_ago, role, brand, page_url, topic, content, likes, comments, shares, post_url in raw_items:
        post_dt = now_utc - timedelta(days=days_ago)
        if post_dt < cutoff_dt:
            continue
        rows.append(
            {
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
            }
        )

    return pd.DataFrame(rows)


def
