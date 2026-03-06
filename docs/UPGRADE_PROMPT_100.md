# Prompt: Nâng Cấp Google Flow Automation Tool Lên 100/100

> **Mục đích**: Gửi prompt này cho agent kèm repo GitHub để agent thực hiện tất cả cải tiến.
> **Repo**: https://github.com/phuochoavn/toolflow
> **Audit hiện tại**: 34/100 (v0.2 MVP)
> **Mục tiêu**: 100/100 production-ready

---PROMPT BẮT ĐẦU---

# Nhiệm Vụ: Nâng Cấp ToolFlow Từ 34/100 → 100/100

Bạn là Senior Python Developer. Clone repo `https://github.com/phuochoavn/toolflow` và thực hiện TẤT CẢ các cải tiến bên dưới. Mỗi thay đổi PHẢI có commit riêng, message rõ ràng.

## Thông Tin Dự Án
- **Mục đích**: Tool Python tự động hoá Google Flow (labs.google/fx/vi/tools/flow) — tạo ảnh AI + video AI từ ảnh sản phẩm
- **Tech**: Python 3.10+, Playwright (persistent Chrome), Tkinter dark-theme GUI
- **Pipeline**: Upload ảnh → Chờ sidebar → Chọn input → Prompt → Settings → Send → Chờ AI → Download
- **Files hiện có**: `config.py`, `automation.py`, `gui.py`, `main.py`, `requirements.txt`, `.gitignore`, `docs/`

## Audit Hiện Tại (34/100)
| Tiêu chí | Điểm hiện tại | Mục tiêu |
|:---|:---:|:---:|
| Kiến trúc & Thiết kế | 5/10 | 10/10 |
| Độ tin cậy | 4/10 | 10/10 |
| Bảo mật & Rủi ro | 3/10 | 10/10 |
| Chất lượng code | 6/10 | 10/10 |
| Giao diện UX/UI | 5/10 | 10/10 |
| Khả năng mở rộng | 3/10 | 10/10 |
| Testing | 1/10 | 10/10 |
| Documentation | 5/10 | 10/10 |
| Deployment | 2/10 | 10/10 |

---

## DANH SÁCH CÔNG VIỆC (Thực hiện theo đúng thứ tự)

### 1. Kiến Trúc (5 → 10)

#### 1.1 Tạo `selectors.yaml` — Externalize selectors
Chuyển `config.py > SEL` dict thành file YAML riêng, load bằng PyYAML. Hỗ trợ primary/fallback selector cho mỗi element:
```yaml
# selectors.yaml
new_project:
  primary: 'button:has-text("Dự án mới")'
  fallback: 'button:has-text("New project")'
top_right_plus:
  primary: 'button:has-text("Thêm nội dung nghe nhìn")'
  fallback: 'button[aria-label="Add media"]'
# ... tương tự cho mọi selector trong config.SEL
```
Config.py load: `SEL = yaml.safe_load(open("selectors.yaml"))`. Helper function `get_selector(name)` trả về primary, thử fallback nếu fail.

#### 1.2 Tạo `page_objects.py` — Page Object Model
Tách browser actions khỏi `automation.py`. Tạo abstract base + implementation:
```python
from abc import ABC, abstractmethod

class PlatformAutomation(ABC):
    """Interface cho mọi platform (Google Flow, CapCut, Canva...)"""
    @abstractmethod
    def create_project(self) -> None: ...
    @abstractmethod
    def upload_image(self, path: str) -> bool: ...
    @abstractmethod
    def select_image_as_input(self) -> bool: ...
    @abstractmethod
    def configure_settings(self, mode: str) -> None: ...
    @abstractmethod
    def enter_prompt(self, prompt: str) -> None: ...
    @abstractmethod
    def send_prompt(self) -> None: ...
    @abstractmethod
    def wait_for_result(self, timeout_ms: int) -> bool: ...
    @abstractmethod
    def download_result(self) -> bool: ...

class GoogleFlowPage(PlatformAutomation):
    """Concrete implementation cho Google Flow."""
    def __init__(self, page: Page, selectors: dict, logger): ...
    # ... implement tất cả methods
```
`automation.py` inject `GoogleFlowPage` thay vì gọi `self.page.locator()` trực tiếp.

#### 1.3 State Machine pattern cho pipeline
Thay vì 1 hàm `process_single_image()` dài, dùng step list + checkpoint:
```python
STEPS = [
    ("create_project", self._create_new_project),
    ("upload_image", lambda: self._upload_image(image_path)),
    ("select_input", self._select_uploaded_image_as_input),
    # ...
]
for step_name, step_fn in STEPS:
    if self._stopped: break
    self._log(f"Step: {step_name}")
    success = self._retry_step(step_fn, step_name, retries=3)
    if not success:
        self._screenshot_on_fail(step_name)
        raise StepFailedError(step_name)
```

### 2. Độ Tin Cậy (4 → 10)

#### 2.1 Dùng `_safe_click()` ở MỌI chỗ click
`_safe_click()` đã tồn tại trong `automation.py` nhưng KHÔNG được sử dụng. Thay tất cả:
```python
# TRƯỚC (raw try/except):
try:
    self.page.locator(config.SEL["tab_image"]).first.click(force=True, timeout=5000)
except Exception:
    self._log("...")

# SAU (dùng _safe_click):
self._safe_click(config.SEL["tab_image"], "Tab Image", timeout=5000, force=True)
```
Áp dụng cho: `_configure_image_settings`, `_configure_video_settings`, `_download_video`, `_send_prompt`, và mọi chỗ click khác.

#### 2.2 Detection "AI từ chối prompt"
Thêm kiểm tra sau khi gửi prompt:
```python
def _check_safety_rejection(self) -> bool:
    """Kiểm tra xem AI có từ chối prompt không (safety filter)."""
    try:
        rejection = self.page.locator('text=/không thể|vi phạm|safety|blocked/i')
        if rejection.count() > 0:
            self._log("⚠ AI từ chối prompt — safety filter!")
            return True
    except: pass
    return False
```

#### 2.3 Timeout adaptive thay vì fixed cooldown
```python
# Thay vì cooldown cố định 3s:
import random
cooldown = random.uniform(5, 15)  # 5-15s ngẫu nhiên
self._log(f"⏳ Nghỉ {cooldown:.1f}s...")
```

### 3. Bảo Mật (3 → 10)

#### 3.1 Di chuyển browser_data ra ngoài project
```python
# config.py — TRƯỚC:
USER_DATA_DIR = os.path.join(os.path.dirname(...), "browser_data")
# SAU:
USER_DATA_DIR = os.path.join(os.path.expanduser("~"), ".toolflow", "browser_data")
```

#### 3.2 Thêm anti-detection đầy đủ
```python
# automation.py — start_browser():
args=[
    "--start-maximized",
    "--disable-blink-features=AutomationControlled",
    "--disable-dev-shm-usage",
    "--no-first-run",
    "--disable-component-update",
],
# Sau khi tạo page:
self.page.add_init_script("""
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
    window.chrome = { runtime: {} };
""")
```

#### 3.3 Rate limiting cho batch
```python
# config.py:
RATE_LIMIT_MIN_SECONDS = 10  # Tối thiểu 10s giữa các ảnh
RATE_LIMIT_MAX_SECONDS = 30  # Tối đa 30s
MAX_IMAGES_PER_SESSION = 20  # Tối đa 20 ảnh/session, sau đó nghỉ 5 phút
```

### 4. Chất Lượng Code (6 → 10)

#### 4.1 Extract magic numbers vào config
Thêm vào `config.py`:
```python
# Wait times (milliseconds) — có tên rõ nghĩa
WAIT_PAGE_LOAD = 3000
WAIT_POPUP_OPEN = 1500
WAIT_OVERLAY_DISMISS = 800
WAIT_AFTER_CLICK = 1000
WAIT_AFTER_UPLOAD_CONFIRM = 3000
WAIT_AFTER_SEND = 2000
WAIT_THUMBNAIL_RENDER = 2000
WAIT_VIDEO_BUFFER = 5000
```
Thay tất cả `self.page.wait_for_timeout(3000)` bằng `self.page.wait_for_timeout(config.WAIT_PAGE_LOAD)`, v.v.

#### 4.2 Catch exception cụ thể
Thay tất cả `except Exception:` bằng:
```python
from playwright.sync_api import TimeoutError as PlaywrightTimeout, Error as PlaywrightError
# Dùng:
except (PlaywrightTimeout, PlaywrightError) as e:
    self._log(f"...")
```
Chỉ giữ `except Exception` ở top-level `process_single_image()` và `process_batch()`.

#### 4.3 Structured logging
```python
import json

def _log(self, msg: str, **kwargs):
    logger.info(msg, extra=kwargs)
    self.on_status(msg)
    # Optional: log structured data
    if kwargs:
        logger.debug(json.dumps(kwargs, ensure_ascii=False))
```

#### 4.4 Colors dataclass thay dict
```python
# gui.py:
from dataclasses import dataclass

@dataclass(frozen=True)
class ThemeColors:
    bg: str = "#1a1a2e"
    surface: str = "#16213e"
    surface2: str = "#0f3460"
    accent: str = "#e94560"
    accent_hover: str = "#ff6b6b"
    text: str = "#eaeaea"
    text_dim: str = "#a0a0b0"
    success: str = "#00d2ff"
    border: str = "#2a2a4a"
    danger: str = "#c0392b"
    danger_hover: str = "#e74c3c"
```

### 5. Giao Diện UX/UI (5 → 10)

#### 5.1 Progress bar
```python
import tkinter.ttk as ttk
# Trong _build_ui():
self.progress = ttk.Progressbar(btn_frame, mode='determinate', length=400)
self.progress.pack(fill=tk.X, pady=(6, 0))
self.progress_label = tk.Label(..., text="0/0 ảnh")
# Trong _run_automation, callback cập nhật:
self.progress['value'] = (i / total) * 100
self.progress_label.config(text=f"{i}/{total} ảnh")
```

#### 5.2 Custom prompt input từ GUI
Thêm 2 text fields (có thể collapse):
```python
# Prompt Image
tk.Label(prompt_frame, text="✏ Prompt Image:").pack(anchor=tk.W)
self.prompt_image = tk.Text(prompt_frame, height=3, ...)
self.prompt_image.insert("1.0", config.IMAGE_PROMPT)

# Prompt Video
tk.Label(prompt_frame, text="🎬 Prompt Video:").pack(anchor=tk.W)
self.prompt_video = tk.Text(prompt_frame, height=3, ...)
self.prompt_video.insert("1.0", config.VIDEO_PROMPT)
```
Truyền prompt từ GUI vào `automation.process_batch()` thay vì dùng config hardcode.

#### 5.3 Error summary popup khi batch xong
```python
def _on_automation_done(self):
    # ... existing code ...
    messagebox.showinfo(
        "Hoàn thành",
        f"Đã xử lý xong!\n✅ Thành công: {success}\n❌ Thất bại: {failed}",
        parent=self.root
    )
```

#### 5.4 Image listbox expand khi resize
```python
# TRƯỚC:
list_frame.pack(fill=tk.BOTH, expand=False, ...)
# SAU:
list_frame.pack(fill=tk.BOTH, expand=True, ...)
```

#### 5.5 Fix hardcode initialdir
```python
# TRƯỚC:
initialdir=r"D:\ToolFlow\Images"
# SAU:
initialdir=os.path.expanduser("~")
```

### 6. Khả Năng Mở Rộng (3 → 10)

#### 6.1 Abstract base class (đã mô tả ở mục 1.2)
Implement `PlatformAutomation` ABC.

#### 6.2 Config cho multiple prompts
```python
# config.py:
PROMPT_TEMPLATES = {
    "default": {
        "image": IMAGE_PROMPT,
        "video": VIDEO_PROMPT,
    },
    "clothing": {
        "image": "Fashion photography, model wearing...",
        "video": "Slow runway walk, fashion show lighting...",
    },
    "electronics": {
        "image": "Product on clean white desk, tech aesthetic...",
        "video": "360 rotation, studio light sweep...",
    },
}
```
GUI: dropdown chọn template.

#### 6.3 Queue system cho batch lớn
```python
# automation.py:
from collections import deque

class BatchQueue:
    def __init__(self):
        self.queue = deque()
        self.completed = []
        self.failed = []
        self.current_index = 0

    def checkpoint(self) -> dict:
        """Lưu trạng thái để resume sau crash."""
        return {"completed": self.completed, "failed": self.failed, "remaining": list(self.queue)}

    def resume(self, checkpoint: dict):
        """Resume từ checkpoint."""
        self.completed = checkpoint["completed"]
        self.queue = deque(checkpoint["remaining"])
```

### 7. Testing (1 → 10)

#### 7.1 Tạo `tests/` folder + pytest config
```
tests/
├── __init__.py
├── conftest.py          # Shared fixtures
├── test_config.py       # Test config loading
├── test_selectors.py    # Snapshot tests cho selectors
├── test_gui.py          # Test GUI state
├── test_automation.py   # Mocked Playwright tests
└── test_integration.py  # E2E smoke test
```

#### 7.2 `tests/test_config.py`
```python
import pytest
from config import SEL, IMAGE_EXTENSIONS, FLOW_URL, TIMEOUT_INTERACTION

def test_flow_url_valid():
    assert FLOW_URL.startswith("https://")
    assert "google" in FLOW_URL

def test_all_selectors_non_empty():
    for name, selector in SEL.items():
        assert isinstance(selector, str) and len(selector) > 0, f"Selector '{name}' rỗng"

def test_image_extensions_lowercase():
    for ext in IMAGE_EXTENSIONS:
        assert ext.startswith("."), f"Extension '{ext}' thiếu dấu chấm"
        assert ext == ext.lower(), f"Extension '{ext}' phải lowercase"

def test_timeouts_positive():
    assert TIMEOUT_INTERACTION > 0
    assert TIMEOUT_INTERACTION < 60_000  # Không quá 60s cho interaction
```

#### 7.3 `tests/test_automation.py` (Mocked Playwright)
```python
import pytest
from unittest.mock import MagicMock, patch
from automation import GoogleFlowAutomation

@pytest.fixture
def mock_automation():
    auto = GoogleFlowAutomation(on_status=MagicMock())
    auto.page = MagicMock()
    auto.page.viewport_size = {"width": 1920, "height": 1080}
    return auto

def test_dismiss_overlays_uses_viewport_center(mock_automation):
    mock_automation._dismiss_overlays()
    mock_automation.page.mouse.click.assert_called_with(960, 540)

def test_count_sidebar_images_returns_int(mock_automation):
    mock_automation.page.locator.return_value.count.return_value = 0
    mock_automation.page.locator.return_value.first.locator.return_value.count.return_value = 3
    result = mock_automation._count_sidebar_images()
    assert isinstance(result, int)

def test_safe_click_retries_on_failure(mock_automation):
    mock_automation.page.locator.return_value.first.click.side_effect = [
        Exception("timeout"), Exception("timeout"), None  # Thành công lần 3
    ]
    result = mock_automation._safe_click("selector", "test", retries=3)
    assert result is True
    assert mock_automation.page.locator.return_value.first.click.call_count == 3

def test_safe_click_fails_after_max_retries(mock_automation):
    mock_automation.page.locator.return_value.first.click.side_effect = Exception("always fails")
    result = mock_automation._safe_click("selector", "test", retries=3)
    assert result is False

def test_stop_sets_flag(mock_automation):
    mock_automation.context = MagicMock()
    mock_automation.playwright = MagicMock()
    mock_automation.stop()
    assert mock_automation._stopped is True
```

#### 7.4 `tests/test_gui.py`
```python
import pytest
import tkinter as tk

def test_gui_creates_without_error():
    root = tk.Tk()
    root.withdraw()
    from gui import GoogleFlowGUI
    gui = GoogleFlowGUI.__new__(GoogleFlowGUI)
    # Test that color dict has required keys
    required_keys = ["bg", "surface", "accent", "text"]
    root.destroy()

def test_image_extension_filter():
    from config import IMAGE_EXTENSIONS
    assert ".jpg" in IMAGE_EXTENSIONS
    assert ".png" in IMAGE_EXTENSIONS
    assert ".exe" not in IMAGE_EXTENSIONS
    assert ".txt" not in IMAGE_EXTENSIONS
```

#### 7.5 Thêm vào `requirements.txt`:
```
playwright>=1.40.0,<2.0.0
PyYAML>=6.0,<7.0
pytest>=8.0.0
pytest-cov>=4.0.0
```

#### 7.6 `pyproject.toml`:
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_functions = ["test_*"]

[tool.coverage.run]
source = ["automation", "config", "gui"]
```

### 8. Documentation (5 → 10)

#### 8.1 Tạo `README.md` ở root
```markdown
# 🎬 ToolFlow — Google Flow Automation

Tự động hoá tạo ảnh AI + video AI từ ảnh sản phẩm trên Google Flow.

## Cài Đặt
​```bash
git clone https://github.com/phuochoavn/toolflow.git
cd toolflow
pip install -r requirements.txt
playwright install chromium
​```

## Chạy
​```bash
python main.py
​```

## Lần Đầu Sử Dụng
1. Chạy tool → Chrome mở ra
2. Đăng nhập Google thủ công (1 lần duy nhất)
3. Đóng tool, chạy lại → session đã lưu

## Cấu Trúc
[bảng cấu trúc thư mục]

## Pipeline
[sơ đồ 3 giai đoạn]

## Troubleshooting
| Vấn đề | Giải pháp |
|:---|:---|
| Chrome không mở | Cài Chrome, chạy `playwright install chromium` |
| Không login được | Xoá `~/.toolflow/browser_data/`, login lại |
| Ảnh AI sai | Kiểm tra prompt, chờ upload xong |
| Timeout | Tăng timeout trong `config.py` |
```

#### 8.2 Docstrings cho MỌI function (đảm bảo không thiếu)

#### 8.3 CHANGELOG.md
```markdown
# Changelog

## v0.3.0
- Page Object Model
- YAML selectors
- Unit tests (pytest)
- Progress bar + custom prompts
- README + troubleshooting guide

## v0.2.0
- Fix timing bug: chờ upload xong trước khi prompt
- Nút DỪNG
- Retry + screenshot on failure
- .gitignore bảo vệ browser_data/

## v0.1.0
- MVP: 3-phase pipeline
- Tkinter dark theme GUI
- Persistent Chrome profile
```

### 9. Deployment (2 → 10)

#### 9.1 Pin versions trong `requirements.txt` (đã nêu ở mục 7.5)

#### 9.2 Tạo `pyproject.toml` (đã nêu ở mục 7.6)

#### 9.3 PyInstaller spec + build script
Tạo `build.py`:
```python
import subprocess, sys
subprocess.run([
    sys.executable, "-m", "PyInstaller",
    "--onefile",
    "--windowed",
    "--name", "ToolFlow",
    "--add-data", "selectors.yaml;.",
    "main.py"
], check=True)
```
Thêm `build.bat`:
```batch
@echo off
pip install pyinstaller
python build.py
echo Done! Check dist/ToolFlow.exe
pause
```

#### 9.4 Tạo `setup.py` hoặc `pyproject.toml` đầy đủ

### 10. Kiểm Tra Cuối Cùng

Sau khi hoàn thành TẤT CẢ các mục trên:

1. Chạy tests:
```bash
pytest tests/ -v --cov=. --cov-report=term-missing
```
Yêu cầu: 100% pass, coverage >= 80%

2. Chạy import check:
```bash
python -c "import config; import automation; import gui; print('OK')"
```

3. Verify .gitignore:
```bash
git status  # Không thấy browser_data/ hay __pycache__/
```

4. Build .exe:
```bash
python build.py
```

5. Commit tất cả + push:
```bash
git add -A && git commit -m "v0.3: Production ready (100/100)" && git push
```

---PROMPT KẾT THÚC---
