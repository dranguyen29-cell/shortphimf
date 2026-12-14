import argparse
import json
import os
import sys
from datetime import date, datetime
from pathlib import Path

import requests

# Đảm bảo output console hỗ trợ UTF-8 tiếng Việt trên Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
sys.path.append(str(PROJECT_ROOT / "suno_automation"))

from modules.image_generator import ImageGenerator  # noqa: E402

DEFAULT_QUEUE_PATH = BASE_DIR / "posts_queue.json"
DEFAULT_ENV_PATH = BASE_DIR / ".env"
GRAPH_VERSION = os.environ.get("FB_GRAPH_VERSION", "v21.0")
GRAPH_BASE_URL = f"https://graph.facebook.com/{GRAPH_VERSION}"
PLACEHOLDER_MARKER = "DAN_LINK_SHOPEE"


def load_env_file(env_path: Path) -> None:
    """Nạp biến môi trường từ file .env nếu tồn tại (không ghi đè biến đã set)."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def get_fb_credentials() -> tuple[str, str]:
    """Lấy FB_PAGE_ID và FB_PAGE_ACCESS_TOKEN từ môi trường."""
    page_id = os.environ.get("FB_PAGE_ID", "").strip()
    token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
    if not page_id or not token:
        raise RuntimeError(
            "Thiếu FB_PAGE_ID hoặc FB_PAGE_ACCESS_TOKEN. "
            f"Hãy tạo file '{DEFAULT_ENV_PATH}' từ '.env.example' và điền token."
        )
    return page_id, token


def load_queue(queue_path: Path) -> list[dict]:
    """Đọc danh sách bài đăng từ JSON."""
    if not queue_path.exists():
        raise FileNotFoundError(f"Không tìm thấy file queue: {queue_path}")
    return json.loads(queue_path.read_text(encoding="utf-8"))


def save_queue(queue_path: Path, posts: list[dict]) -> None:
    """Lưu lại trạng thái queue sau khi đăng."""
    queue_path.write_text(
        json.dumps(posts, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def ensure_post_images(post: dict, generator: ImageGenerator) -> list[Path]:
    """Kiểm tra hoặc tự động sinh ảnh AI cho bài viết nếu chưa có file trên đĩa."""
    aspect_ratio = post.get("aspect_ratio", "4:5")
    resolved_paths: list[Path] = []

    for idx, item in enumerate(post.get("images", []), start=1):
        rel_path = item["path"]
        img_path = PROJECT_ROOT / rel_path
        img_path.parent.mkdir(parents=True, exist_ok=True)

        if not img_path.exists() or img_path.stat().st_size < 10_000:
            generator.output_dir = str(img_path.parent)
            generated = generator.generate_decor_image(
                prompt=item["prompt"],
                aspect_ratio=aspect_ratio,
                filename=img_path.name,
                style=item.get("style", "photorealistic"),
            )
            if not generated or not Path(generated).exists():
                raise RuntimeError(
                    f"Không thể tạo ảnh thứ {idx} cho bài '{post['id']}'."
                )
        resolved_paths.append(img_path)

    return resolved_paths


def check_token() -> None:
    """Kiểm tra kết nối tới Fanpage qua Facebook Graph API."""
    page_id, token = get_fb_credentials()
    resp = requests.get(
        f"{GRAPH_BASE_URL}/{page_id}",
        params={"fields": "id,name,fan_count", "access_token": token},
        timeout=30,
    )
    data = resp.json()
    if not resp.ok or "error" in data:
        raise RuntimeError(f"Lỗi Graph API: {data.get('error', data)}")
    print(f"✅ Kết nối thành công Page: {data.get('name')} (ID: {data.get('id')})")


def _upload_photo(
    page_id: str,
    token: str,
    image_path: Path,
    caption: str = "",
    published: bool = True,
) -> dict:
    """Tải 1 ảnh lên Fanpage (published=True để đăng ngay, False để gắn vào bài nhiều ảnh)."""
    with open(image_path, "rb") as img_file:
        resp = requests.post(
            f"{GRAPH_BASE_URL}/{page_id}/photos",
            data={
                "caption": caption if published else "",
                "published": "true" if published else "false",
                "access_token": token,
            },
            files={"source": img_file},
            timeout=90,
        )
    data = resp.json()
    if not resp.ok or "error" in data:
        raise RuntimeError(f"Lỗi upload ảnh '{image_path.name}': {data.get('error', data)}")
    return data


def publish_to_facebook(post: dict, image_paths: list[Path]) -> tuple[str, str | None]:
    """Đăng bài (1 ảnh hoặc nhiều ảnh) và trả về (post_id, comment_id)."""
    page_id, token = get_fb_credentials()
    caption = post["caption"].strip()

    if not image_paths:
        resp = requests.post(
            f"{GRAPH_BASE_URL}/{page_id}/feed",
            json={"message": caption, "access_token": token},
            timeout=60,
        )
        data = resp.json()
        if not resp.ok or "error" in data:
            raise RuntimeError(f"Lỗi đăng bài text: {data.get('error', data)}")
        post_id = data["id"]
    elif len(image_paths) == 1:
        data = _upload_photo(page_id, token, image_paths[0], caption=caption, published=True)
        post_id = data.get("post_id") or data["id"]
    else:
        attached_media = []
        for path in image_paths:
            uploaded = _upload_photo(page_id, token, path, published=False)
            attached_media.append({"media_fbid": uploaded["id"]})

        resp = requests.post(
            f"{GRAPH_BASE_URL}/{page_id}/feed",
            json={
                "message": caption,
                "attached_media": attached_media,
                "access_token": token,
            },
            timeout=60,
        )
        data = resp.json()
        if not resp.ok or "error" in data:
            raise RuntimeError(f"Lỗi đăng bài nhiều ảnh: {data.get('error', data)}")
        post_id = data["id"]

    comment_id = None
    first_comment = post.get("first_comment", "").strip()
    if first_comment:
        if PLACEHOLDER_MARKER in first_comment:
            print("⚠️ Bỏ qua bình luận đầu tiên vì anh chưa thay link Shopee thật vào queue.")
        else:
            c_resp = requests.post(
                f"{GRAPH_BASE_URL}/{post_id}/comments",
                data={"message": first_comment, "access_token": token},
                timeout=30,
            )
            c_data = c_resp.json()
            if c_resp.ok and "id" in c_data:
                comment_id = c_data["id"]
            else:
                print(f"⚠️ Đăng bài xong nhưng lỗi thả comment: {c_data.get('error', c_data)}")

    return post_id, comment_id


def select_pending_posts(posts: list[dict], due_only: bool, max_posts: int) -> list[dict]:
    """Lọc các bài đang chờ đăng theo lịch hoặc lấy bài kế tiếp."""
    today_str = date.today().isoformat()
    selected = []
    for post in posts:
        if post.get("status", "pending") != "pending":
            continue
        scheduled = post.get("scheduled_date", "")
        if due_only and scheduled and scheduled > today_str:
            continue
        selected.append(post)
        if len(selected) >= max_posts:
            break
    return selected


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Tự động tạo ảnh Decor và đăng bài lên Facebook Fanpage qua Graph API"
    )
    parser.add_argument("--queue", type=Path, default=DEFAULT_QUEUE_PATH, help="Đường dẫn posts_queue.json")
    parser.add_argument("--env", type=Path, default=DEFAULT_ENV_PATH, help="Đường dẫn file .env")
    parser.add_argument("--check-token", action="store_true", help="Kiểm tra Page ID và Token")
    parser.add_argument("--prepare-images", action="store_true", help="Sinh sẵn ảnh cho các bài pending")
    parser.add_argument("--dry-run", action="store_true", help="Xem trước bài sẽ đăng mà không gọi Facebook")
    parser.add_argument("--post-next", action="store_true", help="Đăng ngay bài pending tiếp theo")
    parser.add_argument("--post-due", action="store_true", help="Đăng các bài pending đã đến lịch (<= hôm nay)")
    parser.add_argument("--max-posts", type=int, default=1, help="Số bài tối đa đăng trong 1 lần chạy")
    args = parser.parse_args()

    load_env_file(args.env)

    if args.check_token:
        check_token()
        return 0

    posts = load_queue(args.queue)
    generator = ImageGenerator(output_dir=str(BASE_DIR / "media"))

    if args.prepare_images:
        pending = [p for p in posts if p.get("status", "pending") == "pending"]
        print(f"🖼️ Đang chuẩn bị ảnh cho {len(pending)} bài pending...")
        for post in pending:
            paths = ensure_post_images(post, generator)
            print(f"   - {post['id']}: {len(paths)} ảnh sẵn sàng")
        return 0

    if not (args.dry_run or args.post_next or args.post_due):
        parser.print_help()
        return 0

    targets = select_pending_posts(posts, due_only=args.post_due, max_posts=args.max_posts)
    if not targets:
        print("ℹ️ Không có bài nào phù hợp để đăng lúc này.")
        return 0

    for post in targets:
        print(f"\n📌 Xử lý bài [{post['id']}] - {post.get('title', '')}")
        if args.dry_run:
            img_list = [item["path"] for item in post.get("images", [])]
            print(f"   Ngày dự kiến : {post.get('scheduled_date', 'chưa đặt')}")
            print(f"   Số ảnh       : {len(img_list)} -> {img_list}")
            print(f"   Caption      :\n{post['caption']}\n")
            comment_preview = post.get("first_comment", "").strip() or "(Không gắn link - giữ sạch Page)"
            print(f"   First Comment: {comment_preview}")
            continue

        image_paths = ensure_post_images(post, generator)
        post_id, comment_id = publish_to_facebook(post, image_paths)
        post["status"] = "posted"
        post["fb_post_id"] = post_id
        post["fb_comment_id"] = comment_id
        post["posted_at"] = datetime.now().isoformat(timespec="seconds")
        save_queue(args.queue, posts)

        print(f"✅ Đã đăng thành công! Post ID: {post_id}")
        if comment_id:
            print(f"💬 Đã tự động gắn link tại Comment ID: {comment_id}")

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"❌ Lỗi: {exc}", file=sys.stderr)
        raise SystemExit(1)
