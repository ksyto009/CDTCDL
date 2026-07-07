# SVG Editor – Bài Tập 3

**Môn:** Chuyên Đề Tổ Chức Dữ Liệu – Kì 2 2025-2026  
**Sinh viên:** Trần Hoàng Hà – 23880224

---

## Yêu cầu hệ thống

- Python 3.10 trở lên (tkinter có sẵn, không cần cài thêm)
- Windows / macOS / Linux

Kiểm tra phiên bản Python:

```bash
python --version
```

---

## Cách chạy chương trình

```bash
python svg_editor.py
```

Không cần cài thêm thư viện nào (chỉ dùng thư viện chuẩn của Python).

---

## Cách sử dụng

### Thanh công cụ (bên trái)

| Icon | Tên | Cách dùng |
|------|-----|-----------|
| ↖ | Chọn | Click vào hình để chọn, kéo để di chuyển |
| / | Đường thẳng | Click-drag để vẽ |
| □ | Hình chữ nhật | Click-drag để vẽ |
| ○ | Hình tròn/Ellipse | Click-drag để vẽ |
| ⬠ | Đa giác | Click từng đỉnh, double-click để hoàn thành |
| T | Văn bản | Click vị trí, nhập text trong hộp thoại |
| 🗑 | Xóa | Xóa đối tượng đang chọn |

### Chỉnh sửa thuộc tính (bảng bên phải)

- **Màu viền** – Click ô màu để mở bảng chọn màu
- **Màu nền** – Click ô màu để chọn màu tô bên trong
- **Không tô màu nền** – Tick vào checkbox để bỏ màu fill (fill="none")
- **Độ dày nét** – Điều chỉnh bằng Spinbox (1–30 px)
- **Độ trong suốt** – Kéo thanh trượt (0.1 – 1.0)

### Thao tác với đối tượng

| Thao tác | Cách thực hiện |
|----------|----------------|
| Chọn | Công cụ ↖ + click vào hình |
| Di chuyển | Chọn hình rồi kéo |
| Chỉnh thuộc tính | Chọn hình → thay đổi bảng bên phải |
| Xóa | Chọn hình → nhấn **Del** hoặc nút 🗑 |
| Hủy vẽ đa giác | Nhấn **Esc** hoặc chuột phải |

### Phím tắt

| Phím | Chức năng |
|------|-----------|
| Ctrl+N | Tạo file mới |
| Ctrl+O | Mở file .svg |
| Ctrl+S | Lưu file .svg |
| Del | Xóa đối tượng đang chọn |
| Esc | Hủy vẽ đa giác |

### Quản lý file

- **Lưu** (Ctrl+S): Xuất toàn bộ bản vẽ ra file `.svg` chuẩn, có thể mở bằng trình duyệt hoặc Inkscape.
- **Mở** (Ctrl+O): Đọc file `.svg` và hiển thị lại trên canvas (hỗ trợ: line, rect, ellipse, circle, polygon, text).

---

## Cấu trúc mã nguồn

```
BT3_Claude/
├── svg_editor.py       # Toàn bộ ứng dụng
└── README.md           # Hướng dẫn này
```

### Các lớp chính trong `svg_editor.py`

| Lớp | Mô tả |
|-----|-------|
| `Shape` | Model lưu thông tin một đối tượng đồ họa (loại, canvas_id, thuộc tính SVG) |
| `SVGEditor` | Lớp chính điều khiển toàn bộ ứng dụng |

### Các nhóm phương thức

- `_build_*` – Xây dựng giao diện (toolbar, canvas, properties panel, menu)
- `_on_*` – Xử lý sự kiện chuột
- `_preview` / `_finalise` – Vẽ hình (rubber-band preview + lưu shape)
- `_poly_*` / `_finish_polygon` – Xử lý vẽ đa giác
- `_save` / `_open` / `_shape_to_el` / `_el_to_shape` – Quản lý file SVG

---

## Ghi chú kỹ thuật

- **Opacity trên canvas**: tkinter Canvas không hỗ trợ độ trong suốt thật sự (alpha). Giá trị `opacity` được lưu và xuất đúng ra file `.svg`, nhưng không hiển thị trực quan trên canvas.
- **SVG tương thích**: File `.svg` xuất ra tuân theo chuẩn SVG 1.1, có thể mở bằng Chrome, Firefox, Edge, Inkscape.
