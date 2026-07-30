#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
轻量化桌面笔记小程序
功能：日期选择、笔记管理、折叠展开、文字样式自定义
"""

import tkinter as tk
from tkinter import ttk, font, colorchooser, messagebox
from datetime import datetime, date
import json
import os
import shutil
import sys
import uuid

# ============================================================
# 配置
# ============================================================
APP_TITLE = "桌面笔记"
APP_WIDTH = 360
APP_HEIGHT = 500


def resolve_data_file():
    """返回一个稳定且可持续保存笔记数据的文件路径。"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    appdata_dir = os.path.join(os.getenv("LOCALAPPDATA", os.path.expanduser("~")), "DesktopNotes")
    os.makedirs(appdata_dir, exist_ok=True)

    candidates = []
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        candidates.extend([
            os.path.join(exe_dir, "notes_data.json"),
            os.path.join(os.getcwd(), "notes_data.json"),
            os.path.join(appdata_dir, "notes_data.json"),
        ])
    else:
        candidates.extend([
            os.path.join(script_dir, "notes_data.json"),
            os.path.join(os.getcwd(), "notes_data.json"),
            os.path.join(appdata_dir, "notes_data.json"),
        ])

    target_path = os.path.join(appdata_dir, "notes_data.json")
    for candidate in candidates:
        if os.path.exists(candidate) and os.path.isfile(candidate):
            if candidate != target_path and not os.path.exists(target_path):
                try:
                    shutil.copy2(candidate, target_path)
                except Exception:
                    pass
            return candidate

    return target_path


DATA_FILE = resolve_data_file()

# 默认样式
DEFAULT_FONT_FAMILY = "Microsoft YaHei"
DEFAULT_FONT_SIZE = 11
DEFAULT_FONT_COLOR = "#2c2c2c"
DEFAULT_BG_COLOR = "#fafafa"
HEADER_BG = "#e8e8e8"
HEADER_BG_HOVER = "#d8d8d8"
ACCENT_COLOR = "#4a90d9"


# ============================================================
# 数据管理
# ============================================================
class NotesDataManager:
    """笔记数据持久化管理"""

    def __init__(self, filepath):
        self.filepath = filepath
        self.data = {
            "notes": [],
            "settings": {
                "default_font": DEFAULT_FONT_FAMILY,
                "default_size": DEFAULT_FONT_SIZE,
                "default_color": DEFAULT_FONT_COLOR,
                "window_x": None,
                "window_y": None,
                "window_width": APP_WIDTH,
                "window_height": APP_HEIGHT,
                "always_on_top": False,
            },
        }
        self.load()

    def load(self):
        """从JSON文件加载数据"""
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
                if "notes" not in self.data:
                    self.data["notes"] = []
                if "settings" not in self.data:
                    self.data["settings"] = {
                        "default_font": DEFAULT_FONT_FAMILY,
                        "default_size": DEFAULT_FONT_SIZE,
                        "default_color": DEFAULT_FONT_COLOR,
                    }
            except Exception as e:
                print(f"加载数据失败: {e}")

    def save(self):
        """保存数据到JSON文件"""
        try:
            directory = os.path.dirname(self.filepath)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存数据失败: {e}")

    def get_notes_by_date(self, date_str):
        """按日期获取笔记"""
        return [n for n in self.data["notes"] if n.get("date") == date_str]

    def add_note(self, title="新笔记", content="", date_str=None):
        """添加新笔记"""
        if date_str is None:
            date_str = date.today().isoformat()
        note = {
            "id": str(uuid.uuid4())[:8],
            "title": title,
            "content": content,
            "date": date_str,
            "font_family": self.data["settings"]["default_font"],
            "font_size": self.data["settings"]["default_size"],
            "font_color": self.data["settings"]["default_color"],
            "expanded": False,
            "created_at": datetime.now().isoformat(),
        }
        self.data["notes"].append(note)
        self.save()
        return note

    def update_note(self, note_id, **kwargs):
        """更新笔记"""
        for note in self.data["notes"]:
            if note["id"] == note_id:
                note.update(kwargs)
                self.save()
                return True
        return False

    def delete_note(self, note_id):
        """删除笔记"""
        before = len(self.data["notes"])
        self.data["notes"] = [n for n in self.data["notes"] if n["id"] != note_id]
        if len(self.data["notes"]) < before:
            self.save()
            return True
        return False

    def get_settings(self):
        return self.data["settings"]

    def update_settings(self, **kwargs):
        self.data["settings"].update(kwargs)
        self.save()


# ============================================================
# 单条笔记组件（可折叠）
# ============================================================
class CollapsibleNote(tk.Frame):
    """可折叠展开的笔记卡片"""

    def __init__(self, parent, note_data, on_update, on_delete, on_style_click):
        super().__init__(parent, bg=DEFAULT_BG_COLOR, highlightthickness=1, highlightbackground="#d0d0d0")
        self.note_data = note_data
        self.on_update = on_update
        self.on_delete = on_delete
        self.on_style_click = on_style_click
        self.is_expanded = note_data.get("expanded", False)

        self._build_ui()
        self._apply_styles()

    def _build_ui(self):
        """构建UI"""
        # 标题栏
        self.header = tk.Frame(self, bg=HEADER_BG, cursor="hand2")
        self.header.pack(fill=tk.X)

        # 展开/折叠箭头
        self.arrow_label = tk.Label(
            self.header,
            text="▶" if not self.is_expanded else "▼",
            bg=HEADER_BG,
            fg="#666666",
            font=("Segoe UI", 9),
            padx=6,
        )
        self.arrow_label.pack(side=tk.LEFT)

        # 标题（可编辑）
        self.title_var = tk.StringVar(value=self.note_data["title"])
        self.title_entry = tk.Entry(
            self.header,
            textvariable=self.title_var,
            bg=HEADER_BG,
            fg=self.note_data["font_color"],
            font=(self.note_data["font_family"], self.note_data["font_size"], "bold"),
            relief=tk.FLAT,
            bd=0,
        )
        self.title_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=4)
        self.title_entry.bind("<FocusOut>", self._on_title_change)
        self.title_entry.bind("<Return>", lambda e: self.title_entry.master.focus_set())

        # 操作按钮区
        self.btn_frame = tk.Frame(self.header, bg=HEADER_BG)
        self.btn_frame.pack(side=tk.RIGHT, padx=2)

        self.style_btn = tk.Label(
            self.btn_frame,
            text="🎨",
            bg=HEADER_BG,
            fg="#888888",
            font=("Segoe UI", 10),
            cursor="hand2",
            padx=4,
        )
        self.style_btn.pack(side=tk.LEFT)
        self.style_btn.bind("<Button-1>", lambda e: self.on_style_click(self.note_data["id"]))

        self.delete_btn = tk.Label(
            self.btn_frame,
            text="✕",
            bg=HEADER_BG,
            fg="#aaaaaa",
            font=("Segoe UI", 9),
            cursor="hand2",
            padx=6,
        )
        self.delete_btn.pack(side=tk.LEFT)
        self.delete_btn.bind("<Button-1>", self._on_delete)

        # 悬停效果
        for widget in [self.header, self.arrow_label, self.title_entry, self.btn_frame, self.style_btn, self.delete_btn]:
            widget.bind("<Enter>", self._on_header_enter)
            widget.bind("<Leave>", self._on_header_leave)

        # 点击标题栏切换展开/折叠
        self.header.bind("<Button-1>", self._toggle)
        self.arrow_label.bind("<Button-1>", self._toggle)

        # 内容区
        self.content_frame = tk.Frame(self, bg=DEFAULT_BG_COLOR)
        self.content_text = tk.Text(
            self.content_frame,
            wrap=tk.WORD,
            height=6,
            relief=tk.FLAT,
            bd=0,
            padx=8,
            pady=6,
            bg=DEFAULT_BG_COLOR,
            fg=self.note_data["font_color"],
            font=(self.note_data["font_family"], self.note_data["font_size"]),
        )
        self.content_text.insert("1.0", self.note_data["content"])
        self.content_text.pack(fill=tk.BOTH, expand=True)
        self.content_text.bind("<FocusOut>", self._on_content_change)

        if self.is_expanded:
            self.content_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 2))

    def _apply_styles(self):
        """应用文字样式"""
        ff = self.note_data["font_family"]
        fs = self.note_data["font_size"]
        fc = self.note_data["font_color"]

        self.title_entry.config(font=(ff, fs, "bold"), fg=fc)
        self.content_text.config(font=(ff, fs), fg=fc)

    def _on_header_enter(self, event=None):
        self.header.config(bg=HEADER_BG_HOVER)
        self.arrow_label.config(bg=HEADER_BG_HOVER)
        self.title_entry.config(bg=HEADER_BG_HOVER)
        self.btn_frame.config(bg=HEADER_BG_HOVER)
        self.style_btn.config(bg=HEADER_BG_HOVER)
        self.delete_btn.config(bg=HEADER_BG_HOVER)

    def _on_header_leave(self, event=None):
        self.header.config(bg=HEADER_BG)
        self.arrow_label.config(bg=HEADER_BG)
        self.title_entry.config(bg=HEADER_BG)
        self.btn_frame.config(bg=HEADER_BG)
        self.style_btn.config(bg=HEADER_BG)
        self.delete_btn.config(bg=HEADER_BG)

    def _toggle(self, event=None):
        """切换展开/折叠"""
        self.is_expanded = not self.is_expanded
        self.arrow_label.config(text="▼" if self.is_expanded else "▶")

        if self.is_expanded:
            self.content_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 2))
        else:
            self.content_frame.pack_forget()

        self.on_update(self.note_data["id"], expanded=self.is_expanded)

    def _on_title_change(self, event=None):
        """标题修改回调"""
        new_title = self.title_var.get().strip()
        if new_title and new_title != self.note_data["title"]:
            self.note_data["title"] = new_title
            self.on_update(self.note_data["id"], title=new_title)

    def _on_content_change(self, event=None):
        """内容修改回调"""
        content = self.content_text.get("1.0", tk.END).rstrip("\n")
        if content != self.note_data["content"]:
            self.note_data["content"] = content
            self.on_update(self.note_data["id"], content=content)

    def _on_delete(self, event=None):
        """删除笔记"""
        if messagebox.askyesno("确认删除", f"确定要删除笔记「{self.note_data['title']}」吗？"):
            self.on_delete(self.note_data["id"])

    def update_style(self, font_family=None, font_size=None, font_color=None):
        """更新文字样式"""
        if font_family:
            self.note_data["font_family"] = font_family
        if font_size:
            self.note_data["font_size"] = font_size
        if font_color:
            self.note_data["font_color"] = font_color
        self._apply_styles()

    def get_note_id(self):
        return self.note_data["id"]


# ============================================================
# 样式设置弹窗
# ============================================================
class StyleDialog(tk.Toplevel):
    """文字样式设置对话框"""

    def __init__(self, parent, current_style, on_apply, title="文字样式"):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.on_apply = on_apply
        self.current_style = current_style

        # 居中
        self.transient(parent)
        self.grab_set()

        self._build_ui()
        self._center_on_parent()

    def _center_on_parent(self):
        self.update_idletasks()
        px = self.master.winfo_rootx()
        py = self.master.winfo_rooty()
        pw = self.master.winfo_width()
        w = self.winfo_width()
        h = self.winfo_height()
        x = px + (pw - w) // 2
        y = py + 100
        self.geometry(f"+{x}+{y}")

    def _build_ui(self):
        pad = {"padx": 12, "pady": 6}

        # 字体选择
        frame1 = tk.LabelFrame(self, text="字体", padx=10, pady=8)
        frame1.pack(fill=tk.X, **pad)

        self.font_var = tk.StringVar(value=self.current_style.get("font_family", DEFAULT_FONT_FAMILY))
        available_fonts = sorted(set(font.families()))
        common_fonts = [
            "Microsoft YaHei", "微软雅黑", "SimSun", "宋体", "SimHei", "黑体",
            "KaiTi", "楷体", "FangSong", "仿宋", "Arial", "Times New Roman",
            "Consolas", "Courier New", "Segoe UI",
        ]
        # 优先显示常用字体
        font_list = [f for f in common_fonts if f in available_fonts] + \
                    [f for f in available_fonts if f not in common_fonts]

        self.font_combo = ttk.Combobox(
            frame1, textvariable=self.font_var, values=font_list, state="readonly", width=25
        )
        self.font_combo.pack(fill=tk.X)

        # 字号
        frame2 = tk.LabelFrame(self, text="字号", padx=10, pady=8)
        frame2.pack(fill=tk.X, **pad)

        self.size_var = tk.IntVar(value=self.current_style.get("font_size", DEFAULT_FONT_SIZE))
        size_frame = tk.Frame(frame2)
        size_frame.pack(fill=tk.X)

        self.size_scale = tk.Scale(
            size_frame, from_=8, to=36, orient=tk.HORIZONTAL,
            variable=self.size_var, showvalue=True, resolution=1,
        )
        self.size_scale.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 颜色
        frame3 = tk.LabelFrame(self, text="颜色", padx=10, pady=8)
        frame3.pack(fill=tk.X, **pad)

        color_row = tk.Frame(frame3)
        color_row.pack(fill=tk.X)

        self.color_var = tk.StringVar(value=self.current_style.get("font_color", DEFAULT_FONT_COLOR))
        self.color_preview = tk.Label(
            color_row, text="  ", bg=self.color_var.get(), width=4, relief=tk.SOLID, bd=1
        )
        self.color_preview.pack(side=tk.LEFT, padx=(0, 10))

        self.color_entry = tk.Entry(color_row, textvariable=self.color_var, width=12)
        self.color_entry.pack(side=tk.LEFT)

        self.color_btn = tk.Button(color_row, text="选择颜色", command=self._pick_color)
        self.color_btn.pack(side=tk.RIGHT)

        # 预览
        frame4 = tk.LabelFrame(self, text="预览", padx=10, pady=8)
        frame4.pack(fill=tk.BOTH, expand=True, **pad)

        self.preview_label = tk.Label(
            frame4, text="这是预览文字\nDesktop Notes Preview",
            justify=tk.LEFT,
        )
        self.preview_label.pack(pady=10)
        self._update_preview()

        # 绑定变化事件
        self.font_combo.bind("<<ComboboxSelected>>", lambda e: self._update_preview())
        self.size_scale.configure(command=lambda v: self._update_preview())
        self.color_entry.bind("<KeyRelease>", lambda e: self._update_preview())

        # 按钮
        btn_frame = tk.Frame(self)
        btn_frame.pack(fill=tk.X, pady=(0, 12), padx=12)

        tk.Button(btn_frame, text="取消", command=self.destroy, width=10).pack(side=tk.RIGHT, padx=(6, 0))
        tk.Button(btn_frame, text="应用", command=self._apply, width=10).pack(side=tk.RIGHT)

    def _pick_color(self):
        color = colorchooser.askcolor(color=self.color_var.get(), parent=self, title="选择文字颜色")
        if color and color[1]:
            self.color_var.set(color[1])
            self.color_preview.config(bg=color[1])
            self._update_preview()

    def _update_preview(self, *args):
        try:
            ff = self.font_var.get()
            fs = self.size_var.get()
            fc = self.color_var.get()
            self.preview_label.config(font=(ff, fs), fg=fc)
            self.color_preview.config(bg=fc)
        except Exception:
            pass

    def _apply(self):
        style = {
            "font_family": self.font_var.get(),
            "font_size": self.size_var.get(),
            "font_color": self.color_var.get(),
        }
        self.on_apply(style)
        self.destroy()


# ============================================================
# 主应用
# ============================================================
class DesktopNotesApp:
    """桌面笔记主应用"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.configure(bg=DEFAULT_BG_COLOR)

        # 数据管理
        self.data_mgr = NotesDataManager(DATA_FILE)

        # 当前选中日期
        self.current_date = date.today().isoformat()

        # 笔记组件字典
        self.note_widgets = {}

        self._setup_window()
        self._build_ui()
        self._load_notes_for_date(self.current_date)

    def _setup_window(self):
        """设置窗口位置和大小 - 右上角显示，支持位置记忆"""
        self.root.update_idletasks()
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()

        settings = self.data_mgr.get_settings()

        # 读取保存的窗口大小
        win_w = settings.get("window_width", APP_WIDTH)
        win_h = settings.get("window_height", APP_HEIGHT)

        # 读取保存的窗口位置，没有则默认右上角
        win_x = settings.get("window_x")
        win_y = settings.get("window_y")

        if win_x is None or win_y is None:
            # 默认右上角，留出任务栏空间
            win_x = screen_w - win_w - 20
            win_y = 40

        # 确保窗口在屏幕范围内
        win_x = max(0, min(win_x, screen_w - 100))
        win_y = max(0, min(win_y, screen_h - 100))

        self.root.geometry(f"{win_w}x{win_h}+{win_x}+{win_y}")
        self.root.minsize(280, 300)

        # 置顶设置
        self.always_on_top = settings.get("always_on_top", False)
        try:
            self.root.attributes("-topmost", self.always_on_top)
        except Exception:
            pass

        # 绑定窗口关闭事件，保存位置和大小
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        """构建主界面"""
        # 顶部工具栏
        toolbar = tk.Frame(self.root, bg="#f0f0f0", height=42)
        toolbar.pack(fill=tk.X)
        toolbar.pack_propagate(False)

        # 日期选择
        date_frame = tk.Frame(toolbar, bg="#f0f0f0")
        date_frame.pack(side=tk.LEFT, padx=10, pady=6)

        self.date_var = tk.StringVar(value=self.current_date)
        self.date_label = tk.Label(
            date_frame, textvariable=self.date_var,
            bg="#f0f0f0", fg="#333333",
            font=("Microsoft YaHei", 10, "bold"),
            cursor="hand2",
        )
        self.date_label.pack(side=tk.LEFT)
        self.date_label.bind("<Button-1>", self._show_date_picker)

        # 日期导航按钮
        nav_frame = tk.Frame(toolbar, bg="#f0f0f0")
        nav_frame.pack(side=tk.LEFT, padx=(0, 10))

        tk.Label(nav_frame, text="◀", bg="#f0f0f0", fg="#888", font=("Segoe UI", 8),
                 cursor="hand2").pack(side=tk.LEFT, padx=2)
        prev_btn = tk.Label(nav_frame, text="◀", bg="#f0f0f0", fg="#666", font=("Segoe UI", 9),
                            cursor="hand2")
        prev_btn.pack(side=tk.LEFT)
        prev_btn.bind("<Button-1>", self._prev_day)

        today_btn = tk.Label(nav_frame, text="今天", bg="#f0f0f0", fg=ACCENT_COLOR,
                             font=("Microsoft YaHei", 9), cursor="hand2")
        today_btn.pack(side=tk.LEFT, padx=6)
        today_btn.bind("<Button-1>", self._go_today)

        next_btn = tk.Label(nav_frame, text="▶", bg="#f0f0f0", fg="#666", font=("Segoe UI", 9),
                            cursor="hand2")
        next_btn.pack(side=tk.LEFT)
        next_btn.bind("<Button-1>", self._next_day)

        # 右侧按钮
        right_frame = tk.Frame(toolbar, bg="#f0f0f0")
        right_frame.pack(side=tk.RIGHT, padx=8)

        # 置顶按钮
        self.pin_btn = tk.Label(
            right_frame, text="📌", bg="#f0f0f0",
            fg=ACCENT_COLOR if self.always_on_top else "#999",
            font=("Segoe UI", 11), cursor="hand2", padx=6, pady=4
        )
        self.pin_btn.pack(side=tk.RIGHT)
        self.pin_btn.bind("<Button-1>", self._toggle_topmost)

        # 全局样式按钮
        self.global_style_btn = tk.Label(
            right_frame, text="🎨", bg="#f0f0f0", fg="#666",
            font=("Segoe UI", 12), cursor="hand2", padx=6, pady=4
        )
        self.global_style_btn.pack(side=tk.RIGHT)
        self.global_style_btn.bind("<Button-1>", self._show_global_style)

        # 添加笔记按钮
        self.add_btn = tk.Label(
            right_frame, text="＋ 新建", bg=ACCENT_COLOR, fg="white",
            font=("Microsoft YaHei", 9, "bold"), cursor="hand2", padx=10, pady=3
        )
        self.add_btn.pack(side=tk.RIGHT, padx=(6, 0))
        self.add_btn.bind("<Button-1>", self._add_note)

        # 分隔线
        tk.Frame(self.root, bg="#d0d0d0", height=1).pack(fill=tk.X)

        # 笔记列表区域（可滚动）
        list_container = tk.Frame(self.root, bg=DEFAULT_BG_COLOR)
        list_container.pack(fill=tk.BOTH, expand=True)

        # Canvas + Scrollbar 实现滚动
        self.canvas = tk.Canvas(list_container, bg=DEFAULT_BG_COLOR, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg=DEFAULT_BG_COLOR)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 绑定鼠标滚轮
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        # 底部状态栏
        self.status_bar = tk.Label(
            self.root, text="", anchor=tk.W,
            bg="#f0f0f0", fg="#888888",
            font=("Microsoft YaHei", 8), padx=10, pady=3
        )
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    def _on_canvas_configure(self, event):
        """Canvas大小变化时调整内部框架宽度"""
        self.canvas.itemconfig(self.canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        """鼠标滚轮滚动"""
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _load_notes_for_date(self, date_str):
        """加载指定日期的笔记"""
        # 清空现有笔记
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.note_widgets.clear()

        notes = self.data_mgr.get_notes_by_date(date_str)

        if not notes:
            # 空状态提示
            empty_frame = tk.Frame(self.scrollable_frame, bg=DEFAULT_BG_COLOR)
            empty_frame.pack(fill=tk.BOTH, expand=True, pady=60)

            tk.Label(
                empty_frame, text="📝", bg=DEFAULT_BG_COLOR, fg="#cccccc",
                font=("Segoe UI", 36)
            ).pack()
            tk.Label(
                empty_frame, text="暂无笔记", bg=DEFAULT_BG_COLOR, fg="#bbbbbb",
                font=("Microsoft YaHei", 11)
            ).pack(pady=(8, 4))
            tk.Label(
                empty_frame, text="点击右上角「新建」添加笔记", bg=DEFAULT_BG_COLOR, fg="#cccccc",
                font=("Microsoft YaHei", 9)
            ).pack()
        else:
            for note in notes:
                note_widget = CollapsibleNote(
                    self.scrollable_frame,
                    note,
                    on_update=self._on_note_update,
                    on_delete=self._on_note_delete,
                    on_style_click=self._show_note_style,
                )
                note_widget.pack(fill=tk.X, padx=8, pady=4)
                self.note_widgets[note["id"]] = note_widget

        # 更新状态栏
        count = len(notes)
        self.status_bar.config(text=f"{date_str}  ·  共 {count} 条笔记")

    def _add_note(self, event=None):
        """添加新笔记"""
        note = self.data_mgr.add_note(
            title=f"笔记 {len(self.data_mgr.get_notes_by_date(self.current_date)) + 1}",
            content="",
            date_str=self.current_date,
        )
        self._load_notes_for_date(self.current_date)

        # 自动展开新笔记并聚焦到标题
        if note["id"] in self.note_widgets:
            widget = self.note_widgets[note["id"]]
            if not widget.is_expanded:
                widget._toggle()
            widget.title_entry.focus_set()
            widget.title_entry.select_range(0, tk.END)

    def _on_note_update(self, note_id, **kwargs):
        """笔记更新回调"""
        self.data_mgr.update_note(note_id, **kwargs)

    def _on_note_delete(self, note_id):
        """笔记删除回调"""
        self.data_mgr.delete_note(note_id)
        self._load_notes_for_date(self.current_date)

    def _show_note_style(self, note_id):
        """显示单条笔记的样式设置"""
        note = None
        for n in self.data_mgr.data["notes"]:
            if n["id"] == note_id:
                note = n
                break
        if not note:
            return

        def apply_style(style):
            self.data_mgr.update_note(
                note_id,
                font_family=style["font_family"],
                font_size=style["font_size"],
                font_color=style["font_color"],
            )
            if note_id in self.note_widgets:
                self.note_widgets[note_id].update_style(
                    font_family=style["font_family"],
                    font_size=style["font_size"],
                    font_color=style["font_color"],
                )

        StyleDialog(self.root, note, apply_style, title="笔记文字样式")

    def _toggle_topmost(self, event=None):
        """切换窗口置顶状态"""
        self.always_on_top = not self.always_on_top
        try:
            self.root.attributes("-topmost", self.always_on_top)
            self.pin_btn.config(fg=ACCENT_COLOR if self.always_on_top else "#999")
            self.data_mgr.update_settings(always_on_top=self.always_on_top)
        except Exception as e:
            print(f"切换置顶失败: {e}")

    def _show_global_style(self, event=None):
        """显示全局默认样式设置"""
        settings = self.data_mgr.get_settings()
        current = {
            "font_family": settings["default_font"],
            "font_size": settings["default_size"],
            "font_color": settings["default_color"],
        }

        def apply_style(style):
            self.data_mgr.update_settings(
                default_font=style["font_family"],
                default_size=style["font_size"],
                default_color=style["font_color"],
            )
            messagebox.showinfo("已应用", "默认样式已更新，新建笔记将使用新样式。")

        StyleDialog(self.root, current, apply_style, title="默认文字样式")

    # ---- 日期导航 ----

    def _prev_day(self, event=None):
        self._change_date(days=-1)

    def _next_day(self, event=None):
        self._change_date(days=1)

    def _go_today(self, event=None):
        self.current_date = date.today().isoformat()
        self.date_var.set(self.current_date)
        self._load_notes_for_date(self.current_date)

    def _change_date(self, days=0):
        try:
            d = datetime.fromisoformat(self.current_date).date()
            from datetime import timedelta
            d += timedelta(days=days)
            self.current_date = d.isoformat()
            self.date_var.set(self.current_date)
            self._load_notes_for_date(self.current_date)
        except Exception as e:
            print(f"日期切换失败: {e}")

    def _show_date_picker(self, event=None):
        """显示日期选择器"""
        dialog = tk.Toplevel(self.root)
        dialog.title("选择日期")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        # 居中
        dialog.update_idletasks()
        px = self.root.winfo_rootx()
        py = self.root.winfo_rooty()
        pw = self.root.winfo_width()
        w = 280
        h = 260
        x = px + (pw - w) // 2
        y = py + 80
        dialog.geometry(f"{w}x{h}+{x}+{y}")

        # 解析当前日期
        current = datetime.fromisoformat(self.current_date)
        year_var = tk.IntVar(value=current.year)
        month_var = tk.IntVar(value=current.month)

        # 年月选择
        top_frame = tk.Frame(dialog)
        top_frame.pack(fill=tk.X, padx=10, pady=10)

        tk.Label(top_frame, text="年:").pack(side=tk.LEFT)
        year_spin = tk.Spinbox(top_frame, from_=2000, to=2100, textvariable=year_var, width=6)
        year_spin.pack(side=tk.LEFT, padx=(2, 10))

        tk.Label(top_frame, text="月:").pack(side=tk.LEFT)
        month_spin = tk.Spinbox(top_frame, from_=1, to=12, textvariable=month_var, width=4)
        month_spin.pack(side=tk.LEFT, padx=(2, 10))

        # 日历网格
        cal_frame = tk.Frame(dialog)
        cal_frame.pack(fill=tk.BOTH, expand=True, padx=10)

        day_buttons = []

        def render_calendar():
            for w in cal_frame.winfo_children():
                w.destroy()
            day_buttons.clear()

            # 星期标题
            weekdays = ["一", "二", "三", "四", "五", "六", "日"]
            for i, wd in enumerate(weekdays):
                lbl = tk.Label(cal_frame, text=wd, font=("Microsoft YaHei", 8), fg="#999")
                lbl.grid(row=0, column=i, padx=2, pady=2)

            import calendar
            cal = calendar.monthcalendar(year_var.get(), month_var.get())

            today = date.today()

            for week_idx, week in enumerate(cal):
                for day_idx, day in enumerate(week):
                    if day == 0:
                        continue
                    is_today = (date(year_var.get(), month_var.get(), day) == today)
                    is_selected = (date(year_var.get(), month_var.get(), day) ==
                                   datetime.fromisoformat(self.current_date).date())

                    btn_bg = ACCENT_COLOR if is_selected else ("#e8f4ff" if is_today else "#f5f5f5")
                    btn_fg = "white" if is_selected else (ACCENT_COLOR if is_today else "#333")
                    font_weight = "bold" if (is_today or is_selected) else "normal"

                    btn = tk.Label(
                        cal_frame, text=str(day), width=3, height=1,
                        bg=btn_bg, fg=btn_fg,
                        font=("Microsoft YaHei", 9, font_weight),
                        cursor="hand2",
                    )
                    btn.grid(row=week_idx + 1, column=day_idx, padx=2, pady=2)

                    def make_select(d=day):
                        def select(e=None):
                            selected = date(year_var.get(), month_var.get(), d)
                            self.current_date = selected.isoformat()
                            self.date_var.set(self.current_date)
                            self._load_notes_for_date(self.current_date)
                            dialog.destroy()
                        return select

                    btn.bind("<Button-1>", make_select(day))
                    day_buttons.append(btn)

        render_calendar()

        year_spin.config(command=render_calendar)
        month_spin.config(command=render_calendar)

        # 底部按钮
        btn_frame = tk.Frame(dialog)
        btn_frame.pack(fill=tk.X, pady=10, padx=10)

        tk.Button(btn_frame, text="取消", command=dialog.destroy, width=8).pack(side=tk.RIGHT)
        tk.Button(btn_frame, text="今天", command=lambda: (
            self._go_today(), dialog.destroy()
        ), width=8).pack(side=tk.RIGHT, padx=(0, 6))

    def _on_close(self):
        """窗口关闭时保存位置和大小"""
        try:
            # 获取窗口位置和大小
            geo = self.root.geometry()
            # 格式: WxH+X+Y
            size_pos = geo.split("+")
            size = size_pos[0].split("x")
            w = int(size[0])
            h = int(size[1])
            x = int(size_pos[1])
            y = int(size_pos[2])

            self.data_mgr.update_settings(
                window_x=x,
                window_y=y,
                window_width=w,
                window_height=h,
            )
        except Exception as e:
            print(f"保存窗口位置失败: {e}")
        finally:
            self.root.destroy()

    def run(self):
        """启动应用"""
        self.root.mainloop()


# ============================================================
# 入口
# ============================================================
if __name__ == "__main__":
    app = DesktopNotesApp()
    app.run()
