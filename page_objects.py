"""
Page Object Model — Abstract base + Google Flow implementation.
Tách browser interactions khỏi automation logic,
cho phép mở rộng sang các nền tảng khác (CapCut, Canva...).
"""
import logging
from abc import ABC, abstractmethod
from typing import Optional

from playwright.sync_api import (
    Page,
    TimeoutError as PlaywrightTimeout,
    Error as PlaywrightError,
)

logger = logging.getLogger(__name__)


class PlatformAutomation(ABC):
    """Interface cho mọi platform (Google Flow, CapCut, Canva...)."""

    @abstractmethod
    def create_project(self) -> None:
        """Tạo project/workspace mới trên platform."""
        ...

    @abstractmethod
    def upload_image(self, path: str) -> bool:
        """Upload ảnh lên platform. Returns True nếu thành công."""
        ...

    @abstractmethod
    def select_image_as_input(self) -> bool:
        """Chọn ảnh đã upload làm dữ liệu đầu vào. Returns True nếu thành công."""
        ...

    @abstractmethod
    def configure_settings(self, mode: str) -> None:
        """Cấu hình settings (image/video mode, resolution...)."""
        ...

    @abstractmethod
    def enter_prompt(self, prompt: str) -> None:
        """Nhập prompt vào textbox."""
        ...

    @abstractmethod
    def send_prompt(self) -> None:
        """Gửi prompt đi (nhấn nút Send)."""
        ...

    @abstractmethod
    def wait_for_result(self, timeout_ms: int) -> bool:
        """Chờ kết quả AI render xong. Returns True nếu có kết quả."""
        ...

    @abstractmethod
    def download_result(self) -> bool:
        """Tải kết quả về máy. Returns True nếu thành công."""
        ...


class GoogleFlowPage(PlatformAutomation):
    """Concrete implementation cho Google Flow (labs.google/fx/vi/tools/flow)."""

    def __init__(self, page: Page, selectors: dict, log_fn=None):
        """
        Args:
            page: Playwright Page instance.
            selectors: Dict từ selectors.yaml (mỗi key có 'primary'/'fallback').
            log_fn: Callable để ghi log (optional).
        """
        self.page = page
        self.selectors = selectors
        self._log_fn = log_fn or (lambda msg: logger.info(msg))

    def _log(self, msg: str):
        """Ghi log qua callback."""
        self._log_fn(msg)

    def _get_sel(self, name: str) -> str:
        """Lấy primary selector theo tên."""
        sel = self.selectors.get(name, {})
        if isinstance(sel, dict):
            return sel.get("primary", "")
        return str(sel)

    def _get_fallback(self, name: str) -> str:
        """Lấy fallback selector theo tên."""
        sel = self.selectors.get(name, {})
        if isinstance(sel, dict):
            return sel.get("fallback", "")
        return ""

    def safe_click(self, selector_name: str, description: str,
                   timeout: int = 8000, force: bool = False,
                   retries: int = 3) -> bool:
        """
        Click an toàn với retry (exponential backoff).
        Thử primary selector trước, fallback nếu thất bại.
        Returns True nếu click thành công.
        """
        primary = self._get_sel(selector_name)
        fallback = self._get_fallback(selector_name)

        for attempt in range(1, retries + 1):
            # Thử primary
            try:
                self.page.locator(primary).first.click(
                    timeout=timeout, force=force
                )
                return True
            except (PlaywrightTimeout, PlaywrightError) as e:
                # Thử fallback nếu có
                if fallback:
                    try:
                        self.page.locator(fallback).first.click(
                            timeout=timeout // 2, force=force
                        )
                        return True
                    except (PlaywrightTimeout, PlaywrightError):
                        pass

                wait_s = attempt * 2
                if attempt < retries:
                    self._log(f"  ↳ {description} thất bại (lần {attempt}/{retries}): {e}")
                    self._log(f"     Retry sau {wait_s}s...")
                    self.page.wait_for_timeout(wait_s * 1000)
                else:
                    self._log(f"  ✗ {description} thất bại sau {retries} lần!")
        return False

    def safe_click_raw(self, selector: str, description: str,
                       timeout: int = 8000, force: bool = False,
                       retries: int = 3) -> bool:
        """Click an toàn với raw selector string (không qua YAML lookup)."""
        for attempt in range(1, retries + 1):
            try:
                self.page.locator(selector).first.click(
                    timeout=timeout, force=force
                )
                return True
            except (PlaywrightTimeout, PlaywrightError) as e:
                wait_s = attempt * 2
                if attempt < retries:
                    self._log(f"  ↳ {description} thất bại (lần {attempt}/{retries}): {e}")
                    self.page.wait_for_timeout(wait_s * 1000)
                else:
                    self._log(f"  ✗ {description} thất bại sau {retries} lần!")
        return False

    def dismiss_overlays(self):
        """Xoá các Radix popper overlay bằng neutral click + Escape."""
        try:
            vp = self.page.viewport_size
            cx = (vp["width"] // 2) if vp else 400
            cy = (vp["height"] // 2) if vp else 300
            self.page.mouse.click(cx, cy)
            self.page.wait_for_timeout(500)
            self.page.keyboard.press("Escape")
            self.page.wait_for_timeout(500)
            self.page.keyboard.press("Escape")
            self.page.wait_for_timeout(800)
        except (PlaywrightTimeout, PlaywrightError):
            pass

    def count_sidebar_images(self) -> int:
        """Đếm số ảnh googleusercontent trong sidebar."""
        try:
            sidebar = self.page.locator(
                '[class*="sidebar"], [class*="asset"], [class*="media"], [class*="gallery"]'
            )
            if sidebar.count() > 0:
                return sidebar.first.locator('img[src*="googleusercontent"]').count()
            return self.page.locator('img[src*="googleusercontent"]').count()
        except (PlaywrightTimeout, PlaywrightError):
            return 0

    def check_safety_rejection(self) -> bool:
        """Kiểm tra xem AI có từ chối prompt không (safety filter)."""
        try:
            rejection = self.page.locator('text=/không thể|vi phạm|safety|blocked/i')
            if rejection.count() > 0:
                self._log("⚠ AI từ chối prompt — safety filter!")
                return True
        except (PlaywrightTimeout, PlaywrightError):
            pass
        return False

    # ---- PlatformAutomation Interface ----

    def create_project(self) -> None:
        """Tại trang chủ, nhấn nút '+ Dự án mới'."""
        if not self.safe_click("new_project", "Dự án mới",
                               timeout=15000):
            # Fallback bằng get_by_text
            try:
                self.page.get_by_text("Dự án mới").or_(
                    self.page.get_by_text("New project")
                ).first.click()
            except (PlaywrightTimeout, PlaywrightError):
                self._log("  ✗ Không thể tạo dự án mới!")

    def upload_image(self, path: str) -> bool:
        """Upload ảnh qua menu (+) hoặc hidden input."""
        # Cách 1: Menu (+) → "Tải hình ảnh lên"
        try:
            primary = self._get_sel("top_right_plus")
            self.page.locator(primary).first.click(timeout=8000)
            self.page.wait_for_timeout(1500)

            upload_sel = self._get_sel("upload_menu_item")
            with self.page.expect_file_chooser(timeout=15000) as fc_info:
                self.page.locator(upload_sel).first.click(timeout=5000)
            fc_info.value.set_files(path)
            return True
        except (PlaywrightTimeout, PlaywrightError) as e:
            self._log(f"  ↳ Menu upload thất bại ({e}), thử hidden input...")

        # Cách 2: Hidden file input
        try:
            hidden_sel = self._get_sel("hidden_file_input")
            self.page.locator(hidden_sel).first.set_input_files(path)
            return True
        except (PlaywrightTimeout, PlaywrightError) as e:
            self._log(f"  ✗ Hidden input cũng thất bại: {e}")
            return False

    def select_image_as_input(self) -> bool:
        """Nhấn (+) input bar → chọn ảnh vừa upload."""
        if not self.safe_click("input_bar_plus", "Input bar (+)",
                               timeout=15000):
            return False
        self.page.wait_for_timeout(3000)

        # Tìm và click ảnh trong picker
        try:
            popup_imgs = self.page.locator('img[src*="googleusercontent"]')
            if popup_imgs.count() > 0:
                popup_imgs.first.click(timeout=5000)
                self._log("  ✓ Đã chọn ảnh từ picker.")
                self.page.wait_for_timeout(2000)
                return True
        except (PlaywrightTimeout, PlaywrightError):
            pass

        # Fallback: role option
        try:
            self.page.locator('[role="option"], [role="gridcell"]').first.click(timeout=5000)
            self.page.wait_for_timeout(2000)
            return True
        except (PlaywrightTimeout, PlaywrightError):
            self._log("  ⚠ Không thể chọn ảnh.")
            return False

    def configure_settings(self, mode: str) -> None:
        """Cấu hình settings cho image hoặc video mode."""
        if mode == "image":
            self._configure_image_settings()
        elif mode == "video":
            self._configure_video_settings()

    def _configure_image_settings(self):
        """Mở settings → Image tab → Portrait → x1 → Nano Banana Pro."""
        if not self.safe_click("settings_trigger", "Settings trigger", timeout=8000):
            return
        self.page.wait_for_timeout(2000)

        self.safe_click("tab_image", "Tab Image", timeout=5000, force=True)
        self.page.wait_for_timeout(1000)

        self.safe_click("portrait", "Portrait", timeout=5000, force=True)
        self.page.wait_for_timeout(1000)

        self.safe_click("batch_x1", "Batch x1", timeout=3000, force=True)
        self.page.wait_for_timeout(500)

        # Nano Banana Pro via JS
        try:
            self.page.evaluate("""
                const items = document.querySelectorAll(
                    '[role="menuitemradio"], [role="option"], [role="menuitem"]'
                );
                for (const item of items) {
                    if (item.textContent.trim().includes('Nano Banana Pro')) {
                        item.click();
                        break;
                    }
                }
            """)
            self.page.wait_for_timeout(1000)
        except (PlaywrightTimeout, PlaywrightError):
            self._log("  ↳ Nano Banana Pro select thất bại, dùng model mặc định.")

        self.dismiss_overlays()

    def _configure_video_settings(self):
        """Mở settings → Video tab."""
        if not self.safe_click("settings_trigger", "Settings trigger", timeout=8000):
            return
        self.page.wait_for_timeout(2000)

        self.safe_click("tab_video", "Tab Video", timeout=5000, force=True)
        self.page.wait_for_timeout(1500)

        self.dismiss_overlays()

    def enter_prompt(self, prompt: str) -> None:
        """Nhập prompt vào textbox."""
        textbox_sel = self._get_sel("textbox")
        textbox = self.page.locator(textbox_sel).first
        textbox.click(force=True, timeout=15000)
        self.page.wait_for_timeout(800)
        textbox.fill("")
        self.page.wait_for_timeout(300)
        textbox.type(prompt, delay=15)
        self.page.wait_for_timeout(1000)

    def send_prompt(self) -> None:
        """Nhấn nút mũi tên gửi prompt."""
        if not self.safe_click("send_button", "Send button",
                               timeout=15000, force=True):
            # Fallback: Enter
            try:
                textbox_sel = self._get_sel("textbox")
                self.page.locator(textbox_sel).first.press("Enter")
            except (PlaywrightTimeout, PlaywrightError):
                pass
        self.page.wait_for_timeout(2000)

    def wait_for_result(self, timeout_ms: int) -> bool:
        """Chờ kết quả (video/image) xuất hiện."""
        try:
            result_sel = self._get_sel("result_video")
            self.page.wait_for_selector(
                result_sel, timeout=timeout_ms, state="visible"
            )
            self.page.wait_for_timeout(5000)
            return True
        except PlaywrightTimeout:
            return False

    def download_result(self) -> bool:
        """Tải kết quả về máy."""
        if not self.safe_click("download_button", "Download", timeout=15000):
            # Fallback: menu 3 chấm
            try:
                more_btn = self.page.locator(
                    'button:has(i:text("more_vert")), button:has-text("⋮")'
                ).last
                more_btn.click(timeout=5000)
                self.page.wait_for_timeout(1500)
                self.page.get_by_text("Tải xuống").or_(
                    self.page.get_by_text("Download")
                ).first.click()
                self.page.wait_for_timeout(3000)
                return True
            except (PlaywrightTimeout, PlaywrightError):
                self._log("  ✗ Không thể tải kết quả.")
                return False

        self.page.wait_for_timeout(2000)
        # Thử chọn 720p
        self.safe_click("download_720p", "720p option", timeout=5000)
        self.page.wait_for_timeout(3000)
        return True
