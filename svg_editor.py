"""
SVG Editor - Bai Tap 3
Mon: Chuyen De To Chuc Du Lieu - Ki 2 2025-2026
Sinh vien: Tran Hoang Ha - 23880224
"""

import tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox, simpledialog
import xml.etree.ElementTree as ET


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

class Shape:
    def __init__(self, shape_type, canvas_id, **kw):
        self.shape_type  = shape_type
        self.canvas_id   = canvas_id
        self.handle_ids: list[int] = []

        self.stroke       = kw.get("stroke",       "#000000")
        self.fill         = kw.get("fill",         "none")
        self.stroke_width = kw.get("stroke_width", 2)
        self.opacity      = kw.get("opacity",      1.0)

        self.x1     = kw.get("x1",     0.0)
        self.y1     = kw.get("y1",     0.0)
        self.x2     = kw.get("x2",     0.0)
        self.y2     = kw.get("y2",     0.0)
        self.points = kw.get("points", [])
        self.text      = kw.get("text",      "")
        self.font_size = kw.get("font_size", 14)


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

class SVGEditor:

    CANVAS_W = 960
    CANVAS_H = 640
    MAX_UNDO  = 40

    TOOLS = [
        ("select",  "↖",  "Chon"),
        ("line",    "/",  "Duong thang"),
        ("rect",    "□",  "Hinh chu nhat"),
        ("ellipse", "○",  "Hinh tron / Ellipse"),
        ("polygon", "⬠",  "Da giac"),
        ("text",    "T",  "Van ban"),
    ]

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("SVG Editor  –  BT3  |  Tran Hoang Ha  23880224")
        self.root.geometry("1280x720")
        self.root.minsize(900, 600)

        self.shapes: list[Shape] = []
        self.selected: Shape | None = None
        self.selected_shapes: list[Shape] = []   # multi-select list
        self.is_drawing          = False
        self.start_x             = 0.0
        self.start_y             = 0.0
        self.temp_id             = None
        self.poly_pts: list      = []
        self.poly_tmp_ids: list  = []
        self.drag_prev           = None
        self.resize_handle_idx   = None
        self._drag_undo_pending  = False

        # Rubber band selection state
        self._rb_active = False
        self._rb_id: int | None = None
        self._rb_x0 = 0.0
        self._rb_y0 = 0.0

        # Multi-select bounding box canvas item
        self._multisel_id: int | None = None

        # Undo / redo stacks (each entry = list of shape-dicts)
        self._undo_stack: list[list] = []
        self._redo_stack: list[list] = []

        self.stroke_color = "#000000"
        self.fill_color   = "#3399ff"
        self.stroke_width = 2
        self.opacity      = 1.0

        self._build_ui()
        self._build_menu()
        self._bind_events()
        self._select_tool("select")

    # ================================================================
    # Opacity helper
    # ================================================================

    def _blend(self, color: str, opacity: float) -> str:
        if opacity >= 1.0 or not color or color == "none":
            return color
        if color.startswith("#") and len(color) == 7:
            try:
                r = int(color[1:3], 16)
                g = int(color[3:5], 16)
                b = int(color[5:7], 16)
            except ValueError:
                return color
        else:
            try:
                rgb = self.root.winfo_rgb(color)
                r, g, b = rgb[0] >> 8, rgb[1] >> 8, rgb[2] >> 8
            except Exception:
                return color
        r = int(r * opacity + 255 * (1 - opacity))
        g = int(g * opacity + 255 * (1 - opacity))
        b = int(b * opacity + 255 * (1 - opacity))
        return f"#{r:02x}{g:02x}{b:02x}"

    def _vis_stroke(self, s: Shape) -> str:
        return self._blend(s.stroke, s.opacity)

    def _vis_fill(self, s: Shape) -> str:
        return "" if s.fill == "none" else self._blend(s.fill, s.opacity)

    # ================================================================
    # Undo / Redo
    # ================================================================

    def _snapshot(self) -> list:
        """Serialise shapes list to plain dicts (no canvas references)."""
        return [dict(
            type=s.shape_type,
            stroke=s.stroke, fill=s.fill,
            stroke_width=s.stroke_width, opacity=s.opacity,
            x1=s.x1, y1=s.y1, x2=s.x2, y2=s.y2,
            points=list(s.points),
            text=s.text, font_size=s.font_size,
        ) for s in self.shapes]

    def _push_undo(self):
        snap = self._snapshot()
        if self._undo_stack and self._undo_stack[-1] == snap:
            return
        self._undo_stack.append(snap)
        if len(self._undo_stack) > self.MAX_UNDO:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def _restore(self, snap: list):
        self._deselect()
        self.canvas.delete("all")
        self._border_id = self.canvas.create_rectangle(
            1, 1, self.CANVAS_W-1, self.CANVAS_H-1,
            outline="#999", width=1, tags="border")
        self.shapes.clear()
        for d in snap:
            self._recreate_from_dict(d)

    def _recreate_from_dict(self, d: dict):
        t  = d["type"]
        sc = d["stroke"]; fc = d["fill"]
        sw = d["stroke_width"]; op = d["opacity"]
        sv = self._blend(sc, op)
        fv = "" if fc == "none" else self._blend(fc, op)

        if t == "line":
            cid = self.canvas.create_line(
                d["x1"], d["y1"], d["x2"], d["y2"], fill=sv, width=sw)
            s = Shape("line", cid, stroke=sc, fill=fc, stroke_width=sw, opacity=op,
                      x1=d["x1"], y1=d["y1"], x2=d["x2"], y2=d["y2"])
        elif t == "rect":
            cid = self.canvas.create_rectangle(
                d["x1"], d["y1"], d["x2"], d["y2"], outline=sv, fill=fv, width=sw)
            s = Shape("rect", cid, stroke=sc, fill=fc, stroke_width=sw, opacity=op,
                      x1=d["x1"], y1=d["y1"], x2=d["x2"], y2=d["y2"])
        elif t == "ellipse":
            cid = self.canvas.create_oval(
                d["x1"], d["y1"], d["x2"], d["y2"], outline=sv, fill=fv, width=sw)
            s = Shape("ellipse", cid, stroke=sc, fill=fc, stroke_width=sw, opacity=op,
                      x1=d["x1"], y1=d["y1"], x2=d["x2"], y2=d["y2"])
        elif t == "polygon":
            flat = [c for p in d["points"] for c in p]
            cid = self.canvas.create_polygon(*flat, outline=sv, fill=fv, width=sw)
            s = Shape("polygon", cid, stroke=sc, fill=fc, stroke_width=sw, opacity=op,
                      points=list(d["points"]))
        elif t == "text":
            col = self._blend(sc, op)
            cid = self.canvas.create_text(
                d["x1"], d["y1"], text=d["text"], fill=col,
                font=("Arial", d["font_size"]), anchor="nw")
            s = Shape("text", cid, stroke=sc, fill=fc, stroke_width=sw, opacity=op,
                      x1=d["x1"], y1=d["y1"], text=d["text"], font_size=d["font_size"])
        else:
            return
        self.shapes.append(s)

    def _undo(self):
        if not self._undo_stack:
            self.status_var.set("Khong con gi de undo")
            return
        self._redo_stack.append(self._snapshot())
        self._restore(self._undo_stack.pop())
        self.status_var.set(f"Undo  (con {len(self._undo_stack)} buoc)")

    def _redo(self):
        if not self._redo_stack:
            self.status_var.set("Khong con gi de redo")
            return
        self._undo_stack.append(self._snapshot())
        self._restore(self._redo_stack.pop())
        self.status_var.set(f"Redo  (con {len(self._redo_stack)} buoc)")

    # ================================================================
    # Z-order: Bring to Front / Send to Back
    # ================================================================

    def _z_bring_front(self):
        targets = self.selected_shapes if self.selected_shapes else (
            [self.selected] if self.selected else [])
        if not targets:
            return
        self._push_undo()
        for s in targets:
            self.canvas.tag_raise(s.canvas_id)
            for hid in s.handle_ids:
                self.canvas.tag_raise(hid)
            self.shapes.remove(s)
            self.shapes.append(s)
        if self._multisel_id:
            self.canvas.tag_raise(self._multisel_id)
        self.status_var.set("Len truoc (Bring to Front)")

    def _z_send_back(self):
        targets = self.selected_shapes if self.selected_shapes else (
            [self.selected] if self.selected else [])
        if not targets:
            return
        self._push_undo()
        for s in targets:
            self.canvas.tag_lower(s.canvas_id)
            self.canvas.tag_raise(s.canvas_id, self._border_id)
            for hid in s.handle_ids:
                self.canvas.tag_raise(hid)
            self.shapes.remove(s)
            self.shapes.insert(0, s)
        self.status_var.set("Xuong sau (Send to Back)")

    # ================================================================
    # UI construction
    # ================================================================

    def _build_ui(self):
        main = tk.Frame(self.root)
        main.pack(fill=tk.BOTH, expand=True)
        self._build_toolbar(main)
        self._build_canvas(main)
        self._build_properties(main)
        self.status_var = tk.StringVar(value="San sang")
        tk.Label(self.root, textvariable=self.status_var,
                 anchor="w", relief=tk.SUNKEN, bd=1,
                 font=("Arial", 9)).pack(side=tk.BOTTOM, fill=tk.X, padx=2)

    def _build_toolbar(self, parent):
        frame = tk.Frame(parent, bg="#dde3ec", width=72, relief=tk.GROOVE, bd=2)
        frame.pack(side=tk.LEFT, fill=tk.Y)
        frame.pack_propagate(False)
        tk.Label(frame, text="Cong cu", bg="#dde3ec",
                 font=("Arial", 8, "bold")).pack(pady=(8, 4))
        self._tool_btns: dict[str, tk.Button] = {}
        for name, icon, tip in self.TOOLS:
            b = tk.Button(frame, text=icon, font=("Arial", 18),
                          width=2, relief=tk.FLAT, bg="#dde3ec",
                          activebackground="#b0c8e8",
                          command=lambda n=name: self._select_tool(n))
            b.pack(pady=2)
            b.bind("<Enter>", lambda e, t=tip: self.status_var.set(t))
            b.bind("<Leave>", lambda e: self.status_var.set("San sang"))
            self._tool_btns[name] = b
        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=6, padx=4)
        tk.Button(frame, text="🗑", font=("Arial", 18), width=2,
                  bg="#dde3ec", relief=tk.FLAT, activebackground="#f0a0a0",
                  command=self._delete_selected).pack(pady=2)

    def _build_canvas(self, parent):
        wrap = tk.Frame(parent, bg="#888")
        wrap.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=2, pady=2)
        hbar = tk.Scrollbar(wrap, orient=tk.HORIZONTAL)
        hbar.pack(side=tk.BOTTOM, fill=tk.X)
        vbar = tk.Scrollbar(wrap, orient=tk.VERTICAL)
        vbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas = tk.Canvas(wrap, bg="white",
                                scrollregion=(0, 0, self.CANVAS_W, self.CANVAS_H),
                                xscrollcommand=hbar.set, yscrollcommand=vbar.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        hbar.config(command=self.canvas.xview)
        vbar.config(command=self.canvas.yview)
        self._border_id = self.canvas.create_rectangle(
            1, 1, self.CANVAS_W-1, self.CANVAS_H-1,
            outline="#999", width=1, tags="border")

    def _build_properties(self, parent):
        frame = tk.Frame(parent, bg="#f0f2f5", width=230, relief=tk.GROOVE, bd=2)
        frame.pack(side=tk.RIGHT, fill=tk.Y)
        frame.pack_propagate(False)
        tk.Label(frame, text="Thuoc tinh", bg="#f0f2f5",
                 font=("Arial", 10, "bold")).pack(pady=(10, 6))

        self._mk_row(frame, "Mau vien:")
        row = tk.Frame(frame, bg="#f0f2f5"); row.pack(fill=tk.X, padx=10, pady=2)
        self.stroke_btn = tk.Button(row, bg=self.stroke_color, width=4,
                                    relief=tk.RAISED, command=lambda: self._pick_color("stroke"))
        self.stroke_btn.pack(side=tk.LEFT)
        self.stroke_lbl = tk.Label(row, text=self.stroke_color,
                                   bg="#f0f2f5", font=("Courier", 9))
        self.stroke_lbl.pack(side=tk.LEFT, padx=4)

        self._mk_row(frame, "Mau nen:")
        row = tk.Frame(frame, bg="#f0f2f5"); row.pack(fill=tk.X, padx=10, pady=2)
        self.fill_btn = tk.Button(row, bg=self.fill_color, width=4,
                                  relief=tk.RAISED, command=lambda: self._pick_color("fill"))
        self.fill_btn.pack(side=tk.LEFT)
        self.fill_lbl = tk.Label(row, text=self.fill_color,
                                 bg="#f0f2f5", font=("Courier", 9))
        self.fill_lbl.pack(side=tk.LEFT, padx=4)

        self.fill_none_var = tk.BooleanVar(value=False)
        tk.Checkbutton(frame, text="Khong to mau nen (none)",
                       bg="#f0f2f5", variable=self.fill_none_var,
                       command=self._on_fill_none).pack(anchor="w", padx=10)

        self._mk_row(frame, "Do day net:")
        row = tk.Frame(frame, bg="#f0f2f5"); row.pack(fill=tk.X, padx=10, pady=2)
        self.sw_var = tk.IntVar(value=self.stroke_width)
        tk.Spinbox(row, from_=1, to=30, width=5, textvariable=self.sw_var,
                   command=self._on_props_changed).pack(side=tk.LEFT)
        tk.Label(row, text="px", bg="#f0f2f5").pack(side=tk.LEFT, padx=2)

        self._mk_row(frame, "Do trong suot:")
        self.opacity_var = tk.DoubleVar(value=self.opacity)
        tk.Scale(frame, from_=0.1, to=1.0, resolution=0.05,
                 orient=tk.HORIZONTAL, variable=self.opacity_var,
                 bg="#f0f2f5", highlightthickness=0, length=200,
                 command=self._on_props_changed).pack(padx=8)

        ttk.Separator(frame).pack(fill=tk.X, pady=8)
        tk.Label(frame, text="Thong tin doi tuong", bg="#f0f2f5",
                 font=("Arial", 9, "bold")).pack()
        self.info_var = tk.StringVar(value="Chua chon doi tuong")
        tk.Label(frame, textvariable=self.info_var, bg="#f0f2f5",
                 wraplength=210, justify=tk.LEFT, font=("Arial", 8),
                 anchor="nw").pack(padx=8, pady=4, fill=tk.X)

    def _mk_row(self, parent, label):
        tk.Label(parent, text=label, bg="#f0f2f5", anchor="w",
                 font=("Arial", 9, "bold")).pack(fill=tk.X, padx=10, pady=(6, 0))

    # ================================================================
    # Menu
    # ================================================================

    def _build_menu(self):
        mb = tk.Menu(self.root)

        fm = tk.Menu(mb, tearoff=0)
        fm.add_command(label="Moi    Ctrl+N", command=self._new)
        fm.add_command(label="Mo...  Ctrl+O", command=self._open)
        fm.add_command(label="Luu... Ctrl+S", command=self._save)
        fm.add_separator()
        fm.add_command(label="Thoat", command=self.root.quit)
        mb.add_cascade(label="File", menu=fm)

        em = tk.Menu(mb, tearoff=0)
        em.add_command(label="Undo   Ctrl+Z", command=self._undo)
        em.add_command(label="Redo   Ctrl+Y", command=self._redo)
        em.add_separator()
        em.add_command(label="Xoa doi tuong  Del",    command=self._delete_selected)
        em.add_command(label="Xoa tat ca",             command=self._clear_all)
        em.add_separator()
        em.add_command(label="Len truoc  PgUp", command=self._z_bring_front)
        em.add_command(label="Xuong sau  PgDn", command=self._z_send_back)
        mb.add_cascade(label="Chinh sua", menu=em)

        hm = tk.Menu(mb, tearoff=0)
        hm.add_command(label="Huong dan su dung", command=self._show_help)
        mb.add_cascade(label="Tro giup", menu=hm)

        self.root.config(menu=mb)

        self.root.bind("<Control-n>", lambda _: self._new())
        self.root.bind("<Control-o>", lambda _: self._open())
        self.root.bind("<Control-s>", lambda _: self._save())
        self.root.bind("<Control-z>", lambda _: self._undo())
        self.root.bind("<Control-y>", lambda _: self._redo())
        self.root.bind("<Control-Z>", lambda _: self._redo())   # Ctrl+Shift+Z
        self.root.bind("<Delete>",    lambda _: self._delete_selected())
        self.root.bind("<Escape>",    lambda _: self._cancel_polygon())
        self.root.bind("<Prior>",     lambda _: self._z_bring_front())  # PgUp
        self.root.bind("<Next>",      lambda _: self._z_send_back())    # PgDn

    # ================================================================
    # Canvas events
    # ================================================================

    def _bind_events(self):
        c = self.canvas
        c.bind("<Button-1>",        self._on_click)
        c.bind("<B1-Motion>",       self._on_drag)
        c.bind("<ButtonRelease-1>", self._on_release)
        c.bind("<Double-Button-1>", self._on_dbl_click)
        c.bind("<Button-3>",        lambda _: self._cancel_polygon())

    def _cv(self, event):
        return self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)

    # --- tags excluded from hit-testing ---
    _SKIP_TAGS = frozenset({"border", "handle", "sel_box", "poly_tmp", "rubber_band"})

    def _hit_shapes(self, x, y, radius=6):
        """Return canvas items at (x,y) excluding UI overlay tags."""
        items = self.canvas.find_overlapping(x-radius, y-radius, x+radius, y+radius)
        return [i for i in items
                if not (set(self.canvas.gettags(i)) & self._SKIP_TAGS)]

    def _on_click(self, event):
        x, y = self._cv(event)
        tool  = self.current_tool

        if tool == "select":
            # 1. Check resize handle on single selected shape
            if self.selected:
                idx = self._find_handle_at(x, y)
                if idx is not None:
                    self.resize_handle_idx  = idx
                    self.drag_prev          = (x, y)
                    self._drag_undo_pending = True
                    return

            # 2. Check if clicked on a shape
            hits = self._hit_shapes(x, y)
            if hits:
                shape = self._shape_by_id(hits[-1])
                if shape:
                    if shape in self.selected_shapes:
                        # Already in multi-select – start drag without redrawing
                        self.drag_prev          = (x, y)
                        self._drag_undo_pending = True
                    else:
                        # New single selection
                        self._deselect()
                        self.selected         = shape
                        self.selected_shapes  = [shape]
                        self.drag_prev        = (x, y)
                        self._drag_undo_pending = True
                        self._draw_handles(shape)
                        self._update_info(shape)
                        self._sync_props_from(shape)
                    return

            # 3. Clicked on empty space – start rubber band
            self._deselect()
            self._rb_active = True
            self._rb_x0     = x
            self._rb_y0     = y

        elif tool == "polygon":
            self._poly_add(x, y)
        elif tool == "text":
            self._place_text(x, y)
        else:
            self.is_drawing = True
            self.start_x, self.start_y = x, y

    def _on_drag(self, event):
        x, y = self._cv(event)

        if self.current_tool == "select":
            # Rubber band mode
            if self._rb_active:
                self._update_rubber_band(x, y)
                return

            if self.drag_prev:
                # Push undo lazily on first actual movement
                if self._drag_undo_pending:
                    self._push_undo()
                    self._drag_undo_pending = False

                if self.resize_handle_idx is not None and self.selected:
                    self._do_resize(x, y)
                elif self.selected_shapes:
                    self._move_selected(x, y)
        elif self.is_drawing:
            self._preview(x, y)

    def _on_release(self, event):
        x, y = self._cv(event)
        if self.current_tool == "select":
            if self._rb_active:
                self._rb_active = False
                if self._rb_id:
                    self.canvas.delete(self._rb_id)
                    self._rb_id = None
                self._finish_rubber_band(x, y)
            else:
                self.drag_prev          = None
                self.resize_handle_idx  = None
                self._drag_undo_pending = False
        elif self.is_drawing:
            self._push_undo()
            self._finalise(x, y)
            self.is_drawing = False

    def _on_dbl_click(self, event):
        if self.current_tool == "polygon":
            self._finish_polygon()
        elif self.current_tool == "select" and self.selected:
            if self.selected.shape_type == "text":
                self._edit_text(self.selected)

    # ================================================================
    # Tool selection
    # ================================================================

    def _select_tool(self, name: str):
        self.current_tool = name
        self._cancel_polygon()
        for n, btn in self._tool_btns.items():
            active = (n == name)
            btn.config(relief=tk.SUNKEN if active else tk.FLAT,
                       bg="#a8c8f0" if active else "#dde3ec")
        self.canvas.config(cursor="arrow" if name == "select" else "crosshair")
        labels = {t[0]: t[2] for t in self.TOOLS}
        self.status_var.set(f"Cong cu: {labels.get(name, name)}")

    # ================================================================
    # Rubber band selection
    # ================================================================

    def _update_rubber_band(self, x, y):
        if self._rb_id:
            self.canvas.delete(self._rb_id)
        self._rb_id = self.canvas.create_rectangle(
            self._rb_x0, self._rb_y0, x, y,
            outline="#3377ff", dash=(4, 3), fill="", tags="rubber_band")

    def _finish_rubber_band(self, x, y):
        x0 = min(self._rb_x0, x); x1 = max(self._rb_x0, x)
        y0 = min(self._rb_y0, y); y1 = max(self._rb_y0, y)

        # Ignore tiny accidental drags
        if (x1 - x0) < 5 and (y1 - y0) < 5:
            return

        overlapping = self.canvas.find_overlapping(x0, y0, x1, y1)
        found: list[Shape] = []
        for item in overlapping:
            if set(self.canvas.gettags(item)) & self._SKIP_TAGS:
                continue
            s = self._shape_by_id(item)
            if s and s not in found:
                found.append(s)

        if not found:
            return

        self.selected_shapes = found
        if len(found) == 1:
            self.selected = found[0]
            self._draw_handles(found[0])
            self._update_info(found[0])
            self._sync_props_from(found[0])
        else:
            self.selected = None
            self._draw_multi_bbox()
            self.info_var.set(f"Da chon {len(found)} doi tuong")
        self.status_var.set(f"Da chon {len(found)} doi tuong")

    def _draw_multi_bbox(self):
        if len(self.selected_shapes) < 2:
            return
        all_x: list[float] = []
        all_y: list[float] = []
        for s in self.selected_shapes:
            if s.shape_type == "polygon":
                for px, py in s.points:
                    all_x.append(px); all_y.append(py)
            elif s.shape_type == "text":
                bb = self.canvas.bbox(s.canvas_id)
                if bb:
                    all_x += [bb[0], bb[2]]
                    all_y += [bb[1], bb[3]]
            else:
                all_x += [s.x1, s.x2]
                all_y += [s.y1, s.y2]
        if not all_x:
            return
        self._multisel_id = self.canvas.create_rectangle(
            min(all_x)-4, min(all_y)-4, max(all_x)+4, max(all_y)+4,
            outline="#3377ff", dash=(4, 3), fill="", tags="sel_box")

    def _clear_multi_bbox(self):
        if self._multisel_id:
            self.canvas.delete(self._multisel_id)
            self._multisel_id = None

    # ================================================================
    # Selection, move, resize
    # ================================================================

    def _find_handle_at(self, x, y) -> int | None:
        items = self.canvas.find_overlapping(x-6, y-6, x+6, y+6)
        for item in reversed(items):
            if "handle" in self.canvas.gettags(item):
                try:
                    return self.selected.handle_ids.index(item)
                except ValueError:
                    pass
        return None

    def _try_select(self, x, y):
        hits = self._hit_shapes(x, y)
        self._deselect()
        if hits:
            shape = self._shape_by_id(hits[-1])
            if shape:
                self.selected         = shape
                self.selected_shapes  = [shape]
                self.drag_prev        = (x, y)
                self._drag_undo_pending = True
                self._draw_handles(shape)
                self._update_info(shape)
                self._sync_props_from(shape)

    def _shape_by_id(self, cid):
        for s in self.shapes:
            if s.canvas_id == cid:
                return s
        return None

    def _deselect(self):
        if self.selected:
            self._clear_handles()
            self.selected = None
        self._clear_multi_bbox()
        self.selected_shapes    = []
        self.drag_prev          = None
        self.resize_handle_idx  = None
        self._drag_undo_pending = False
        self._rb_active         = False
        if self._rb_id:
            self.canvas.delete(self._rb_id)
            self._rb_id = None
        self.info_var.set("Chua chon doi tuong")

    def _move_selected(self, x, y):
        dx = x - self.drag_prev[0]
        dy = y - self.drag_prev[1]
        self.drag_prev = (x, y)

        for s in self.selected_shapes:
            if s.shape_type in ("line", "rect", "ellipse"):
                s.x1 += dx; s.y1 += dy; s.x2 += dx; s.y2 += dy
                self.canvas.coords(s.canvas_id, s.x1, s.y1, s.x2, s.y2)
            elif s.shape_type == "polygon":
                s.points = [(px+dx, py+dy) for px, py in s.points]
                self.canvas.coords(s.canvas_id, *[c for p in s.points for c in p])
            elif s.shape_type == "text":
                s.x1 += dx; s.y1 += dy
                self.canvas.coords(s.canvas_id, s.x1, s.y1)

        if self.selected:
            self._clear_handles()
            self._draw_handles(self.selected)
            self._update_info(self.selected)
        else:
            self._clear_multi_bbox()
            self._draw_multi_bbox()

    def _do_resize(self, x, y):
        s   = self.selected
        idx = self.resize_handle_idx
        dx  = x - self.drag_prev[0]
        dy  = y - self.drag_prev[1]
        self.drag_prev = (x, y)

        if s.shape_type == "line":
            if idx == 0:
                s.x1 += dx; s.y1 += dy
            else:
                s.x2 += dx; s.y2 += dy
            self.canvas.coords(s.canvas_id, s.x1, s.y1, s.x2, s.y2)

        elif s.shape_type in ("rect", "ellipse"):
            # handles: 0=(x1,y1)  1=(x2,y1)  2=(x1,y2)  3=(x2,y2)
            if idx in (0, 2): s.x1 += dx
            else:             s.x2 += dx
            if idx in (0, 1): s.y1 += dy
            else:             s.y2 += dy
            self.canvas.coords(s.canvas_id, s.x1, s.y1, s.x2, s.y2)

        elif s.shape_type == "polygon":
            px, py = s.points[idx]
            s.points[idx] = (px + dx, py + dy)
            self.canvas.coords(s.canvas_id, *[c for p in s.points for c in p])

        self._clear_handles()
        self._draw_handles(s)
        self._update_info(s)

    # ---- handles ----

    def _draw_handles(self, shape):
        if shape.shape_type == "text":
            bb = self.canvas.bbox(shape.canvas_id)
            if bb:
                x1, y1, x2, y2 = bb
                hid = self.canvas.create_rectangle(
                    x1-3, y1-3, x2+3, y2+3,
                    outline="#3377ff", dash=(4, 3), fill="", tags="sel_box")
                shape.handle_ids.append(hid)
            return
        for x, y in self._handle_positions(shape):
            hid = self.canvas.create_rectangle(
                x-5, y-5, x+5, y+5,
                fill="white", outline="#3377ff", width=1, tags="handle")
            shape.handle_ids.append(hid)

    def _clear_handles(self):
        if self.selected:
            for hid in self.selected.handle_ids:
                self.canvas.delete(hid)
            self.selected.handle_ids = []

    def _handle_positions(self, s) -> list:
        if s.shape_type == "line":
            return [(s.x1, s.y1), (s.x2, s.y2)]
        if s.shape_type in ("rect", "ellipse"):
            return [(s.x1, s.y1), (s.x2, s.y1), (s.x1, s.y2), (s.x2, s.y2)]
        if s.shape_type == "polygon":
            return list(s.points)
        return []

    def _update_info(self, s):
        lines = [f"Loai: {s.shape_type}"]
        if s.shape_type in ("line", "rect", "ellipse"):
            w, h = abs(s.x2-s.x1), abs(s.y2-s.y1)
            lines += [f"Vi tri: ({int(s.x1)}, {int(s.y1)})",
                      f"Kich thuoc: {int(w)} x {int(h)}"]
        elif s.shape_type == "polygon":
            lines.append(f"So dinh: {len(s.points)}")
        elif s.shape_type == "text":
            lines += [f"Noi dung: {s.text}",
                      f"Vi tri: ({int(s.x1)}, {int(s.y1)})",
                      "(Double-click de chinh sua)"]
        self.info_var.set("\n".join(lines))

    def _sync_props_from(self, s):
        is_none = (s.fill == "none")
        self.stroke_color = s.stroke
        self.fill_color   = "#ffffff" if is_none else s.fill
        self.fill_none_var.set(is_none)
        self.stroke_width = s.stroke_width
        self.opacity      = s.opacity
        self.stroke_btn.config(bg=self.stroke_color)
        self.stroke_lbl.config(text=self.stroke_color)
        self.fill_btn.config(bg=self.fill_color)
        self.fill_lbl.config(text="none" if is_none else self.fill_color)
        self.sw_var.set(self.stroke_width)
        self.opacity_var.set(self.opacity)

    def _apply_vis_colors(self, s: Shape):
        sc = self._vis_stroke(s)
        fc = self._vis_fill(s)
        if s.shape_type == "line":
            self.canvas.itemconfig(s.canvas_id, fill=sc)
        elif s.shape_type in ("rect", "ellipse"):
            self.canvas.itemconfig(s.canvas_id, outline=sc, fill=fc)
        elif s.shape_type == "polygon":
            self.canvas.itemconfig(s.canvas_id, outline=sc, fill=fc)
        elif s.shape_type == "text":
            self.canvas.itemconfig(s.canvas_id, fill=sc)

    # ================================================================
    # Drawing
    # ================================================================

    def _cur_stroke_tk(self) -> str:
        return self._blend(self.stroke_color, self.opacity_var.get())

    def _cur_fill_tk(self) -> str:
        if self.fill_none_var.get():
            return ""
        return self._blend(self.fill_color, self.opacity_var.get())

    def _preview(self, x, y):
        if self.temp_id:
            self.canvas.delete(self.temp_id)
        sc = self._cur_stroke_tk()
        fc = self._cur_fill_tk()
        sw = self.sw_var.get()
        t  = self.current_tool
        d  = (5, 3)
        if t == "line":
            self.temp_id = self.canvas.create_line(
                self.start_x, self.start_y, x, y, fill=sc, width=sw, dash=d)
        elif t == "rect":
            self.temp_id = self.canvas.create_rectangle(
                self.start_x, self.start_y, x, y, outline=sc, fill=fc, width=sw, dash=d)
        elif t == "ellipse":
            self.temp_id = self.canvas.create_oval(
                self.start_x, self.start_y, x, y, outline=sc, fill=fc, width=sw, dash=d)

    def _finalise(self, x, y):
        if self.temp_id:
            self.canvas.delete(self.temp_id)
            self.temp_id = None

        op       = self.opacity_var.get()
        sw       = self.sw_var.get()
        sv       = self._blend(self.stroke_color, op)
        svg_fill = "none" if self.fill_none_var.get() else self.fill_color
        fv       = "" if self.fill_none_var.get() else self._blend(self.fill_color, op)
        t        = self.current_tool

        if t == "line":
            cid = self.canvas.create_line(
                self.start_x, self.start_y, x, y, fill=sv, width=sw)
            shape = Shape("line", cid, stroke=self.stroke_color, fill=svg_fill,
                          stroke_width=sw, opacity=op,
                          x1=self.start_x, y1=self.start_y, x2=x, y2=y)
        elif t == "rect":
            cid = self.canvas.create_rectangle(
                self.start_x, self.start_y, x, y, outline=sv, fill=fv, width=sw)
            shape = Shape("rect", cid, stroke=self.stroke_color, fill=svg_fill,
                          stroke_width=sw, opacity=op,
                          x1=self.start_x, y1=self.start_y, x2=x, y2=y)
        elif t == "ellipse":
            cid = self.canvas.create_oval(
                self.start_x, self.start_y, x, y, outline=sv, fill=fv, width=sw)
            shape = Shape("ellipse", cid, stroke=self.stroke_color, fill=svg_fill,
                          stroke_width=sw, opacity=op,
                          x1=self.start_x, y1=self.start_y, x2=x, y2=y)
        else:
            return

        self.shapes.append(shape)
        self.status_var.set(f"Da them: {shape.shape_type}")

    # ================================================================
    # Polygon
    # ================================================================

    def _poly_add(self, x, y):
        self.poly_pts.append((x, y))
        n = len(self.poly_pts)
        dot = self.canvas.create_oval(x-4, y-4, x+4, y+4,
                                      fill="blue", outline="", tags="poly_tmp")
        self.poly_tmp_ids.append(dot)
        if n > 1:
            px, py = self.poly_pts[-2]
            lid = self.canvas.create_line(
                px, py, x, y,
                fill=self._cur_stroke_tk(), width=self.sw_var.get(),
                dash=(4, 3), tags="poly_tmp")
            self.poly_tmp_ids.append(lid)
        self.status_var.set(f"Da giac: {n} dinh  –  Double-click ket thuc  /  Esc huy")

    def _finish_polygon(self):
        if self.poly_pts:
            self.poly_pts.pop()
            for tid in self.poly_tmp_ids[-2:]:
                self.canvas.delete(tid)
            self.poly_tmp_ids = self.poly_tmp_ids[:-2]

        if len(self.poly_pts) < 3:
            messagebox.showinfo("Thong bao", "Can it nhat 3 dinh de ve da giac.")
            self._cancel_polygon()
            return

        self.canvas.delete("poly_tmp")
        self.poly_tmp_ids.clear()

        op       = self.opacity_var.get()
        sw       = self.sw_var.get()
        sv       = self._blend(self.stroke_color, op)
        svg_fill = "none" if self.fill_none_var.get() else self.fill_color
        fv       = "" if self.fill_none_var.get() else self._blend(self.fill_color, op)
        flat     = [c for p in self.poly_pts for c in p]

        self._push_undo()
        cid = self.canvas.create_polygon(*flat, outline=sv, fill=fv, width=sw)
        shape = Shape("polygon", cid, stroke=self.stroke_color, fill=svg_fill,
                      stroke_width=sw, opacity=op, points=list(self.poly_pts))
        self.shapes.append(shape)
        self.poly_pts.clear()
        self.status_var.set("Da ve da giac")

    def _cancel_polygon(self):
        if self.poly_pts:
            self.canvas.delete("poly_tmp")
            self.poly_tmp_ids.clear()
            self.poly_pts.clear()
            self.status_var.set("Da huy ve da giac")

    # ================================================================
    # Text
    # ================================================================

    def _place_text(self, x, y):
        txt = simpledialog.askstring("Van ban", "Nhap noi dung:", parent=self.root)
        if not txt:
            return
        self._push_undo()
        fs  = 14
        col = self._blend(self.stroke_color, self.opacity_var.get())
        cid = self.canvas.create_text(x, y, text=txt, fill=col,
                                      font=("Arial", fs), anchor="nw")
        shape = Shape("text", cid,
                      stroke=self.stroke_color, fill=self.stroke_color,
                      stroke_width=self.sw_var.get(), opacity=self.opacity_var.get(),
                      x1=x, y1=y, text=txt, font_size=fs)
        self.shapes.append(shape)
        self.status_var.set("Da them van ban")

    def _edit_text(self, shape: Shape):
        new_txt = simpledialog.askstring(
            "Chinh sua van ban", "Noi dung moi:",
            initialvalue=shape.text, parent=self.root)
        if new_txt is None:
            return
        self._push_undo()
        shape.text = new_txt
        self.canvas.itemconfig(shape.canvas_id, text=new_txt)
        self._clear_handles()
        self._draw_handles(shape)
        self._update_info(shape)
        self.status_var.set("Da cap nhat van ban")

    # ================================================================
    # Delete / clear
    # ================================================================

    def _delete_selected(self):
        targets = self.selected_shapes if self.selected_shapes else (
            [self.selected] if self.selected else [])
        if not targets:
            return
        self._push_undo()
        for s in targets:
            self.canvas.delete(s.canvas_id)
            for hid in s.handle_ids:
                self.canvas.delete(hid)
            if s in self.shapes:
                self.shapes.remove(s)
        n = len(targets)
        self._clear_multi_bbox()
        self.selected        = None
        self.selected_shapes = []
        self.info_var.set("Chua chon doi tuong")
        self.status_var.set(f"Da xoa {n} doi tuong")

    def _clear_all(self):
        if not messagebox.askyesno("Xac nhan", "Xoa tat ca doi tuong?"):
            return
        self._push_undo()
        self.canvas.delete("all")
        self._border_id = self.canvas.create_rectangle(
            1, 1, self.CANVAS_W-1, self.CANVAS_H-1,
            outline="#999", width=1, tags="border")
        self.shapes.clear()
        self.selected        = None
        self.selected_shapes = []
        self._multisel_id    = None
        self.drag_prev       = None
        self.resize_handle_idx = None
        self.info_var.set("Chua chon doi tuong")

    # ================================================================
    # Properties callbacks
    # ================================================================

    def _pick_color(self, target: str):
        init  = self.stroke_color if target == "stroke" else self.fill_color
        color = colorchooser.askcolor(color=init, title="Chon mau")[1]
        if not color:
            return
        if self.selected:
            self._push_undo()
        if target == "stroke":
            self.stroke_color = color
            self.stroke_btn.config(bg=color)
            self.stroke_lbl.config(text=color)
            if self.selected:
                self.selected.stroke = color
                self._apply_vis_colors(self.selected)
        else:
            self.fill_color = color
            self.fill_btn.config(bg=color)
            self.fill_lbl.config(text=color)
            self.fill_none_var.set(False)
            if self.selected:
                self.selected.fill = color
                self._apply_vis_colors(self.selected)

    def _on_fill_none(self):
        is_none = self.fill_none_var.get()
        self.fill_lbl.config(text="none" if is_none else self.fill_color)
        if self.selected:
            self._push_undo()
            self.selected.fill = "none" if is_none else self.fill_color
            self._apply_vis_colors(self.selected)

    def _on_props_changed(self, *_):
        self.stroke_width = self.sw_var.get()
        self.opacity      = self.opacity_var.get()
        if self.selected:
            s = self.selected
            s.stroke_width = self.stroke_width
            s.opacity      = self.opacity
            self._apply_vis_colors(s)
            if s.shape_type != "text":
                self.canvas.itemconfig(s.canvas_id, width=s.stroke_width)

    # ================================================================
    # File operations
    # ================================================================

    def _new(self):
        if messagebox.askyesno("Tao moi", "Tao file moi? Du lieu hien tai se bi xoa."):
            self._push_undo()
            self._clear_all_silent()
            self.root.title("SVG Editor  –  BT3  |  Tran Hoang Ha  23880224")

    def _clear_all_silent(self):
        """Clear without confirmation dialog (used internally)."""
        self.canvas.delete("all")
        self._border_id = self.canvas.create_rectangle(
            1, 1, self.CANVAS_W-1, self.CANVAS_H-1,
            outline="#999", width=1, tags="border")
        self.shapes.clear()
        self.selected        = None
        self.selected_shapes = []
        self._multisel_id    = None
        self.drag_prev       = None
        self.resize_handle_idx = None
        self.info_var.set("Chua chon doi tuong")

    def _save(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".svg",
            filetypes=[("SVG files", "*.svg"), ("All files", "*.*")],
            title="Luu file SVG")
        if not path:
            return
        svg_el = ET.Element("svg", {
            "xmlns":   "http://www.w3.org/2000/svg",
            "width":   str(self.CANVAS_W),
            "height":  str(self.CANVAS_H),
            "viewBox": f"0 0 {self.CANVAS_W} {self.CANVAS_H}"
        })
        for s in self.shapes:
            el = self._shape_to_el(s)
            if el is not None:
                svg_el.append(el)
        ET.indent(ET.ElementTree(svg_el), space="  ")
        with open(path, "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="utf-8"?>\n')
            f.write(ET.tostring(svg_el, encoding="unicode"))
        self.status_var.set(f"Da luu: {path}")
        messagebox.showinfo("Thanh cong", f"File da duoc luu:\n{path}")

    def _shape_to_el(self, s: Shape):
        base = (f"stroke:{s.stroke};fill:{s.fill};"
                f"stroke-width:{s.stroke_width};opacity:{s.opacity:.2f}")
        if s.shape_type == "line":
            return ET.Element("line", {
                "x1": str(round(s.x1)), "y1": str(round(s.y1)),
                "x2": str(round(s.x2)), "y2": str(round(s.y2)),
                "style": f"stroke:{s.stroke};stroke-width:{s.stroke_width};opacity:{s.opacity:.2f}"
            })
        if s.shape_type == "rect":
            x, y = min(s.x1, s.x2), min(s.y1, s.y2)
            w, h = abs(s.x2-s.x1), abs(s.y2-s.y1)
            return ET.Element("rect", {"x": str(round(x)), "y": str(round(y)),
                                       "width": str(round(w)), "height": str(round(h)),
                                       "style": base})
        if s.shape_type == "ellipse":
            cx = (s.x1+s.x2)/2; cy = (s.y1+s.y2)/2
            rx = abs(s.x2-s.x1)/2; ry = abs(s.y2-s.y1)/2
            return ET.Element("ellipse", {"cx": str(round(cx)), "cy": str(round(cy)),
                                          "rx": str(round(rx)), "ry": str(round(ry)),
                                          "style": base})
        if s.shape_type == "polygon":
            pts = " ".join(f"{round(x)},{round(y)}" for x, y in s.points)
            return ET.Element("polygon", {"points": pts, "style": base})
        if s.shape_type == "text":
            el = ET.Element("text", {
                "x": str(round(s.x1)), "y": str(round(s.y1 + s.font_size)),
                "font-size": str(s.font_size), "font-family": "Arial",
                "style": f"fill:{s.stroke};opacity:{s.opacity:.2f}"
            })
            el.text = s.text
            return el
        return None

    def _open(self):
        path = filedialog.askopenfilename(
            filetypes=[("SVG files", "*.svg"), ("All files", "*.*")],
            title="Mo file SVG")
        if not path:
            return
        try:
            tree    = ET.parse(path)
            root_el = tree.getroot()
            ns = ""
            if root_el.tag.startswith("{"):
                ns = root_el.tag.split("}")[0] + "}"
            self._push_undo()
            self._clear_all_silent()
            for child in root_el:
                tag   = child.tag.replace(ns, "")
                shape = self._el_to_shape(tag, child)
                if shape:
                    self.shapes.append(shape)
            self.root.title(f"SVG Editor  –  {path}")
            self.status_var.set(f"Da mo: {path}")
        except Exception as exc:
            messagebox.showerror("Loi", f"Khong the mo file:\n{exc}")

    def _parse_style(self, style_str: str) -> dict:
        result = {"stroke": "#000000", "fill": "none",
                  "stroke_width": 2, "opacity": 1.0}
        for part in style_str.split(";"):
            if ":" not in part:
                continue
            k, v = part.split(":", 1)
            k, v = k.strip(), v.strip()
            if   k == "stroke":       result["stroke"] = v
            elif k == "fill":         result["fill"] = v
            elif k == "stroke-width":
                try:    result["stroke_width"] = max(1, int(float(v)))
                except: pass
            elif k == "opacity":
                try:    result["opacity"] = float(v)
                except: pass
        return result

    def _el_to_shape(self, tag: str, el) -> Shape | None:
        st = self._parse_style(el.get("style", ""))
        sc, fc, sw, op = st["stroke"], st["fill"], st["stroke_width"], st["opacity"]
        sv = self._blend(sc, op)
        fv = "" if fc == "none" else self._blend(fc, op)
        try:
            if tag == "line":
                x1,y1 = float(el.get("x1",0)), float(el.get("y1",0))
                x2,y2 = float(el.get("x2",0)), float(el.get("y2",0))
                cid = self.canvas.create_line(x1,y1,x2,y2, fill=sv, width=sw)
                return Shape("line",cid, stroke=sc,fill=fc,stroke_width=sw,opacity=op,
                             x1=x1,y1=y1,x2=x2,y2=y2)
            if tag == "rect":
                x,y = float(el.get("x",0)), float(el.get("y",0))
                w,h = float(el.get("width",0)), float(el.get("height",0))
                cid = self.canvas.create_rectangle(x,y,x+w,y+h, outline=sv,fill=fv,width=sw)
                return Shape("rect",cid, stroke=sc,fill=fc,stroke_width=sw,opacity=op,
                             x1=x,y1=y,x2=x+w,y2=y+h)
            if tag in ("ellipse","circle"):
                cx,cy = float(el.get("cx",0)), float(el.get("cy",0))
                rx = ry = float(el.get("r",0)) if tag == "circle" else float(el.get("rx",0))
                ry = rx if tag == "circle" else float(el.get("ry",0))
                cid = self.canvas.create_oval(cx-rx,cy-ry,cx+rx,cy+ry, outline=sv,fill=fv,width=sw)
                return Shape("ellipse",cid, stroke=sc,fill=fc,stroke_width=sw,opacity=op,
                             x1=cx-rx,y1=cy-ry,x2=cx+rx,y2=cy+ry)
            if tag == "polygon":
                pts = []
                for pair in el.get("points","").strip().split():
                    ab = pair.split(",")
                    if len(ab) == 2:
                        pts.append((float(ab[0]), float(ab[1])))
                if len(pts) >= 3:
                    flat = [c for p in pts for c in p]
                    cid = self.canvas.create_polygon(*flat, outline=sv,fill=fv,width=sw)
                    return Shape("polygon",cid, stroke=sc,fill=fc,stroke_width=sw,opacity=op,
                                 points=pts)
            if tag == "text":
                x,y  = float(el.get("x",0)), float(el.get("y",0))
                fs   = int(float(el.get("font-size",14)))
                txt  = el.text or ""
                tf   = st["fill"]
                tv   = self._blend(tf, op)
                cid  = self.canvas.create_text(x, y-fs, text=txt,
                                               fill=tv, font=("Arial",fs), anchor="nw")
                return Shape("text",cid, stroke=tf,fill=tf,stroke_width=sw,opacity=op,
                             x1=x,y1=y-fs,text=txt,font_size=fs)
        except Exception as exc:
            print(f"[warn] skip <{tag}>: {exc}")
        return None

    # ================================================================
    # Help
    # ================================================================

    def _show_help(self):
        msg = (
            "HUONG DAN SU DUNG SVG EDITOR\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "VE HINH:\n"
            "  Click-drag: duong thang, chu nhat, ellipse\n"
            "  Da giac: click tung dinh, double-click ket thuc\n"
            "  Van ban: click vi tri roi nhap text\n\n"
            "CHINH SUA (cong cu ↖):\n"
            "  Click than hinh         → chon\n"
            "  Keo vung trong          → chon nhieu hinh (rubber band)\n"
            "  Keo than hinh           → di chuyen\n"
            "  Keo diem goc (o xanh)   → thay doi kich thuoc\n"
            "  Double-click van ban    → chinh sua noi dung\n"
            "  Del                     → xoa doi tuong / nhieu doi tuong\n\n"
            "Z-ORDER:\n"
            "  PgUp (menu Chinh sua)  → Len truoc (Bring to Front)\n"
            "  PgDn (menu Chinh sua)  → Xuong sau (Send to Back)\n\n"
            "UNDO / REDO:\n"
            "  Ctrl+Z  → Undo\n"
            "  Ctrl+Y  → Redo\n\n"
            "FILE:  Ctrl+S luu  |  Ctrl+O mo  |  Ctrl+N moi\n"
            "Esc – Huy ve da giac"
        )
        messagebox.showinfo("Tro giup", msg)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    root = tk.Tk()
    SVGEditor(root)
    root.mainloop()


if __name__ == "__main__":
    main()
