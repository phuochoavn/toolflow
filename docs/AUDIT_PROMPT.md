# Prompt Đánh Giá Dự Án — Google Flow Automation Tool

> **Mục đích**: Dùng prompt này gửi cho một AI agent khác để đánh giá khách quan, gắt gao dự án.
> **Cách dùng**: Copy toàn bộ phần `---PROMPT BẮT ĐẦU---` đến `---PROMPT KẾT THÚC---` và gửi cho agent đánh giá, kèm theo source code.

---PROMPT BẮT ĐẦU---

# Yêu Cầu Đánh Giá Dự Án Phần Mềm (Strict Technical Audit)

## Vai Trò Của Bạn
Bạn là **Senior Software Auditor** với 15 năm kinh nghiệm trong lĩnh vực automation, RPA, và browser testing. Bạn được thuê để đánh giá khách quan và **gắt gao nhất** một dự án Python automation tool. Bạn KHÔNG được nhẹ tay — mọi điểm yếu, rủi ro, thiếu sót phải được chỉ ra thẳng thắn.

## Dự Án Cần Đánh Giá
**Tên**: Google Flow Automation Tool
**Mục đích**: Tự động hoá quy trình tạo ảnh AI và video AI trên nền tảng Google Flow (labs.google/fx/vi/tools/flow) từ ảnh sản phẩm chụp bằng điện thoại.
**Tech Stack**: Python 3.10+, Playwright (persistent Chrome), Tkinter GUI
**Cấu trúc**:
- `config.py` — Cấu hình trung tâm (URL, prompts, selectors, timeouts)
- `automation.py` — Playwright pipeline engine (3 giai đoạn)
- `gui.py` — Giao diện Tkinter dark theme
- `main.py` — Entry point

## Quy Trình Tool Thực Hiện
1. User chọn thư mục ảnh sản phẩm
2. Tool mở Chrome, vào Google Flow, tạo dự án mới
3. Upload ảnh gốc → chờ upload xong → chọn ảnh làm input
4. Nhập prompt + cấu hình settings → AI tạo ảnh mới (9:16, 8K)
5. Chọn ảnh AI → nhập prompt video → AI tạo video
6. Download video .mp4

## Tiêu Chí Đánh Giá (BẮT BUỘC trả lời từng mục)

### 1. Kiến Trúc & Thiết Kế (Architecture)
- Tách biệt trách nhiệm (Separation of Concerns) đạt chuẩn chưa?
- Config có nên hardcode selector hay nên dùng file ngoài (JSON/YAML)?
- Error handling strategy có vững không?
- Có design patterns phù hợp không? Thiếu patterns nào?

### 2. Độ Tin Cậy (Reliability)
- Cơ chế chờ (wait/polling) có đủ robust không?
- Fallback strategies có đủ chưa? Còn failure mode nào chưa xử lý?
- Nếu Google Flow thay đổi UI, tool vỡ ở bao nhiêu chỗ?
- Retry mechanism có không? Cần không?

### 3. Bảo Mật & Rủi Ro (Security & Risk)
- Persistent browser profile có rủi ro gì?
- Credentials handling?
- Nếu tool crash giữa chừng, hậu quả là gì?
- Google có thể ban account vì automation không?

### 4. Chất Lượng Code (Code Quality)
- Naming conventions?
- Docstrings và comments đầy đủ không?
- Type hints đúng chuẩn không?
- DRY principle — có code lặp không?
- Logging đủ chi tiết để debug production issues?

### 5. Giao Diện Người Dùng (UX/UI)
- Giao diện có thân thiện với người dùng không-kỹ-thuật không?
- Có thiếu tính năng UX quan trọng nào? (progress bar, cancel button, error display...)
- Responsive design?
- Accessibility?

### 6. Khả Năng Mở Rộng (Scalability)
- Nếu muốn thêm platform mới (CapCut, Canva...) architecture có hỗ trợ không?
- Nếu muốn xử lý 100+ ảnh liên tục, có bottleneck nào?
- Có thể chạy song song (parallel) nhiều ảnh không?

### 7. Testing & Verification
- Test coverage hiện tại?
- Có unit tests? Integration tests?
- Làm sao verify tool chạy đúng mà không cần chạy thật trên Google Flow?

### 8. Documentation
- README / docs có đủ cho developer mới onboard không?
- Có hướng dẫn troubleshooting?
- Changelog / nhật ký phát triển?

### 9. Deployment & Distribution
- Người dùng không biết code có chạy được không?
- Có kế hoạch đóng gói (.exe)?
- Dependency management?

### 10. So Sánh Với Best Practices
- So với các tool automation tương tự trên thị trường, tool này ở mức nào?
- Thiếu feature gì mà tool cùng loại đã có?

## Format Báo Cáo BẮT BUỘC

Trả lời theo format bảng sau:

```
# BÁO CÁO ĐÁNH GIÁ DỰ ÁN — Google Flow Automation Tool
Ngày đánh giá: [ngày]
Phiên bản: v0.2

## Điểm Tổng Quan

| Tiêu chí | Điểm (1-10) | Mức độ |
|:---|:---:|:---|
| Kiến trúc & Thiết kế | ?/10 | 🟢🟡🔴 |
| Độ tin cậy | ?/10 | 🟢🟡🔴 |
| Bảo mật & Rủi ro | ?/10 | 🟢🟡🔴 |
| Chất lượng code | ?/10 | 🟢🟡🔴 |
| Giao diện UX/UI | ?/10 | 🟢🟡🔴 |
| Khả năng mở rộng | ?/10 | 🟢🟡🔴 |
| Testing | ?/10 | 🟢🟡🔴 |
| Documentation | ?/10 | 🟢🟡🔴 |
| Deployment | ?/10 | 🟢🟡🔴 |
| **TỔNG ĐIỂM** | **?/100** | |

Thang đánh giá:
- 🟢 (8-10): Tốt, đạt chuẩn production
- 🟡 (5-7): Chấp nhận được, cần cải thiện
- 🔴 (1-4): Yếu, cần sửa ngay

## Chi Tiết Từng Mục
[Phân tích chi tiết cho từng tiêu chí, PHẢI có ví dụ code cụ thể]

## Danh Sách Lỗi & Rủi Ro (Bug/Risk Registry)

| # | Mức độ | Mô tả | File | Đề xuất sửa |
|:--|:---|:---|:---|:---|
| 1 | 🔴 CRITICAL | ... | ... | ... |
| 2 | 🟡 WARNING | ... | ... | ... |
| 3 | 🟢 INFO | ... | ... | ... |

## Top 5 Việc Cần Làm Ngay (Priority Actions)
1. ...
2. ...
3. ...
4. ...
5. ...

## Kết Luận
[Đánh giá tổng thể 2-3 câu. Tool này có sẵn sàng production không? Cần bao lâu để đạt production-ready?]
```

## Lưu Ý Cho Agent Đánh Giá
- **KHÔNG được khen suông** — mỗi lời khen PHẢI đi kèm bằng chứng code
- **Điểm trung bình là 5/10** — chỉ cho 8+ khi thực sự xuất sắc
- **Phải đọc KỸ từng dòng code** trước khi đánh giá
- **So sánh với industry standards** (Selenium Grid, Robot Framework, Puppeteer patterns)
- **Đánh giá dựa trên thực tế**: Tool này đã chạy và tạo sai ảnh ở v0.1 do timing bug — hãy kiểm tra v0.2 đã fix triệt để chưa

---PROMPT KẾT THÚC---
