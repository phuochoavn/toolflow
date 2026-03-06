# Google Flow Automation Tool — Roadmap

## Phase 1: MVP (v0.1) ✅ Hoàn Thành
- [x] Giao diện Tkinter dark theme
- [x] Chọn thư mục ảnh + hiển thị danh sách
- [x] Persistent Chrome profile (bypass đăng nhập)
- [x] Pipeline 3 giai đoạn (Image → Video → Download)
- [x] Xử lý Radix overlay (force click, JS evaluate, neutral click)

## Phase 2: Sửa Lỗi & Ổn Định (v0.2) 🔄 Đang Làm
- [x] Fix timing: Chờ ảnh upload xong mới tiếp tục
- [x] Fix workflow: Upload → Wait → Select → Prompt → Settings → Send
- [x] Verify thumbnail trong input bar trước khi gửi prompt
- [ ] Kiểm tra và cải thiện selector picker khi chọn ảnh
- [ ] Xử lý trường hợp ảnh AI sai (retry mechanism)
- [ ] Thêm nút DỪNG automation giữa chừng

## Phase 3: Nâng Cao (v0.3) 🔮
- [ ] Cho phép tuỳ chỉnh prompt từ GUI
- [ ] Multi-resolution download picker (720p / 1080p)
- [ ] Progress bar (x/N ảnh)
- [ ] Tự động di chuyển file download về thư mục ảnh gốc
- [ ] Export báo cáo kết quả (CSV)

## Phase 4: Mở Rộng (v1.0) 💡
- [ ] Tích hợp CapCut Desktop để ghép video
- [ ] Template prompt cho nhiều loại sản phẩm
- [ ] Đóng gói .exe (PyInstaller) cho người dùng không cài Python
