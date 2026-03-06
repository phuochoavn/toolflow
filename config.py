"""
Google Flow Automation Tool — Cấu hình trung tâm
Chứa URL, prompts, timeouts, selectors, và đường dẫn browser profile.
"""
import os

# ============================================================
# URL & Browser
# ============================================================
FLOW_URL = "https://labs.google/fx/vi/tools/flow"

# Persistent browser profile — giữ session Google đã login
USER_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser_data")

# Playwright slow_mo (ms) — ổn định trên Google Flow Material UI
SLOW_MO = 500

# ============================================================
# Prompts
# ============================================================
IMAGE_PROMPT = (
    "Based on the uploaded image, recreate it with a 9:16 vertical aspect ratio. "
    "8k resolution, ultra-detailed, photorealistic lighting, sharp focus. "
    "Maintain the original subject and style, expanding the background naturally vertically."
)

VIDEO_PROMPT = (
    "Review the product without changing its shape, form, or lettering. "
    "Do not add any extra details or embellishments. "
    "Ensure the scene is fully lit with bright, clear lighting. "
    "The camera should move slowly and gracefully, panning primarily from left to right "
    "at a consistent distance. Keep the product's full silhouette in frame at all times "
    "without zooming in."
)

# ============================================================
# Timeouts (milliseconds)
# ============================================================
TIMEOUT_INTERACTION = 15_000       # Menu clicks, tab switches
TIMEOUT_UPLOAD = 60_000            # File dialog & network upload
TIMEOUT_IMAGE_RENDER = 180_000     # Nano Banana image render (~2-3 phút)
TIMEOUT_VIDEO_RENDER = 420_000     # Veo 3.1 video render (~5-7 phút)
TIMEOUT_DOWNLOAD = 60_000          # Tải file .mp4

# ============================================================
# Selectors (Verified March 2026)
# ============================================================
SEL = {
    # Trang chủ
    "new_project": 'button:has-text("Dự án mới")',

    # Upload ảnh — ẩn input file (bypass UI menu)
    "hidden_file_input": 'input[type="file"][accept="image/*"]',

    # Upload ảnh — UI menu (fallback)
    "top_right_plus": 'button:has-text("Thêm nội dung nghe nhìn")',
    "upload_menu_item": 'button[role="menuitem"]:has-text("Tải hình ảnh lên")',

    # Input bar
    "input_bar_plus": 'button:has(i:text("add_2"))',
    "textbox": 'div[role="textbox"]',
    "send_button": 'button:has(i:text("arrow_forward"))',

    # Settings panel
    "settings_trigger": 'button:has-text("Nano Banana")',
    "tab_image": 'button[id*="trigger-IMAGE"]',
    "tab_video": 'button[id*="trigger-VIDEO"]',
    "portrait": 'button[id*="trigger-PORTRAIT"]',
    "batch_x1": 'button:has-text("x1")',

    # Download
    "download_button": 'button:has-text("Tải xuống")',
    "download_720p": 'div[role="menuitem"]:has-text("720p")',

    # Kết quả
    "result_image": 'img[src*="googleusercontent"]',
    "result_video": 'video, [class*="video-player"]',
}

# ============================================================
# Định dạng ảnh hỗ trợ
# ============================================================
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
