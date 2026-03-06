# Google Flow Automation Tool — Thông Tin Dự Án

## Mô Tả
Tool tự động hoá quy trình tạo ảnh và video AI trên nền tảng [Google Flow](https://labs.google/fx/vi/tools/flow).
Biến ảnh chụp sản phẩm bằng điện thoại thành video marketing chuyên nghiệp qua 3 giai đoạn tự động.

## Công Nghệ
| Thành phần | Công nghệ |
|:---|:---|
| Ngôn ngữ | Python 3.10+ |
| Tự động hoá trình duyệt | Playwright (persistent Chrome profile) |
| Giao diện | Tkinter (Dark Theme) |
| Đa luồng | threading.Thread + root.after() |

## Cấu Trúc Thư Mục
```
D:\ToolFlow\
├── main.py              # Entry point
├── gui.py               # Giao diện Tkinter
├── automation.py        # Playwright pipeline engine
├── config.py            # Prompts, selectors, timeouts
├── requirements.txt     # Dependencies (playwright)
├── browser_data/        # Persistent Chrome profile (auto-created)
├── Images/              # Thư mục ảnh người dùng
└── docs/                # Tài liệu dự án
    ├── THONG_TIN_DU_AN.md
    ├── ROADMAP.md
    └── NHAT_KY.md
```

## Quy Trình 3 Giai Đoạn

### Giai đoạn 1: Ảnh gốc → Ảnh AI (Nano Banana Pro)
1. Tạo dự án mới trên Google Flow
2. Upload ảnh gốc (nút + góc trên phải → "Tải hình ảnh lên")
3. **Chờ** ảnh hiện trên sidebar
4. Chọn ảnh làm input (+) ở thanh nhập liệu
5. Nhập prompt (8K, photorealistic, 9:16)
6. Cấu hình: Image / Dọc / x1 / Nano Banana Pro
7. Gửi → Chờ AI render

### Giai đoạn 2: Ảnh AI → Video AI (Veo 3.1)
1. Chọn ảnh AI vừa tạo làm input
2. Nhập prompt video (camera pan, product silhouette)
3. Chuyển tab Video
4. Gửi → Chờ render (2-7 phút)

### Giai đoạn 3: Tải xuống
1. Click download / menu 3 chấm → Tải xuống
2. Chọn 720p → .mp4

## Lưu Ý
- Lần đầu chạy cần **đăng nhập Google thủ công** — persistent profile sẽ lưu session
- Không tắt Chrome khi tool đang chạy
- Ảnh hỗ trợ: .jpg, .jpeg, .png, .webp, .bmp
