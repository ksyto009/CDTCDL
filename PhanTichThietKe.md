# TÀI LIỆU PHÂN TÍCH & THIẾT KẾ
## Ứng dụng SVG Editor – Bài Tập 3

**Môn:** Chuyên Đề Tổ Chức Dữ Liệu – Kì 2 2025-2026  
**Sinh viên:** Trần Hoàng Hà – 23880224

---

## 1. Phân tích yêu cầu

### 1.1 Mô tả bài toán

Xây dựng ứng dụng GUI cho phép người dùng vẽ và chỉnh sửa các hình đồ họa vector, sau đó xuất/nhập kết quả dưới định dạng file `.svg` chuẩn.

### 1.2 User Stories

| ID | Vai trò | Yêu cầu | Tiêu chí chấp nhận |
|----|---------|---------|-------------------|
| US-01 | Người dùng | Vẽ đường thẳng bằng cách click-drag | Xuất hiện đường thẳng từ điểm bắt đầu đến điểm kết thúc |
| US-02 | Người dùng | Vẽ hình chữ nhật bằng cách click-drag | Xuất hiện hình chữ nhật với kích thước tương ứng |
| US-03 | Người dùng | Vẽ hình tròn/ellipse bằng cách click-drag | Xuất hiện ellipse nội tiếp trong vùng kéo |
| US-04 | Người dùng | Vẽ đa giác bằng cách click từng đỉnh | Click từng đỉnh, double-click để hoàn thành; cần ≥ 3 đỉnh |
| US-05 | Người dùng | Thêm văn bản vào bản vẽ | Click vị trí, nhập text trong hộp thoại |
| US-06 | Người dùng | Chọn và di chuyển đối tượng | Click chọn, kéo để di chuyển |
| US-07 | Người dùng | Kéo chọn nhiều đối tượng cùng lúc | Kéo vùng chọn, tất cả hình trong vùng được chọn |
| US-08 | Người dùng | Thay đổi kích thước đối tượng | Kéo các điểm điều khiển (handle) ở góc/đầu mút |
| US-09 | Người dùng | Chỉnh sửa màu viền, màu nền | Chọn đối tượng → thay đổi màu trong bảng thuộc tính |
| US-10 | Người dùng | Chỉnh sửa độ dày nét và độ trong suốt | Spinbox và thanh trượt ở bảng thuộc tính |
| US-11 | Người dùng | Xóa đối tượng đang chọn | Nhấn Del hoặc nút 🗑 |
| US-12 | Người dùng | Hoàn tác / làm lại thao tác | Ctrl+Z (Undo), Ctrl+Y (Redo) |
| US-13 | Người dùng | Thay đổi thứ tự z-order | PgUp (Bring to Front), PgDn (Send to Back) |
| US-14 | Người dùng | Chỉnh sửa nội dung văn bản | Double-click vào text để sửa |
| US-15 | Người dùng | Lưu bản vẽ ra file .svg | Ctrl+S, xuất file SVG tương thích chuẩn SVG 1.1 |
| US-16 | Người dùng | Mở file .svg có sẵn | Ctrl+O, hiển thị lại đúng các hình đã lưu |

### 1.3 Use Case Diagram (dạng văn bản)

```
Actor: Người dùng
         │
         ├─── Quản lý file ──────┬─── Tạo mới (Ctrl+N)
         │                       ├─── Lưu SVG (Ctrl+S)
         │                       └─── Mở SVG (Ctrl+O)
         │
         ├─── Vẽ hình ───────────┬─── Vẽ đường thẳng
         │                       ├─── Vẽ chữ nhật
         │                       ├─── Vẽ ellipse
         │                       ├─── Vẽ đa giác
         │                       └─── Thêm văn bản
         │
         ├─── Chỉnh sửa ─────────┬─── Chọn đối tượng (click)
         │                       ├─── Chọn nhiều (rubber band)
         │                       ├─── Di chuyển
         │                       ├─── Thay đổi kích thước
         │                       ├─── Sửa nội dung text
         │                       ├─── Xóa đối tượng
         │                       ├─── Undo / Redo
         │                       └─── Bring to Front / Send to Back
         │
         └─── Thuộc tính SVG ────┬─── Đổi màu viền
                                 ├─── Đổi màu nền
                                 ├─── Đổi độ dày nét
                                 └─── Đổi độ trong suốt
```

---

## 2. Thiết kế hệ thống

### 2.1 Kiến trúc tổng thể

Ứng dụng được tổ chức theo mô hình **MVC đơn giản**:

```
┌─────────────────────────────────────────────────────────┐
│                      SVGEditor (Controller + View)      │
│                                                         │
│  ┌──────────────┐   ┌──────────────┐   ┌─────────────┐  │
│  │   Toolbar    │   │   Canvas     │   │  Properties │  │
│  │  (View)      │   │  (View)      │   │   Panel     │  │
│  └──────┬───────┘   └──────┬───────┘   └──────┬──────┘  │
│         │                  │                   │        │
│         └──────────────────┴───────────────────┘        │
│                            │                            │
│                     Event Handler                       │
│              (_on_click, _on_drag, _on_release)         │
│                            │                            │
│                     ┌──────▼──────┐                     │
│                     │  shapes[]   │  ← Model            │
│                     │  list[Shape]│                     │
│                     └─────────────┘                     │
└─────────────────────────────────────────────────────────┘
```

### 2.2 Sơ đồ lớp (Class Diagram)

```
┌─────────────────────────────────┐
│            Shape                │
├─────────────────────────────────┤
│ + shape_type : str              │
│ + canvas_id  : int              │
│ + handle_ids : list[int]        │
│ + stroke     : str              │
│ + fill       : str              │
│ + stroke_width : int            │
│ + opacity    : float            │
│ + x1, y1, x2, y2 : float        │
│ + points     : list[tuple]      │
│ + text       : str              │
│ + font_size  : int              │
└─────────────────────────────────┘
             uses ▲
                  │  1..*
┌─────────────────────────────────────────────────────────┐
│                       SVGEditor                         │
├─────────────────────────────────────────────────────────┤
│ – shapes         : list[Shape]                          │
│ – selected       : Shape | None                         │
│ – selected_shapes: list[Shape]   ← multi-select         │
│ – _undo_stack    : list[list]                           │
│ – _redo_stack    : list[list]                           │
│ – _rb_active     : bool          ← rubber band          │
│ – _multisel_id   : int | None                           │
├─────────────────────────────────────────────────────────┤
│ Xây dựng UI:                                            │
│   _build_ui(), _build_toolbar(), _build_canvas()        │
│   _build_properties(), _build_menu()                    │
│                                                         │
│ Xử lý sự kiện chuột:                                    │
│   _on_click(), _on_drag(), _on_release()                │
│   _on_dbl_click()                                       │
│                                                         │
│ Vẽ hình:                                                │
│   _preview(), _finalise()                               │
│   _poly_add(), _finish_polygon(), _cancel_polygon()     │
│   _place_text(), _edit_text()                           │
│                                                         │
│ Rubber band / multi-select:                             │
│   _update_rubber_band(), _finish_rubber_band()          │
│   _draw_multi_bbox(), _clear_multi_bbox()               │
│                                                         │
│ Chọn & di chuyển:                                       │
│   _try_select(), _move_selected(), _do_resize()         │
│   _draw_handles(), _clear_handles()                     │
│   _deselect(), _find_handle_at()                        │
│                                                         │
│ Undo/Redo:                                              │
│   _snapshot(), _push_undo(), _restore()                 │
│   _undo(), _redo(), _recreate_from_dict()               │
│                                                         │
│ Z-order:                                                │
│   _z_bring_front(), _z_send_back()                      │
│                                                         │
│ Thuộc tính SVG:                                         │
│   _pick_color(), _on_fill_none(), _on_props_changed()   │
│   _apply_vis_colors(), _blend()                         │
│                                                         │
│ File I/O:                                               │
│   _save(), _open(), _new()                              │
│   _shape_to_el(), _el_to_shape(), _parse_style()        │
└─────────────────────────────────────────────────────────┘
```

### 2.3 Sơ đồ trạng thái – Công cụ Select

```
     [Khởi động]
          │
          ▼
    ┌─────────────┐   click vào handle    ┌───────────────┐
    │  Không chọn │──────────────────────▶│  Resize mode  │
    │             │◀─────────────────────┤  (kéo handle) │
    │             │   release             └───────────────┘
    │             │
    │             │   click vào hình      ┌───────────────┐
    │             │──────────────────────▶│  Đã chọn 1    │
    │             │◀─────────────────────┤  hình         │
    │             │   click vùng trống    └───────┬───────┘
    │             │                               │ kéo hình
    │             │   kéo vùng trống      ┌───────▼───────┐
    │             │──────────────────────▶│  Move mode    │
    │             │◀─────────────────────┤  (di chuyển)  │
    │             │   release             └───────────────┘
    │             │
    │             │   kéo vùng trống      ┌───────────────┐
    │             │──────────────────────▶│  Rubber band  │
    │             │                       │  (kéo chọn)   │
    │             │◀─────────────────────┤               │
    │             │   release             └───────┬───────┘
    └─────────────┘                               │ tìm hình
                                                  ▼
                                         ┌───────────────┐
                                         │  Đã chọn N    │
                                         │  hình         │
                                         └───────────────┘
```

### 2.4 Sơ đồ luồng – Lưu file SVG

```
[_save()]
    │
    ▼
Mở hộp thoại chọn đường dẫn
    │
    ├── Huỷ → Kết thúc
    │
    ▼
Tạo phần tử <svg> gốc
    │
    ▼
Duyệt qua self.shapes[]
    │
    ├── shape_type == "line"    → <line x1 y1 x2 y2 style=.../>
    ├── shape_type == "rect"    → <rect x y width height style=.../>
    ├── shape_type == "ellipse" → <ellipse cx cy rx ry style=.../>
    ├── shape_type == "polygon" → <polygon points=... style=.../>
    └── shape_type == "text"    → <text x y font-size ...>nội dung</text>
    │
    ▼
Ghi file UTF-8 với XML header
    │
    ▼
Hiển thị thông báo thành công
```

### 2.5 Cơ chế Undo/Redo

Ứng dụng sử dụng **snapshot-based undo** (chụp nhanh toàn bộ trạng thái):

```
Trước khi thực hiện thao tác A:
  _push_undo() → chụp self.shapes → thêm vào _undo_stack
                                    xóa _redo_stack

Khi Undo (Ctrl+Z):
  _redo_stack ← chụp hiện tại
  _restore(_undo_stack.pop())

Khi Redo (Ctrl+Y):
  _undo_stack ← chụp hiện tại
  _restore(_redo_stack.pop())

Tối ưu:
  - Lazy push: undo chỉ được push khi chuột thực sự di chuyển
    (tránh push khi chỉ click mà không kéo)
  - Dedup: bỏ qua nếu snapshot mới == snapshot cuối stack
  - Giới hạn: tối đa 40 bước undo
```

### 2.6 Cơ chế mô phỏng Opacity

tkinter Canvas không hỗ trợ alpha channel. Giải pháp sử dụng **color blending**:

```
_blend(color, opacity):
    R_display = R_color × opacity + 255 × (1 − opacity)
    G_display = G_color × opacity + 255 × (1 − opacity)
    B_display = B_color × opacity + 255 × (1 − opacity)

→ Áp dụng R_display, G_display, B_display khi vẽ lên canvas
→ Giá trị opacity gốc vẫn được lưu vào Shape và xuất ra SVG
```

---

## 3. Thiết kế giao diện

### 3.1 Bố cục tổng thể

```
┌────────────────────────────────────────────────────────────────┐
│  Menu: File | Chỉnh sửa | Trợ giúp                             │
├───────────┬───────────────────────────────────────┬────────────┤
│           │                                       │            │
│  Toolbar  │           Canvas (960×640)            │  Thuộc     │
│  (72px)   │           Vùng vẽ chính               │  tính      │
│           │           Màu nền: trắng              │  (230px)   │
│  ↖ Chọn  │           Viền ngoài: #999            │            │
│  / Line   │                                       │  Màu viền  │
│  □ Rect   │                                       │  Màu nền   │
│  ○ Oval   │                                       │  Không tô  │
│  ⬠ Poly  │                                       │  Độ dày    │
│  T Text   │                                       │  Opacity   │
│  ─────    │                                       │  ─────     │
│  🗑 Xóa  │                                       │  Thông tin │
│           │                                       │  đối tượng │
├───────────┴───────────────────────────────────────┴────────────┤
│  Thanh trạng thái (status bar)                                 │
└────────────────────────────────────────────────────────────────┘
```

### 3.2 Toolbar

| Nút | Icon | Phím tắt | Chức năng |
|-----|------|----------|-----------|
| Select | ↖ | – | Chọn, di chuyển, resize, rubber band |
| Line | / | – | Vẽ đường thẳng |
| Rectangle | □ | – | Vẽ hình chữ nhật |
| Ellipse | ○ | – | Vẽ hình tròn/ellipse |
| Polygon | ⬠ | – | Vẽ đa giác |
| Text | T | – | Thêm văn bản |
| Delete | 🗑 | Del | Xóa đối tượng |

### 3.3 Bảng thuộc tính (Properties Panel)

- **Màu viền**: Ô màu (click → color picker) + nhãn hex
- **Màu nền**: Ô màu (click → color picker) + nhãn hex
- **Checkbox "Không tô màu nền"**: Bật/tắt fill="none"
- **Spinbox độ dày nét**: 1–30 px
- **Scale độ trong suốt**: 0.1–1.0 (bước 0.05)
- **Thông tin đối tượng**: Loại, vị trí, kích thước (chỉ đọc)

### 3.4 Trạng thái hiển thị khi chọn

| Loại hình | Hiển thị khi chọn |
|-----------|------------------|
| Đường thẳng | 2 ô vuông xanh ở 2 đầu (resize được) |
| Chữ nhật / Ellipse | 4 ô vuông xanh ở 4 góc (resize được) |
| Đa giác | Ô vuông xanh tại mỗi đỉnh (resize được) |
| Văn bản | Hình chữ nhật đứt nét xanh bao quanh (chỉ di chuyển) |
| Nhiều hình (rubber band) | Hình chữ nhật đứt nét xanh bao quanh tất cả |

---

## 4. Cấu trúc dữ liệu

### 4.1 Class Shape – Lưu trữ 1 đối tượng đồ họa

```
Shape {
    shape_type  : "line" | "rect" | "ellipse" | "polygon" | "text"
    canvas_id   : int          ← ID item trên tkinter Canvas
    handle_ids  : list[int]    ← ID các ô điều khiển resize

    # Thuộc tính SVG
    stroke      : str          ← "#rrggbb"
    fill        : str          ← "#rrggbb" hoặc "none"
    stroke_width: int          ← 1..30 px
    opacity     : float        ← 0.1..1.0

    # Toạ độ (tuỳ loại hình)
    x1, y1, x2, y2 : float    ← dùng cho line/rect/ellipse/text
    points      : list[tuple]  ← dùng cho polygon [(x,y), ...]

    # Văn bản
    text        : str
    font_size   : int
}
```

### 4.2 Snapshot (Undo stack entry) – Bản chụp trạng thái

```
snapshot = [
    {
        "type": str,
        "stroke": str, "fill": str,
        "stroke_width": int, "opacity": float,
        "x1": float, "y1": float, "x2": float, "y2": float,
        "points": list[tuple],
        "text": str, "font_size": int
    },
    ...  ← một dict cho mỗi Shape trong self.shapes
]
```

---

## 5. Định dạng file SVG xuất ra

Ví dụ file `.svg` được xuất:

```xml
<?xml version="1.0" encoding="utf-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     width="960" height="640" viewBox="0 0 960 640">
  <line x1="50" y1="50" x2="200" y2="150"
        style="stroke:#ff0000;stroke-width:2;opacity:1.00"/>
  <rect x="100" y="100" width="200" height="120"
        style="stroke:#000000;fill:#3399ff;stroke-width:2;opacity:1.00"/>
  <ellipse cx="400" cy="300" rx="80" ry="50"
           style="stroke:#000000;fill:none;stroke-width:2;opacity:0.70"/>
  <polygon points="300,200 400,100 500,200 450,300 350,300"
           style="stroke:#000000;fill:#ffcc00;stroke-width:2;opacity:1.00"/>
  <text x="50" y="64" font-size="14" font-family="Arial"
        style="fill:#000000;opacity:1.00">Hello SVG</text>
</svg>
```

---

*Ngày: 09/05/2026*  
*Sinh viên: Trần Hoàng Hà – 23880224*
