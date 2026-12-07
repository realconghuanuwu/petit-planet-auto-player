"""
Lightweight Auto-Play Music Tool for 7-note in-game instruments (A S D F J K L).
Pure Python standard library (tkinter + ctypes). No pip installs required.
"""

import json
import os
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from midi_parser import KEY_ORDER, inspect_midi_tracks, parse_midi, parse_text_tab
from win_input import (
    VK_ESCAPE,
    VK_F9,
    VK_F10,
    VK_LBUTTON,
    click_at,
    get_cursor_pos,
    is_admin,
    is_vk_pressed,
    press_key,
)

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
NOTE_LABELS = ["1 (A)", "2 (S)", "3 (D)", "4 (F)", "5 (J)", "6 (K)", "7 (L)"]


class AutoPlayerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Auto Music Player (7 Phím)")
        self.root.geometry("460x470")
        self.root.resizable(False, False)
        self.root.configure(bg="#1e1e2e")

        self.file_path: str | None = None
        self.tracks: list[dict] = []
        self.notes: list[tuple[float, str]] = []
        self.click_positions: dict[str, list[int]] = self._load_config()

        self.is_playing = False
        self.is_paused = False
        self.stop_flag = False
        self.play_thread: threading.Thread | None = None
        self.calibrating = False

        self._f9_was_down = False
        self._f10_was_down = False

        self._build_ui()
        self._poll_hotkeys()

    def _load_config(self) -> dict[str, list[int]]:
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return data.get("click_positions", {})
            except Exception:
                pass
        return {}

    def _save_config(self) -> None:
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump({"click_positions": self.click_positions}, f, indent=2)
        except Exception:
            pass

    def _build_ui(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground="#2b2b3d", background="#2b2b3d", foreground="#f8f8f2")
        style.configure("Horizontal.TProgressbar", troughcolor="#2b2b3d", background="#89b4fa")

        bg = "#1e1e2e"
        card = "#28283c"
        fg = "#f4f4f8"
        muted = "#a6adc8"

        # Header
        top = tk.Frame(self.root, bg=bg)
        top.pack(fill="x", padx=16, pady=(12, 6))

        tk.Label(
            top, text="Auto Music Player", font=("Segoe UI", 14, "bold"), bg=bg, fg="#89b4fa"
        ).pack(side="left")

        self.topmost_var = tk.BooleanVar(value=True)
        self.root.attributes("-topmost", True)
        tk.Checkbutton(
            top,
            text="Luôn hiện trên cùng",
            variable=self.topmost_var,
            command=lambda: self.root.attributes("-topmost", self.topmost_var.get()),
            bg=bg,
            fg=muted,
            selectcolor=card,
            activebackground=bg,
            activeforeground=fg,
            font=("Segoe UI", 9),
        ).pack(side="right")

        # File card
        f_card = tk.Frame(self.root, bg=card, padx=12, pady=10)
        f_card.pack(fill="x", padx=16, pady=6)

        row1 = tk.Frame(f_card, bg=card)
        row1.pack(fill="x")

        tk.Button(
            row1,
            text="Chọn file (.mid / .txt / .md)",
            command=self.choose_file,
            bg="#89b4fa",
            fg="#11111b",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side="left")

        self.file_label = tk.Label(
            row1, text="Chưa chọn file", bg=card, fg=muted, font=("Segoe UI", 9), anchor="w"
        )
        self.file_label.pack(side="left", padx=(10, 0), fill="x", expand=True)

        # Track selector (shown for MIDI)
        self.track_frame = tk.Frame(f_card, bg=card)
        tk.Label(self.track_frame, text="Chọn âm chính:", bg=card, fg=muted, font=("Segoe UI", 9)).pack(
            side="left"
        )
        self.track_var = tk.StringVar()
        self.track_combo = ttk.Combobox(
            self.track_frame, textvariable=self.track_var, state="readonly", width=34
        )
        self.track_combo.pack(side="left", padx=(8, 0), fill="x", expand=True)
        self.track_combo.bind("<<ComboboxSelected>>", lambda _e: self._reload_current_file())

        self.info_label = tk.Label(
            f_card, text="Hỗ trợ file MIDI (.mid) và file tab chữ (.txt, .md)", bg=card, fg=muted, font=("Segoe UI", 8)
        )
        self.info_label.pack(anchor="w", pady=(6, 0))

        # Mode card
        m_card = tk.Frame(self.root, bg=card, padx=12, pady=10)
        m_card.pack(fill="x", padx=16, pady=6)

        tk.Label(m_card, text="Cách chơi trong game:", bg=card, fg=fg, font=("Segoe UI", 9, "bold")).pack(
            anchor="w"
        )

        self.mode_var = tk.StringVar(value="key")
        mrow = tk.Frame(m_card, bg=card)
        mrow.pack(fill="x", pady=(4, 0))

        tk.Radiobutton(
            mrow,
            text="Bấm phím (A S D F J K L)",
            variable=self.mode_var,
            value="key",
            bg=card,
            fg=fg,
            selectcolor=bg,
            activebackground=card,
            activeforeground=fg,
            font=("Segoe UI", 9),
        ).pack(side="left")

        tk.Radiobutton(
            mrow,
            text="Click chuột 7 nốt",
            variable=self.mode_var,
            value="click",
            bg=card,
            fg=fg,
            selectcolor=bg,
            activebackground=card,
            activeforeground=fg,
            font=("Segoe UI", 9),
        ).pack(side="left", padx=(16, 0))

        crow = tk.Frame(m_card, bg=card)
        crow.pack(fill="x", pady=(6, 0))

        self.cal_btn = tk.Button(
            crow,
            text="Chấm vị trí 7 nốt trên màn hình",
            command=self.start_calibration,
            bg="#45475a",
            fg=fg,
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            padx=8,
            pady=3,
            cursor="hand2",
        )
        self.cal_btn.pack(side="left")

        self.cal_status = tk.Label(crow, text=self._cal_status_text(), bg=card, fg=muted, font=("Segoe UI", 8))
        self.cal_status.pack(side="left", padx=(8, 0))

        # Speed & Delay card
        s_card = tk.Frame(self.root, bg=card, padx=12, pady=10)
        s_card.pack(fill="x", padx=16, pady=6)

        srow = tk.Frame(s_card, bg=card)
        srow.pack(fill="x")
        self.speed_var = tk.DoubleVar(value=1.0)
        self.speed_label = tk.Label(srow, text="Tốc độ: 1.00x", bg=card, fg=fg, font=("Segoe UI", 9))
        self.speed_label.pack(side="left")

        tk.Scale(
            srow,
            from_=0.5,
            to=2.0,
            resolution=0.05,
            orient="horizontal",
            variable=self.speed_var,
            showvalue=False,
            bg=card,
            fg=fg,
            highlightthickness=0,
            troughcolor="#45475a",
            activebackground="#89b4fa",
            command=lambda v: self.speed_label.config(text=f"Tốc độ: {float(v):.2f}x"),
        ).pack(side="right", fill="x", expand=True, padx=(12, 0))

        drow = tk.Frame(s_card, bg=card)
        drow.pack(fill="x", pady=(6, 0))
        tk.Label(drow, text="Đếm ngược trước khi đánh (giây):", bg=card, fg=muted, font=("Segoe UI", 9)).pack(
            side="left"
        )
        self.delay_var = tk.IntVar(value=3)
        tk.Spinbox(
            drow,
            from_=0,
            to=10,
            textvariable=self.delay_var,
            width=4,
            bg="#1e1e2e",
            fg=fg,
            buttonbackground="#45475a",
            relief="flat",
        ).pack(side="right")

        # Controls
        btn_frame = tk.Frame(self.root, bg=bg)
        btn_frame.pack(fill="x", padx=16, pady=(8, 4))

        self.play_btn = tk.Button(
            btn_frame,
            text="▶ Bắt đầu / Tạm dừng (F9)",
            command=self.toggle_play,
            bg="#a6e3a1",
            fg="#11111b",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            pady=7,
            cursor="hand2",
        )
        self.play_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.stop_btn = tk.Button(
            btn_frame,
            text="■ Dừng (F10)",
            command=self.stop_play,
            bg="#f38ba8",
            fg="#11111b",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            pady=7,
            width=13,
            cursor="hand2",
        )
        self.stop_btn.pack(side="right")

        # Progress & Status
        self.progress = ttk.Progressbar(self.root, mode="determinate", maximum=100)
        self.progress.pack(fill="x", padx=16, pady=(6, 4))

        self.status_label = tk.Label(
            self.root, text="Sẵn sàng — Chọn file rồi bấm F9", bg=bg, fg="#cdd6f4", font=("Segoe UI", 9)
        )
        self.status_label.pack(pady=(2, 2))

        admin_txt = (
            "✓ Đang chạy quyền Admin"
            if is_admin()
            else "⚠ Chưa chạy quyền Admin (dùng run_as_admin.bat nếu game không nhận phím)"
        )
        admin_col = "#a6e3a1" if is_admin() else "#f9e2af"
        tk.Label(self.root, text=admin_txt, bg=bg, fg=admin_col, font=("Segoe UI", 8)).pack(pady=(2, 8))

    def _cal_status_text(self) -> str:
        if len(self.click_positions) == 7:
            return "✓ Đã lưu đủ 7 nốt"
        return f"Chưa chấm ({len(self.click_positions)}/7)"

    def choose_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Chọn file nhạc",
            filetypes=[("File nhạc MIDI / Tab", "*.mid *.midi *.txt *.md"), ("Tất cả", "*.*")],
        )
        if not path:
            return

        self.stop_play()
        self.file_path = path
        self.file_label.config(text=os.path.basename(path), fg="#f4f4f8")

        ext = os.path.splitext(path)[1].lower()
        if ext in (".mid", ".midi"):
            try:
                self.tracks = inspect_midi_tracks(path)
                if not self.tracks:
                    messagebox.showwarning("Thông báo", "File MIDI này không có nốt nhạc nào.")
                    return
                labels = [t["label"] for t in self.tracks]
                self.track_combo["values"] = labels
                # Pick highest average pitch track as default main melody
                best_i = max(range(len(self.tracks)), key=lambda i: self.tracks[i]["avg_pitch"])
                self.track_combo.current(best_i)
                self.track_frame.pack(fill="x", pady=(8, 0))
            except Exception as e:
                messagebox.showerror("Lỗi đọc file", str(e))
                return
        else:
            self.tracks = []
            self.track_frame.pack_forget()

        self._reload_current_file()

    def _reload_current_file(self) -> None:
        if not self.file_path:
            return
        ext = os.path.splitext(self.file_path)[1].lower()
        try:
            if ext in (".mid", ".midi"):
                sel = self.track_combo.current()
                t_idx = self.tracks[sel]["index"] if 0 <= sel < len(self.tracks) else None
                self.notes = parse_midi(self.file_path, track_index=t_idx, melody_only=True)
            else:
                self.notes = parse_text_tab(self.file_path)

            if not self.notes:
                self.info_label.config(text="Không tìm thấy nốt nhạc hợp lệ trong file.")
                return

            dur = self.notes[-1][0]
            self.info_label.config(text=f"Đã nạp: {len(self.notes)} nốt · Thời lượng gốc ~{dur:.1f} giây")
            self.status_label.config(text="Sẵn sàng — Bấm F9 rồi click vào cửa sổ game!")
            self.progress["value"] = 0
        except Exception as e:
            messagebox.showerror("Lỗi", str(e))

    def start_calibration(self) -> None:
        if self.calibrating or self.is_playing:
            return
        self.calibrating = True
        self.mode_var.set("click")
        threading.Thread(target=self._calibrate_worker, daemon=True).start()

    def _calibrate_worker(self) -> None:
        new_pos: dict[str, list[int]] = {}
        try:
            # Wait for current click release
            while is_vk_pressed(VK_LBUTTON):
                time.sleep(0.02)

            for key, label in zip(KEY_ORDER, NOTE_LABELS):
                self._set_status(f"Hãy click chuột trái vào nốt {label} trong game... (ESC để hủy)")
                while True:
                    if is_vk_pressed(VK_ESCAPE):
                        self._set_status("Đã hủy chấm vị trí.")
                        return
                    if is_vk_pressed(VK_LBUTTON):
                        x, y = get_cursor_pos()
                        new_pos[key] = [x, y]
                        while is_vk_pressed(VK_LBUTTON):
                            time.sleep(0.02)
                        time.sleep(0.15)
                        break
                    time.sleep(0.02)

            self.click_positions = new_pos
            self._save_config()
            self.root.after(0, lambda: self.cal_status.config(text=self._cal_status_text()))
            self._set_status("✓ Đã lưu xong 7 vị trí nốt nhạc!")
        finally:
            self.calibrating = False

    def toggle_play(self) -> None:
        if self.calibrating:
            return
        if not self.notes:
            self._set_status("Bạn chưa chọn file nhạc!")
            return
        if self.mode_var.get() == "click" and len(self.click_positions) < 7:
            self._set_status("Bạn chưa chấm đủ 7 vị trí nốt! Hãy bấm 'Chấm vị trí 7 nốt'.")
            return

        if not self.is_playing:
            self.is_playing = True
            self.is_paused = False
            self.stop_flag = False
            self.play_thread = threading.Thread(target=self._play_worker, daemon=True)
            self.play_thread.start()
        else:
            self.is_paused = not self.is_paused
            self._set_status("⏸ Đang tạm dừng (bấm F9 để tiếp tục)" if self.is_paused else "▶ Đang phát...")

    def stop_play(self) -> None:
        self.stop_flag = True
        self.is_paused = False
        self.is_playing = False
        self.progress["value"] = 0
        if self.notes:
            self._set_status("Đã dừng — Bấm F9 để phát lại")

    def _play_worker(self) -> None:
        try:
            delay = max(0, int(self.delay_var.get()))
            for sec in range(delay, 0, -1):
                if self.stop_flag:
                    return
                self._set_status(f"Click vào cửa sổ game ngay! Bắt đầu sau {sec}s...")
                time.sleep(1.0)

            total = len(self.notes)
            mode = self.mode_var.get()
            start_wall = time.perf_counter()
            paused_total = 0.0
            last_note_t = 0.0
            elapsed_song = 0.0

            for idx, (note_t, key) in enumerate(self.notes):
                if self.stop_flag:
                    return

                # Calculate scaled wait since previous note
                speed = max(0.25, float(self.speed_var.get()))
                dt_song = note_t - last_note_t
                last_note_t = note_t
                elapsed_song += dt_song / speed
                target_wall = start_wall + paused_total + elapsed_song

                while True:
                    if self.stop_flag:
                        return
                    if self.is_paused:
                        p0 = time.perf_counter()
                        while self.is_paused and not self.stop_flag:
                            time.sleep(0.03)
                        paused_total += time.perf_counter() - p0
                        target_wall = start_wall + paused_total + elapsed_song
                        continue
                    rem = target_wall - time.perf_counter()
                    if rem <= 0:
                        break
                    time.sleep(min(rem, 0.01))

                if self.stop_flag:
                    return

                if mode == "click":
                    x, y = self.click_positions[key]
                    click_at(x, y)
                else:
                    press_key(key)

                pct = (idx + 1) * 100.0 / total
                self.root.after(0, lambda p=pct, k=key, i=idx + 1: self._update_progress(p, k, i, total))

            self._set_status("✓ Đã phát xong bài!")
        finally:
            self.is_playing = False
            self.is_paused = False

    def _update_progress(self, pct: float, key: str, idx: int, total: int) -> None:
        self.progress["value"] = pct
        self.status_label.config(text=f"▶ Đang gõ: [ {key} ]   ({idx}/{total})")

    def _set_status(self, text: str) -> None:
        self.root.after(0, lambda: self.status_label.config(text=text))

    def _poll_hotkeys(self) -> None:
        f9 = is_vk_pressed(VK_F9)
        f10 = is_vk_pressed(VK_F10)

        if f9 and not self._f9_was_down:
            self.toggle_play()
        if f10 and not self._f10_was_down:
            self.stop_play()

        self._f9_was_down = f9
        self._f10_was_down = f10
        self.root.after(40, self._poll_hotkeys)


def main() -> None:
    root = tk.Tk()
    AutoPlayerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
