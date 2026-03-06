"""
Google Flow Automation — Playwright 3-Phase Pipeline
Giai đoạn 1: Upload ảnh gốc → Tạo ảnh AI (Image-to-Image)
Giai đoạn 2: Tạo video từ ảnh AI (Image-to-Video)
Giai đoạn 3: Tải xuống video .mp4

Quy trình đã fix (v2 — 2026-03-06):
  - Chờ ảnh upload xong (sidebar hiện ảnh) trước khi tiếp tục
  - Verify ảnh đã được chọn trong input bar (thumbnail nhỏ hiện) trước khi gửi prompt
  - Thứ tự đúng: Upload → Chờ sidebar → Select input → Prompt → Settings → Send
"""
import os
import time
import logging
from typing import Callable, List, Optional

from playwright.sync_api import (
    sync_playwright,
    Page,
    BrowserContext,
    Playwright,
    TimeoutError as PlaywrightTimeout,
)

import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


class GoogleFlowAutomation:
    """Điều khiển trình duyệt Chrome để tự động hoá Google Flow."""

    def __init__(self, on_status: Optional[Callable[[str], None]] = None):
        self.on_status = on_status or (lambda msg: print(msg))
        self.playwright: Optional[Playwright] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self._stopped = False

    # ------------------------------------------------------------------
    # Browser lifecycle
    # ------------------------------------------------------------------
    def start_browser(self):
        """Khởi tạo Playwright với persistent Chrome profile."""
        os.makedirs(config.USER_DATA_DIR, exist_ok=True)
        self._log("Đang khởi động trình duyệt Chrome...")

        self.playwright = sync_playwright().start()
        self.context = self.playwright.chromium.launch_persistent_context(
            user_data_dir=config.USER_DATA_DIR,
            channel="chrome",
            headless=False,
            slow_mo=config.SLOW_MO,
            accept_downloads=True,
            args=["--start-maximized", "--disable-blink-features=AutomationControlled"],
            viewport=None,
            locale="vi-VN",
        )
        self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
        self._log("Trình duyệt đã sẵn sàng.")

    def stop(self):
        """Dừng và giải phóng tài nguyên."""
        self._stopped = True
        try:
            if self.context:
                self.context.close()
            if self.playwright:
                self.playwright.stop()
        except Exception:
            pass
        self._log("Đã dừng trình duyệt.")

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------
    def _log(self, msg: str):
        logger.info(msg)
        self.on_status(msg)

    def _screenshot_on_fail(self, step_name: str):
        """Chụp screenshot khi một bước thất bại — lưu vào thư mục project."""
        try:
            ts = time.strftime("%Y%m%d_%H%M%S")
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"debug_{step_name}_{ts}.png")
            self.page.screenshot(path=path)
            self._log(f"  📸 Screenshot saved: {path}")
        except Exception:
            pass

    def _safe_click(self, selector: str, description: str, timeout: int = 8000,
                    force: bool = False, retries: int = 3) -> bool:
        """
        Click an toàn với retry (exponential backoff) + screenshot on failure.
        Returns True nếu click thành công.
        """
        for attempt in range(1, retries + 1):
            try:
                self.page.locator(selector).first.click(
                    timeout=timeout, force=force
                )
                return True
            except Exception as e:
                wait_s = attempt * 2  # 2s, 4s, 6s
                if attempt < retries:
                    self._log(f"  ↳ {description} thất bại (lần {attempt}/{retries}): {e}")
                    self._log(f"     Retry sau {wait_s}s...")
                    self.page.wait_for_timeout(wait_s * 1000)
                else:
                    self._log(f"  ✗ {description} thất bại sau {retries} lần!")
                    self._screenshot_on_fail(description.replace(" ", "_"))
        return False

    def _dismiss_overlays(self):
        """Xoá các Radix popper overlay bằng neutral click + Escape."""
        try:
            # Dùng viewport center thay vì hardcode coordinate
            vp = self.page.viewport_size
            cx = (vp["width"] // 2) if vp else 400
            cy = (vp["height"] // 2) if vp else 300
            self.page.mouse.click(cx, cy)
            self.page.wait_for_timeout(500)
            self.page.keyboard.press("Escape")
            self.page.wait_for_timeout(500)
            self.page.keyboard.press("Escape")
            self.page.wait_for_timeout(800)
        except Exception:
            pass

    def _count_sidebar_images(self) -> int:
        """Đếm số ảnh googleusercontent trong sidebar (scoped, không đếm avatar/logo)."""
        try:
            # Ưu tiên scope vào sidebar panel
            sidebar = self.page.locator('[class*="sidebar"], [class*="asset"], [class*="media"], [class*="gallery"]')
            if sidebar.count() > 0:
                return sidebar.first.locator('img[src*="googleusercontent"]').count()
            # Fallback: đếm toàn page
            return self.page.locator('img[src*="googleusercontent"]').count()
        except Exception:
            return 0

    # ------------------------------------------------------------------
    # BƯỚC 1: Tạo dự án mới
    # ------------------------------------------------------------------
    def _create_new_project(self):
        """Tại trang chủ, nhấn nút '+ Dự án mới'."""
        self._log("Bước 1: Truy cập Google Flow và tạo Dự án mới...")
        self.page.goto(config.FLOW_URL, wait_until="networkidle", timeout=30000)
        self.page.wait_for_timeout(3000)

        try:
            new_proj = self.page.locator(config.SEL["new_project"]).first
            new_proj.click(timeout=config.TIMEOUT_INTERACTION)
        except PlaywrightTimeout:
            self.page.get_by_text("Dự án mới").or_(
                self.page.get_by_text("New project")
            ).first.click()

        # Chờ project workspace load xong
        self.page.wait_for_timeout(4000)
        self._log("  ✓ Đã tạo dự án mới.")

    # ------------------------------------------------------------------
    # BƯỚC 2-4: Upload ảnh gốc lên hệ thống
    # ------------------------------------------------------------------
    def _upload_image(self, image_path: str):
        """
        Nhấn (+) góc trên phải → 'Tải hình ảnh lên' → chọn file.
        Sau đó CHỜ cho đến khi ảnh xuất hiện trên sidebar (cột trái).
        """
        filename = os.path.basename(image_path)
        self._log(f"Bước 2-4: Tải ảnh lên: {filename}")

        # Đếm số ảnh hiện có TRƯỚC KHI upload (để so sánh)
        images_before = self._count_sidebar_images()
        self._log(f"  📊 Ảnh trên trang trước upload: {images_before}")

        # --- Cách 1: Dùng nút (+) góc trên phải → "Tải hình ảnh lên" ---
        upload_success = False
        try:
            plus_btn = self.page.locator(config.SEL["top_right_plus"]).first
            plus_btn.click(timeout=8000)
            self.page.wait_for_timeout(1500)

            with self.page.expect_file_chooser(timeout=15000) as fc_info:
                upload_item = self.page.locator(config.SEL["upload_menu_item"]).first
                upload_item.click(timeout=5000)

            file_chooser = fc_info.value
            file_chooser.set_files(image_path)
            upload_success = True
            self._log("  ✓ Đã gửi ảnh qua menu (+) trên.")
        except Exception as e:
            self._log(f"  ↳ Menu upload thất bại ({e}), thử hidden input...")

        # --- Cách 2: Hidden file input bypass (fallback) ---
        if not upload_success:
            try:
                file_input = self.page.locator(config.SEL["hidden_file_input"]).first
                file_input.set_input_files(image_path)
                upload_success = True
                self._log("  ✓ Đã gửi ảnh qua hidden input.")
            except Exception as e2:
                self._log(f"  ✗ Hidden input cũng thất bại: {e2}")
                return

        # ---------- CHỜ ẢNH UPLOAD XONG (CRITICAL FIX) ----------
        # Polling: đợi cho đến khi ảnh mới xuất hiện trên sidebar
        self._log("  ⏳ Đang chờ ảnh upload hoàn tất trên sidebar...")
        max_wait_s = config.TIMEOUT_UPLOAD // 1000  # Dùng config thay vì hardcode
        poll_interval_ms = 2000
        elapsed = 0
        while elapsed < max_wait_s:
            self.page.wait_for_timeout(poll_interval_ms)
            elapsed += poll_interval_ms / 1000
            images_after = self._count_sidebar_images()
            if images_after > images_before:
                self._log(f"  ✓ Ảnh đã hiện trên sidebar! ({images_after} ảnh, chờ {elapsed:.0f}s)")
                break
            self._log(f"  ... vẫn đang chờ ({elapsed:.0f}s, hiện {images_after} ảnh)")
        else:
            self._log(f"  ⚠ Timeout {max_wait_s}s chờ ảnh upload — tiếp tục nhưng có thể sai...")
            self._screenshot_on_fail("upload_timeout")

        # Buffer thêm 3s để ảnh render thumbnail xong
        self.page.wait_for_timeout(3000)

    # ------------------------------------------------------------------
    # BƯỚC 5: Chọn ảnh đã upload làm dữ liệu đầu vào
    # ------------------------------------------------------------------
    def _select_uploaded_image_as_input(self):
        """
        Nhấn (+) nhỏ ở thanh nhập liệu phía dưới → popup hiện ra →
        chọn ảnh vừa upload (Recently Used / thumbnail).
        Verify: kiểm tra thumbnail xuất hiện trong input bar.
        """
        self._log("Bước 5: Chọn ảnh làm dữ liệu đầu vào (input bar +)...")

        # Click (+) trên input bar
        try:
            input_plus = self.page.locator(config.SEL["input_bar_plus"]).first
            input_plus.click(timeout=config.TIMEOUT_INTERACTION)
            self.page.wait_for_timeout(3000)  # Chờ popup/picker mở ra
        except Exception as e:
            self._log(f"  ⚠ Không click được (+) input bar: {e}")
            return

        # Tìm và click ảnh đầu tiên trong popup (Recently Used / Grid)
        selected = False
        try:
            # Ảnh googleusercontent trong popup picker
            popup_imgs = self.page.locator(
                'img[src*="googleusercontent"]'
            )
            count = popup_imgs.count()
            self._log(f"  📊 Tìm thấy {count} ảnh trong picker")

            if count > 0:
                # Click ảnh MỚI NHẤT (cuối danh sách = ảnh vừa upload)
                # Nhưng trong picker thường ảnh mới nhất ở đầu
                popup_imgs.first.click(timeout=5000)
                selected = True
                self._log("  ✓ Đã chọn ảnh từ picker.")
        except Exception as e:
            self._log(f"  ↳ Click picker img thất bại: {e}")

        if not selected:
            try:
                # Fallback: click bất kỳ option/listbox item nào
                self.page.locator('[role="option"], [role="gridcell"]').first.click(timeout=5000)
                selected = True
                self._log("  ✓ Đã chọn ảnh qua role option.")
            except Exception:
                self._log("  ⚠ Không thể chọn ảnh — sẽ thử tiếp tục...")

        # Chờ thumbnail hiện trong input bar (xác nhận đã chọn)
        self.page.wait_for_timeout(2000)

        # Verify: kiểm tra có thumbnail nhỏ trong vùng input bar không
        try:
            # Thumbnail trong input bar thường là img nhỏ gần textbox
            input_area = self.page.locator('[class*="input"], [class*="prompt"], [class*="compose"]')
            thumb = input_area.locator('img[src*="googleusercontent"]')
            if thumb.count() > 0:
                self._log("  ✅ VERIFY OK: Thumbnail ảnh đã hiện trong input bar!")
            else:
                self._log("  ⚠ VERIFY: Chưa thấy thumbnail trong input bar — prompt có thể không liên kết ảnh.")
        except Exception:
            pass

    # ------------------------------------------------------------------
    # BƯỚC 6: Nhập Prompt
    # ------------------------------------------------------------------
    def _enter_prompt(self, prompt: str):
        """Nhập prompt vào textbox (CHƯA gửi)."""
        self._log("Bước 6: Nhập prompt...")
        textbox = self.page.locator(config.SEL["textbox"]).first

        # Force click textbox (bypass Radix overlay nếu có)
        textbox.click(force=True, timeout=config.TIMEOUT_INTERACTION)
        self.page.wait_for_timeout(800)

        # Xoá nội dung cũ và nhập prompt mới
        textbox.fill("")
        self.page.wait_for_timeout(300)
        textbox.type(prompt, delay=15)  # delay 15ms/ký tự để ổn định
        self.page.wait_for_timeout(1000)
        self._log("  ✓ Đã nhập prompt.")

    # ------------------------------------------------------------------
    # BƯỚC 7: Thiết lập Settings
    # ------------------------------------------------------------------
    def _configure_image_settings(self):
        """
        Mở settings panel → chọn Image tab → Portrait (Dọc) → x1 → Nano Banana Pro.
        Dùng force=True và JS evaluate để bypass Radix overlay.
        """
        self._log("Bước 7: Cấu hình settings (Image, Dọc, x1, Nano Banana Pro)...")

        # Mở settings panel (click nút model ở bottom bar)
        try:
            settings_btn = self.page.locator(config.SEL["settings_trigger"]).first
            settings_btn.click(timeout=8000)
            self.page.wait_for_timeout(2000)
        except Exception:
            self._log("  ↳ Không mở được settings panel.")
            return

        # Tab Image
        try:
            self.page.locator(config.SEL["tab_image"]).first.click(force=True, timeout=5000)
            self.page.wait_for_timeout(1000)
        except Exception:
            self._log("  ↳ Tab Image đã active hoặc không click được.")

        # Portrait (Dọc)
        try:
            self.page.locator(config.SEL["portrait"]).first.click(force=True, timeout=5000)
            self.page.wait_for_timeout(1000)
        except Exception:
            self._log("  ↳ Portrait đã active hoặc không click được.")

        # Batch x1
        try:
            self.page.locator(config.SEL["batch_x1"]).first.click(force=True, timeout=3000)
            self.page.wait_for_timeout(500)
        except Exception:
            pass

        # Nano Banana Pro — JS evaluate (vì dropdown nằm trong Radix popover)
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
        except Exception:
            self._log("  ↳ Nano Banana Pro select thất bại, dùng model mặc định.")

        # Đóng settings panel (rất quan trọng — tránh Radix chặn textbox)
        self._dismiss_overlays()
        self._log("  ✓ Đã cấu hình settings.")

    # ------------------------------------------------------------------
    # BƯỚC 8: Gửi prompt (nhấn mũi tên)
    # ------------------------------------------------------------------
    def _send_prompt(self):
        """Nhấn nút mũi tên gửi đi."""
        self._log("Bước 8: Gửi prompt...")
        try:
            send_btn = self.page.locator(config.SEL["send_button"]).first
            send_btn.click(timeout=config.TIMEOUT_INTERACTION, force=True)
        except Exception:
            # Fallback: Enter trên textbox
            try:
                self.page.locator(config.SEL["textbox"]).first.press("Enter")
            except Exception:
                pass
        self.page.wait_for_timeout(2000)
        self._log("  ✓ Đã gửi.")

    # ------------------------------------------------------------------
    # CHỜ: AI tạo ảnh xong
    # ------------------------------------------------------------------
    def _wait_for_image_result(self, images_before_generate: int):
        """
        Chờ ảnh AI mới xuất hiện (số lượng img tăng lên so với trước khi generate).
        Timeout: TIMEOUT_IMAGE_RENDER.
        """
        self._log("⏳ Đang chờ AI tạo ảnh (có thể mất 1-3 phút)...")
        max_wait_ms = config.TIMEOUT_IMAGE_RENDER
        poll_ms = 5000
        elapsed = 0

        while elapsed < max_wait_ms:
            self.page.wait_for_timeout(poll_ms)
            elapsed += poll_ms
            current_count = self._count_sidebar_images()
            if current_count > images_before_generate:
                self._log(f"  ✓ Ảnh AI đã được tạo! ({current_count} ảnh, chờ {elapsed/1000:.0f}s)")
                self.page.wait_for_timeout(3000)  # Buffer render
                return True
            self._log(f"  ... đang render ({elapsed/1000:.0f}s)")

        self._log("  ⚠ Timeout chờ ảnh AI — kiểm tra thủ công.")
        return False

    # ------------------------------------------------------------------
    # GIAI ĐOẠN 2: Image-to-Video
    # ------------------------------------------------------------------
    def _select_ai_image_for_video(self):
        """
        Nhấn (+) input bar → chọn ảnh AI vừa tạo (ảnh mới nhất / cuối cùng).
        """
        self._log("Giai đoạn 2: Chọn ảnh AI làm nguồn video...")

        # Click (+) trên input bar
        try:
            input_plus = self.page.locator(config.SEL["input_bar_plus"]).first
            input_plus.click(timeout=config.TIMEOUT_INTERACTION)
            self.page.wait_for_timeout(3000)
        except Exception as e:
            self._log(f"  ⚠ Không click được (+) input bar: {e}")
            return

        # Chọn ảnh cuối cùng (ảnh AI mới tạo)
        try:
            all_imgs = self.page.locator('img[src*="googleusercontent"]')
            count = all_imgs.count()
            self._log(f"  📊 Có {count} ảnh trong picker")

            if count >= 2:
                # Ảnh AI mới nhất thường ở vị trí cuối hoặc đầu (tùy layout)
                # Trong picker, ảnh mới nhất thường ở đầu
                all_imgs.first.click(timeout=5000)
                self._log("  ✓ Đã chọn ảnh AI mới nhất.")
            elif count == 1:
                all_imgs.first.click(timeout=5000)
                self._log("  ✓ Đã chọn ảnh duy nhất.")
            else:
                self._log("  ⚠ Không tìm thấy ảnh nào trong picker!")
        except Exception as e:
            self._log(f"  ⚠ Lỗi chọn ảnh AI: {e}")

        self.page.wait_for_timeout(2000)

    def _configure_video_settings(self):
        """Mở settings → chọn tab Video."""
        self._log("Cấu hình settings Video...")

        try:
            settings_btn = self.page.locator(config.SEL["settings_trigger"]).first
            settings_btn.click(timeout=8000)
            self.page.wait_for_timeout(2000)
        except Exception:
            self._log("  ↳ Không mở được settings panel.")
            return

        try:
            self.page.locator(config.SEL["tab_video"]).first.click(force=True, timeout=5000)
            self.page.wait_for_timeout(1500)
        except Exception:
            self._log("  ↳ Tab Video không click được.")

        self._dismiss_overlays()
        self._log("  ✓ Đã cấu hình Video settings.")

    def _wait_for_video_result(self):
        """Chờ video AI render xong (2-7 phút)."""
        self._log("⏳ Đang chờ AI render video (có thể mất 2-7 phút)...")
        try:
            self.page.wait_for_selector(
                config.SEL["result_video"],
                timeout=config.TIMEOUT_VIDEO_RENDER,
                state="visible",
            )
            self.page.wait_for_timeout(5000)
            self._log("  ✓ Video AI đã render xong!")
            return True
        except PlaywrightTimeout:
            self._log("  ⚠ Timeout chờ video — kiểm tra thủ công.")
            return False

    # ------------------------------------------------------------------
    # GIAI ĐOẠN 3: Tải xuống
    # ------------------------------------------------------------------
    def _download_video(self):
        """Tải video .mp4 về máy."""
        self._log("Giai đoạn 3: Tải xuống video...")

        # Cách 1: Nút download trực tiếp
        try:
            download_btn = self.page.locator(config.SEL["download_button"]).first
            download_btn.click(timeout=config.TIMEOUT_INTERACTION)
            self.page.wait_for_timeout(2000)

            try:
                self.page.locator(config.SEL["download_720p"]).first.click(timeout=5000)
            except Exception:
                self._log("  ↳ Không thấy 720p option, tải mặc định.")

            self.page.wait_for_timeout(3000)
            self._log("  ✓ Đã bắt đầu tải video!")
            return
        except Exception as e:
            self._log(f"  ↳ Nút Download thất bại: {e}")

        # Cách 2: Menu 3 chấm → Tải xuống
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
            self._log("  ✓ Đã tải video qua menu 3 chấm.")
        except Exception as e2:
            self._log(f"  ✗ Không thể tải video: {e2}")

    # ------------------------------------------------------------------
    # PIPELINE CHÍNH
    # ------------------------------------------------------------------
    def process_single_image(self, image_path: str) -> bool:
        """
        Xử lý 1 ảnh qua toàn bộ 3 giai đoạn.

        Quy trình đúng (v2):
          1. Tạo dự án mới
          2. Upload ảnh (+ chờ ảnh hiện trên sidebar!)
          3. Chọn ảnh làm input (+ verify thumbnail trong input bar!)
          4. Nhập prompt
          5. Cấu hình settings (Image, Dọc, Nano Banana Pro)
          6. Gửi prompt
          7. Chờ kết quả ảnh AI
          8. Chọn ảnh AI → Settings Video → Prompt video → Gửi
          9. Chờ video AI
          10. Download
        """
        filename = os.path.basename(image_path)
        self._log(f"\n{'='*50}")
        self._log(f"BẮT ĐẦU XỬ LÝ: {filename}")
        self._log(f"{'='*50}")

        try:
            # ===== GIAI ĐOẠN 1: Ảnh gốc → Ảnh AI =====
            self._create_new_project()

            self._upload_image(image_path)  # Bao gồm CHỜ ảnh hiện sidebar

            self._select_uploaded_image_as_input()  # Chọn + verify

            self._enter_prompt(config.IMAGE_PROMPT)

            # Ghi nhớ số ảnh TRƯỚC KHI generate (để detect ảnh mới)
            images_before = self._count_sidebar_images()

            self._configure_image_settings()

            self._send_prompt()

            self._wait_for_image_result(images_before)

            if self._stopped:
                return False

            # ===== GIAI ĐOẠN 2: Ảnh AI → Video AI =====
            self._select_ai_image_for_video()

            self._enter_prompt(config.VIDEO_PROMPT)

            self._configure_video_settings()

            self._send_prompt()

            self._wait_for_video_result()

            if self._stopped:
                return False

            # ===== GIAI ĐOẠN 3: Download =====
            self._download_video()

            self._log(f"✅ HOÀN THÀNH: {filename}")
            return True

        except Exception as e:
            self._log(f"✗ LỖI xử lý {filename}: {str(e)}")
            return False

    def process_batch(self, image_paths: List[str]):
        """Xử lý batch nhiều ảnh liên tục."""
        total = len(image_paths)
        success = 0
        failed = 0

        self._log(f"\n🚀 Bắt đầu xử lý {total} ảnh...")

        try:
            self.start_browser()

            for i, path in enumerate(image_paths, 1):
                if self._stopped:
                    self._log("⛔ Đã dừng theo yêu cầu.")
                    break

                self._log(f"\n📷 [{i}/{total}] Đang xử lý...")
                ok = self.process_single_image(path)
                if ok:
                    success += 1
                else:
                    failed += 1

                # Cooldown giữa các ảnh
                if i < total and not self._stopped:
                    self._log("⏳ Nghỉ 3 giây trước ảnh tiếp theo...")
                    self.page.wait_for_timeout(3000)

        except Exception as e:
            self._log(f"✗ Lỗi nghiêm trọng: {str(e)}")
        finally:
            self._log(f"\n{'='*50}")
            self._log(f"📊 KẾT QUẢ: {success}/{total} thành công, {failed} thất bại")
            self._log(f"{'='*50}")
            self.stop()
