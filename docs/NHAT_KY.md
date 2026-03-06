# Google Flow Automation Tool — Nhật Ký Phát Triển

---

## 2026-03-06 — v0.2: Fix Workflow Timing

### Vấn đề phát hiện
- **Ảnh AI tạo ra không đúng sản phẩm**: Tool gửi prompt TRƯỚC KHI ảnh gốc upload xong
  → AI không có reference image → tạo ảnh ngẫu nhiên (loa, mắt rắn, rồng...)
- **Root cause**: Không có cơ chế chờ (wait) giữa upload và prompt

### Sửa lỗi
1. **Thêm polling wait sau upload**: Đếm số ảnh `img[src*="googleusercontent"]` trước/sau upload, chờ đến khi số lượng tăng (max 30s)
2. **Verify thumbnail**: Kiểm tra ảnh nhỏ đã hiện trong input bar trước khi nhập prompt
3. **Đúng thứ tự workflow**: Upload → Chờ sidebar → Select input → Nhập prompt → Settings → Gửi
4. **Tăng wait time**: Buffer 3s sau khi ảnh hiện, delay 15ms/ký tự khi type prompt

### File thay đổi
- `automation.py`: Rewrite toàn bộ pipeline logic (v2)

---

## 2026-03-06 — v0.1: Khởi tạo dự án

### Tạo mới
- `config.py`: URL, prompts, timeouts, selectors (verified March 2026)
- `automation.py`: Class GoogleFlowAutomation — 3-phase pipeline
- `gui.py`: Tkinter dark theme (720×650), folder select, image list, log area
- `main.py`: Entry point
- `requirements.txt`: playwright
- `docs/`: Thư mục tài liệu dự án

### Nguồn kiến thức
- Knowledge Item: "Creative AI Automation Suite" (15+ artifacts)
- Selectors verified: March 5, 2026 trên labs.google/fx/vi/tools/flow
