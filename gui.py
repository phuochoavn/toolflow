"""
Google Flow Automation — Giao diện Tkinter Dark Theme
Chức năng:
  1. Chọn thư mục ảnh → Hiển thị danh sách
  2. Bắt đầu automation → Chạy trên background thread
  3. Log realtime hiển thị tiến trình
"""
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from typing import List

import config


class GoogleFlowGUI:
    """Giao diện desktop dark-theme cho Google Flow Automation."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Google Flow — Tạo Ảnh & Video AI Tự Động")
        self.root.geometry("720x650")
        self.root.resizable(True, True)
        self.root.minsize(600, 500)

        # State
        self.image_paths: List[str] = []
        self.is_running = False
        self.automation = None
        self.automation_thread = None

        # Dark theme colors
        self.c = {
            "bg": "#1a1a2e",
            "surface": "#16213e",
            "surface2": "#0f3460",
            "accent": "#e94560",
            "accent_hover": "#ff6b6b",
            "text": "#eaeaea",
            "text_dim": "#a0a0b0",
            "success": "#00d2ff",
            "border": "#2a2a4a",
        }

        self.root.configure(bg=self.c["bg"])

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------
    # UI Layout
    # ------------------------------------------------------------------
    def _build_ui(self):
        c = self.c

        # ---- Header ----
        header_frame = tk.Frame(self.root, bg=c["bg"], pady=12)
        header_frame.pack(fill=tk.X)

        tk.Label(
            header_frame,
            text="🎬 Google Flow Automation",
            font=("Segoe UI", 20, "bold"),
            bg=c["bg"],
            fg=c["text"],
        ).pack()

        tk.Label(
            header_frame,
            text="Ảnh gốc → Ảnh AI → Video AI → Tải xuống",
            font=("Segoe UI", 10),
            bg=c["bg"],
            fg=c["text_dim"],
        ).pack()

        # ---- Folder Selection ----
        folder_frame = tk.Frame(self.root, bg=c["surface"], padx=16, pady=12)
        folder_frame.pack(fill=tk.X, padx=16, pady=(8, 4))

        tk.Label(
            folder_frame,
            text="📁 Thư mục chứa ảnh:",
            font=("Segoe UI", 11, "bold"),
            bg=c["surface"],
            fg=c["text"],
        ).pack(anchor=tk.W)

        path_row = tk.Frame(folder_frame, bg=c["surface"])
        path_row.pack(fill=tk.X, pady=(6, 0))

        self.path_var = tk.StringVar(value="Chưa chọn thư mục...")
        self.path_label = tk.Label(
            path_row,
            textvariable=self.path_var,
            font=("Consolas", 10),
            bg=c["surface2"],
            fg=c["success"],
            anchor=tk.W,
            padx=8,
            pady=4,
        )
        self.path_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.btn_select = tk.Button(
            path_row,
            text="📂 Chọn Thư Mục",
            font=("Segoe UI", 10, "bold"),
            bg=c["accent"],
            fg="white",
            activebackground=c["accent_hover"],
            activeforeground="white",
            relief=tk.FLAT,
            padx=14,
            pady=4,
            cursor="hand2",
            command=self._select_folder,
        )
        self.btn_select.pack(side=tk.RIGHT, padx=(8, 0))

        # ---- Image List ----
        list_frame = tk.Frame(self.root, bg=c["surface"], padx=16, pady=10)
        list_frame.pack(fill=tk.BOTH, expand=False, padx=16, pady=4)

        list_header = tk.Frame(list_frame, bg=c["surface"])
        list_header.pack(fill=tk.X)

        tk.Label(
            list_header,
            text="🖼 Danh sách ảnh:",
            font=("Segoe UI", 11, "bold"),
            bg=c["surface"],
            fg=c["text"],
        ).pack(side=tk.LEFT)

        self.count_label = tk.Label(
            list_header,
            text="0 ảnh",
            font=("Segoe UI", 10),
            bg=c["surface"],
            fg=c["text_dim"],
        )
        self.count_label.pack(side=tk.RIGHT)

        self.image_listbox = tk.Listbox(
            list_frame,
            height=5,
            font=("Consolas", 9),
            bg=c["surface2"],
            fg=c["text"],
            selectbackground=c["accent"],
            selectforeground="white",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightcolor=c["border"],
        )
        self.image_listbox.pack(fill=tk.X, pady=(6, 0))

        # ---- Submit / Stop Buttons ----
        btn_frame = tk.Frame(self.root, bg=c["bg"], pady=8)
        btn_frame.pack(fill=tk.X, padx=16)

        self.btn_start = tk.Button(
            btn_frame,
            text="▶  BẮT ĐẦU",
            font=("Segoe UI", 13, "bold"),
            bg=c["accent"],
            fg="white",
            activebackground=c["accent_hover"],
            activeforeground="white",
            relief=tk.FLAT,
            padx=24,
            pady=8,
            cursor="hand2",
            command=self._start_automation,
        )
        self.btn_start.pack(fill=tk.X)

        self.btn_stop = tk.Button(
            btn_frame,
            text="⛔  DỪNG",
            font=("Segoe UI", 12, "bold"),
            bg="#c0392b",
            fg="white",
            activebackground="#e74c3c",
            activeforeground="white",
            relief=tk.FLAT,
            padx=24,
            pady=6,
            cursor="hand2",
            command=self._stop_automation,
        )
        # Hidden initially — shown only when running
        self.btn_stop.pack(fill=tk.X, pady=(6, 0))
        self.btn_stop.pack_forget()

        # ---- Log Area ----
        log_frame = tk.Frame(self.root, bg=c["surface"], padx=16, pady=10)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=(4, 16))

        tk.Label(
            log_frame,
            text="📋 Nhật ký hoạt động:",
            font=("Segoe UI", 11, "bold"),
            bg=c["surface"],
            fg=c["text"],
        ).pack(anchor=tk.W)

        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            height=10,
            font=("Consolas", 9),
            bg="#0d1117",
            fg="#c9d1d9",
            insertbackground=c["text"],
            relief=tk.FLAT,
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        # ---- Status Bar ----
        self.status_var = tk.StringVar(value="Sẵn sàng")
        tk.Label(
            self.root,
            textvariable=self.status_var,
            font=("Segoe UI", 9),
            bg=c["border"],
            fg=c["text_dim"],
            anchor=tk.W,
            padx=10,
            pady=3,
        ).pack(fill=tk.X, side=tk.BOTTOM)

    # ------------------------------------------------------------------
    # Folder Selection
    # ------------------------------------------------------------------
    def _select_folder(self):
        """Mở dialog chọn thư mục (với fix topmost cho Windows)."""
        # Fix Windows focus issue
        self.root.attributes("-topmost", True)
        self.root.update()

        folder = filedialog.askdirectory(
            title="Chọn thư mục chứa ảnh sản phẩm",
            initialdir=r"D:\ToolFlow\Images",
            parent=self.root,
        )

        # Restore focus
        self.root.attributes("-topmost", False)
        self.root.lift()
        self.root.focus_force()

        if not folder:
            return

        # Quét ảnh trong thư mục
        self.image_paths = []
        for fname in sorted(os.listdir(folder)):
            ext = os.path.splitext(fname)[1].lower()
            if ext in config.IMAGE_EXTENSIONS:
                self.image_paths.append(os.path.join(folder, fname))

        # Cập nhật UI
        self.path_var.set(folder)
        self.image_listbox.delete(0, tk.END)
        for p in self.image_paths:
            self.image_listbox.insert(tk.END, f"  📷 {os.path.basename(p)}")

        count = len(self.image_paths)
        self.count_label.config(text=f"{count} ảnh")
        self.status_var.set(f"Đã tìm {count} ảnh trong thư mục.")
        self._append_log(f"📁 Đã chọn thư mục: {folder}")
        self._append_log(f"   Tìm thấy {count} ảnh.")

    # ------------------------------------------------------------------
    # Automation Control
    # ------------------------------------------------------------------
    def _start_automation(self):
        """Bắt đầu automation trên background thread."""
        if self.is_running:
            messagebox.showwarning("Đang chạy", "Automation đang chạy, vui lòng chờ.", parent=self.root)
            return

        if not self.image_paths:
            messagebox.showwarning(
                "Chưa chọn ảnh",
                "Vui lòng chọn thư mục chứa ảnh trước khi bắt đầu!",
                parent=self.root,
            )
            return

        self.is_running = True
        self.btn_start.config(text="⏳ Đang chạy...", bg=self.c["surface2"], state=tk.DISABLED)
        self.btn_select.config(state=tk.DISABLED)
        self.btn_stop.pack(fill=tk.X, pady=(6, 0))  # Show stop button
        self.status_var.set("Đang chạy automation...")

        self.automation_thread = threading.Thread(target=self._run_automation, daemon=True)
        self.automation_thread.start()

    def _run_automation(self):
        """Logic chạy trên background thread."""
        from automation import GoogleFlowAutomation

        def on_status(msg):
            self.root.after(0, self._append_log, msg)

        try:
            self.automation = GoogleFlowAutomation(on_status=on_status)
            self.automation.process_batch(self.image_paths)
        except Exception as e:
            self.root.after(0, self._append_log, f"✗ Lỗi: {str(e)}")
        finally:
            self.root.after(0, self._on_automation_done)

    def _stop_automation(self):
        """Dừng automation đang chạy."""
        if self.automation:
            self._append_log("⛔ Đang dừng automation theo yêu cầu...")
            self.automation.stop()
            self.btn_stop.config(state=tk.DISABLED, text="⏳ Đang dừng...")

    def _on_automation_done(self):
        """Khôi phục trạng thái UI sau khi chạy xong."""
        self.is_running = False
        self.btn_start.config(text="▶  BẮT ĐẦU", bg=self.c["accent"], state=tk.NORMAL)
        self.btn_select.config(state=tk.NORMAL)
        self.btn_stop.pack_forget()  # Hide stop button
        self.btn_stop.config(state=tk.NORMAL, text="⛔  DỪNG")  # Reset for next run
        self.status_var.set("Hoàn thành!")
        self.automation = None

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------
    def _append_log(self, message: str):
        """Thread-safe log update."""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    # ------------------------------------------------------------------
    # Close
    # ------------------------------------------------------------------
    def _on_close(self):
        """Dọn dẹp khi đóng cửa sổ."""
        if self.automation:
            self.automation.stop()
        self.root.destroy()

    # ------------------------------------------------------------------
    # Run
    # ------------------------------------------------------------------
    def run(self):
        """Khởi động GUI mainloop."""
        self.root.mainloop()
