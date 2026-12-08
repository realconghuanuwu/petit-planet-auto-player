"""
Lightweight Auto-Play Music Tool for 7-note in-game instruments (A S D F J K L).
Pure Python standard library (tkinter + ctypes). No pip installs required.
"""

import json
import os
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from audio_preview import AudioPreviewPlayer, render_preview_wav
from midi_parser import KEY_ORDER, inspect_midi_tracks, parse_midi, shape_performance
from platform_input import (
    VK_ESCAPE,
    VK_F9,
    VK_F10,
    VK_LBUTTON,
    get_cursor_pos,
    is_admin,
    is_vk_pressed,
    key_down,
    key_up,
    mouse_down_at,
    mouse_up,
)


def _get_config_path() -> str:
    if getattr(sys, "frozen", False):
        if sys.platform == "win32":
            base = os.environ.get("APPDATA", os.path.expanduser("~"))
        elif sys.platform == "darwin":
            base = os.path.join(os.path.expanduser("~"), "Library", "Application Support")
        else:
            base = os.path.join(os.path.expanduser("~"), ".config")
        return os.path.join(base, "PetitPlanet-MidiPlayer", "config.json")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
MIDI_DIR = os.path.join(BASE_DIR, "midi")
CONFIG_PATH = _get_config_path()
NOTE_LABELS = ["1 (A)", "2 (S)", "3 (D)", "4 (F)", "5 (J)", "6 (K)", "7 (L)"]

STRINGS = {
    "vi": {
        "title": "PetitPlanet-MidiPlayer",
        "pin_on": "📌 Luôn nổi",
        "pin_off": "📌 Ghim: Tắt",
        "choose_btn": "📂 Upload",
        "library_label": "🎼 Có sẵn:",
        "library_hint": "Chọn bài trong thư mục midi...",
        "no_builtin": "Không có file trong thư mục midi/",
        "no_file": "Chưa chọn file nhạc",
        "midi_hint": "Hỗ trợ file MIDI (.mid, .midi)",
        "preview": "Preview",
        "stop_preview": "Stop",
        "play_btn": "▶ Bắt đầu (F9)",
        "pause_btn": "⏸ Tạm dừng (F9)",
        "resume_btn": "▶ Tiếp tục (F9)",
        "stop_btn": "■ Dừng (F10)",
        "ready_hint": "Sẵn sàng — Chọn bài rồi bấm F9 ✨",
        "ready_loaded": "Sẵn sàng — Bấm F9 rồi click vào game! ✨",
        "adv_closed": "⚙ Nâng cao (Advanced)  ▸",
        "adv_open": "⚙ Nâng cao (Advanced)  ▾",
        "play_mode": "Cách chơi trong game",
        "mode_key": "Bấm phím (A S D F J K L)",
        "mode_click": "Click 7 nốt",
        "cal_btn": "🎯 Chấm vị trí 7 nốt",
        "cal_done": "✓ Đã lưu 7 nốt",
        "cal_pending": "Chưa chấm ({n}/7)",
        "speed": "Tốc độ: {v:.2f}x",
        "sustain_opt": "Giữ nốt kéo dài (Sustain)",
        "humanize_opt": "Chơi mượt tự nhiên (Humanize)",
        "delay": "Đếm ngược trước khi đánh (giây):",
        "midi_track": "Âm chính (MIDI):",
        "no_midi": "Chưa chọn file MIDI",
        "admin_ok": "✓ Đang chạy quyền Admin",
        "admin_warn": "⚠ Chưa chạy quyền Admin (dùng run.bat nếu game không nhận phím)",
        "dlg_pick_title": "Chọn file nhạc MIDI",
        "dlg_midi_type": "File nhạc MIDI",
        "notice": "Thông báo",
        "err_title": "Lỗi",
        "err_read": "Lỗi đọc file",
        "err_preview": "Lỗi nghe thử",
        "only_midi": "Chỉ hỗ trợ file MIDI (.mid, .midi).",
        "empty_midi": "File MIDI này không có nốt nhạc nào.",
        "no_notes": "Không tìm thấy nốt nhạc hợp lệ trong file.",
        "loaded_info": "Đã nạp {n} nốt · Thời lượng ~{dur}",
        "cal_step": "Click chuột trái vào nốt {label} trong game... (ESC hủy)",
        "cal_cancel": "Đã hủy chấm vị trí.",
        "cal_saved": "✓ Đã lưu xong 7 vị trí nốt nhạc!",
        "no_song_err": "Bạn chưa chọn file nhạc!",
        "no_song_preview": "Bạn chưa chọn file nhạc để nghe thử!",
        "need_7_notes": "Chưa chấm đủ 7 nốt! Mở 'Nâng cao' để chấm vị trí.",
        "paused": "⏸ Đang tạm dừng (F9 để tiếp tục)",
        "playing": "▶ Đang phát...",
        "stopped": "Đã dừng — Bấm F9 để phát lại",
        "preview_stopped": "Đã tắt nghe thử.",
        "preview_prep": "🎧 Đang tạo bản nghe thử Flute...",
        "preview_playing": "🎧 Đang nghe thử · {elapsed} / {total}",
        "preview_done": "✓ Đã nghe thử xong! ♪",
        "countdown": "Click vào game ngay! Bắt đầu sau {sec}s...",
        "finished": "✓ Đã phát xong bài! ♪",
        "hitting": "♪ Đang gõ: [ {key} ] · {idx}/{total} ({pct:.0f}%)",
    },
    "en": {
        "title": "PetitPlanet-MidiPlayer",
        "pin_on": "📌 On Top",
        "pin_off": "📌 Pin: Off",
        "choose_btn": "📂 Upload",
        "library_label": "🎼 Built-in:",
        "library_hint": "Pick a built-in MIDI...",
        "no_builtin": "No files in midi/ folder",
        "no_file": "No MIDI selected",
        "midi_hint": "Supports MIDI files (.mid, .midi)",
        "preview": "Preview",
        "stop_preview": "Stop",
        "play_btn": "▶ Start (F9)",
        "pause_btn": "⏸ Pause (F9)",
        "resume_btn": "▶ Resume (F9)",
        "stop_btn": "■ Stop (F10)",
        "ready_hint": "Ready — Pick a MIDI and press F9 ✨",
        "ready_loaded": "Ready — Press F9 then click the game! ✨",
        "adv_closed": "⚙ Advanced  ▸",
        "adv_open": "⚙ Advanced  ▾",
        "play_mode": "Input mode in game",
        "mode_key": "Key press (A S D F J K L)",
        "mode_click": "Click 7 notes",
        "cal_btn": "🎯 Calibrate 7 notes",
        "cal_done": "✓ 7 notes saved",
        "cal_pending": "Not set ({n}/7)",
        "speed": "Speed: {v:.2f}x",
        "sustain_opt": "Hold long notes (Sustain)",
        "humanize_opt": "Natural feel (Humanize)",
        "delay": "Countdown before start (sec):",
        "midi_track": "Main Track (MIDI):",
        "no_midi": "No MIDI loaded",
        "admin_ok": "✓ Running as Administrator",
        "admin_warn": "⚠ Not Admin (use run.bat if game ignores keys)",
        "dlg_pick_title": "Select MIDI File",
        "dlg_midi_type": "MIDI Music File",
        "notice": "Notice",
        "err_title": "Error",
        "err_read": "Read Error",
        "err_preview": "Preview Error",
        "only_midi": "Only MIDI files (.mid, .midi) are supported.",
        "empty_midi": "This MIDI file contains no notes.",
        "no_notes": "No valid notes found in this file.",
        "loaded_info": "Loaded {n} notes · Duration ~{dur}",
        "cal_step": "Left-click note {label} in game... (ESC to cancel)",
        "cal_cancel": "Calibration cancelled.",
        "cal_saved": "✓ Saved all 7 note positions!",
        "no_song_err": "Please select a MIDI file first!",
        "no_song_preview": "Please select a MIDI file to preview!",
        "need_7_notes": "Calibrate all 7 notes first in 'Advanced'!",
        "paused": "⏸ Paused (press F9 to resume)",
        "playing": "▶ Playing...",
        "stopped": "Stopped — Press F9 to play again",
        "preview_stopped": "Preview stopped.",
        "preview_prep": "🎧 Rendering Flute preview...",
        "preview_playing": "🎧 Previewing · {elapsed} / {total}",
        "preview_done": "✓ Preview finished! ♪",
        "countdown": "Click into game now! Starting in {sec}s...",
        "finished": "✓ Finished playing! ♪",
        "hitting": "♪ Playing: [ {key} ] · {idx}/{total} ({pct:.0f}%)",
    },
    "zh": {
        "title": "PetitPlanet-MidiPlayer",
        "pin_on": "📌 置顶",
        "pin_off": "📌 置顶: 关",
        "choose_btn": "📂 上传",
        "library_label": "🎼 内置曲库:",
        "library_hint": "选择内置 MIDI...",
        "no_builtin": "midi/ 文件夹为空",
        "no_file": "尚未选择 MIDI",
        "midi_hint": "支持 MIDI 文件 (.mid, .midi)",
        "preview": "Preview",
        "stop_preview": "Stop",
        "play_btn": "▶ 开始 (F9)",
        "pause_btn": "⏸ 暂停 (F9)",
        "resume_btn": "▶ 继续 (F9)",
        "stop_btn": "■ 停止 (F10)",
        "ready_hint": "就绪 — 选择乐曲后按 F9 ✨",
        "ready_loaded": "就绪 — 按 F9 后点击游戏窗口! ✨",
        "adv_closed": "⚙ 高级设置  ▸",
        "adv_open": "⚙ 高级设置  ▾",
        "play_mode": "游戏内演奏方式",
        "mode_key": "按键 (A S D F J K L)",
        "mode_click": "点击 7 音符",
        "cal_btn": "🎯 校准 7 音符位置",
        "cal_done": "✓ 已保存 7 个音符",
        "cal_pending": "未校准 ({n}/7)",
        "speed": "速度: {v:.2f}x",
        "sustain_opt": "长音持续按键 (延音)",
        "humanize_opt": "自然流畅演奏 (人性化)",
        "delay": "开始前倒计时 (秒):",
        "midi_track": "主音轨 (MIDI):",
        "no_midi": "未加载 MIDI",
        "admin_ok": "✓ 已以管理员权限运行",
        "admin_warn": "⚠ 非管理员 (若游戏无响应请使用 run.bat)",
        "dlg_pick_title": "选择 MIDI 文件",
        "dlg_midi_type": "MIDI 音乐文件",
        "notice": "提示",
        "err_title": "错误",
        "err_read": "读取错误",
        "err_preview": "试听错误",
        "only_midi": "仅支持 MIDI 文件 (.mid, .midi)。",
        "empty_midi": "此 MIDI 文件中没有音符。",
        "no_notes": "未找到有效音符。",
        "loaded_info": "已加载 {n} 音符 · 时长 ~{dur}",
        "cal_step": "请在游戏内左键点击音符 {label}... (ESC 取消)",
        "cal_cancel": "已取消校准。",
        "cal_saved": "✓ 已保存全部 7 个音符位置!",
        "no_song_err": "请先选择 MIDI 文件!",
        "no_song_preview": "请先选择要试听的 MIDI 文件!",
        "need_7_notes": "请先在「高级设置」中校准 7 个音符!",
        "paused": "⏸ 已暂停 (按 F9 继续)",
        "playing": "▶ 演奏中...",
        "stopped": "已停止 — 按 F9 重新开始",
        "preview_stopped": "已停止试听。",
        "preview_prep": "🎧 正在生成长笛试听...",
        "preview_playing": "🎧 试听中 · {elapsed} / {total}",
        "preview_done": "✓ 试听结束! ♪",
        "countdown": "请立即点击游戏窗口! {sec} 秒后开始...",
        "finished": "✓ 演奏完成! ♪",
        "hitting": "♪ 演奏: [ {key} ] · {idx}/{total} ({pct:.0f}%)",
    },
    "ja": {
        "title": "PetitPlanet-MidiPlayer",
        "pin_on": "📌 最前面",
        "pin_off": "📌 固定: オフ",
        "choose_btn": "📂 開く",
        "library_label": "🎼 内蔵曲:",
        "library_hint": "内蔵 MIDI を選択...",
        "no_builtin": "midi/ フォルダが空です",
        "no_file": "MIDI 未選択",
        "midi_hint": "MIDI ファイル対応 (.mid, .midi)",
        "preview": "Preview",
        "stop_preview": "Stop",
        "play_btn": "▶ 開始 (F9)",
        "pause_btn": "⏸ 一時停止 (F9)",
        "resume_btn": "▶ 再開 (F9)",
        "stop_btn": "■ 停止 (F10)",
        "ready_hint": "準備完了 — 曲を選んで F9 ✨",
        "ready_loaded": "準備完了 — F9 を押してゲームをクリック! ✨",
        "adv_closed": "⚙ 詳細設定  ▸",
        "adv_open": "⚙ 詳細設定  ▾",
        "play_mode": "ゲーム内の操作方法",
        "mode_key": "キー入力 (A S D F J K L)",
        "mode_click": "7 音クリック",
        "cal_btn": "🎯 7 音の位置を設定",
        "cal_done": "✓ 7 音を保存済み",
        "cal_pending": "未設定 ({n}/7)",
        "speed": "速度: {v:.2f}x",
        "sustain_opt": "長い音を押し続ける (サステイン)",
        "humanize_opt": "自然な演奏感 (ヒューマナイズ)",
        "delay": "開始前カウントダウン (秒):",
        "midi_track": "メイントラック (MIDI):",
        "no_midi": "MIDI 未読込",
        "admin_ok": "✓ 管理者権限で実行中",
        "admin_warn": "⚠ 管理者権限なし (反応しない場合は run.bat を使用)",
        "dlg_pick_title": "MIDI ファイルを選択",
        "dlg_midi_type": "MIDI 音楽ファイル",
        "notice": "お知らせ",
        "err_title": "エラー",
        "err_read": "読込エラー",
        "err_preview": "プレビューエラー",
        "only_midi": "MIDI ファイル (.mid, .midi) のみ対応しています。",
        "empty_midi": "この MIDI ファイルには音符がありません。",
        "no_notes": "有効な音符が見つかりませんでした。",
        "loaded_info": "{n} 音読込 · 長さ ~{dur}",
        "cal_step": "ゲーム内で音符 {label} を左クリック... (ESC で中止)",
        "cal_cancel": "位置設定をキャンセルしました。",
        "cal_saved": "✓ 7 音の位置を保存しました!",
        "no_song_err": "先に MIDI ファイルを選択してください!",
        "no_song_preview": "試聴する MIDI ファイルを選択してください!",
        "need_7_notes": "先に「詳細設定」で 7 音の位置を設定してください!",
        "paused": "⏸ 一時停止中 (F9 で再開)",
        "playing": "▶ 演奏中...",
        "stopped": "停止しました — F9 で再開",
        "preview_stopped": "プレビューを停止しました。",
        "preview_prep": "🎧 フルート試聴を作成中...",
        "preview_playing": "🎧 試聴中 · {elapsed} / {total}",
        "preview_done": "✓ 試聴終了! ♪",
        "countdown": "今すぐゲームをクリック! {sec} 秒後に開始...",
        "finished": "✓ 演奏完了! ♪",
        "hitting": "♪ 演奏中: [ {key} ] · {idx}/{total} ({pct:.0f}%)",
    },
    "ko": {
        "title": "PetitPlanet-MidiPlayer",
        "pin_on": "📌 항상 위",
        "pin_off": "📌 고정: 끔",
        "choose_btn": "📂 업로드",
        "library_label": "🎼 기본 곡:",
        "library_hint": "내장 MIDI 선택...",
        "no_builtin": "midi/ 폴더가 비어 있음",
        "no_file": "MIDI 선택 안 됨",
        "midi_hint": "MIDI 파일 지원 (.mid, .midi)",
        "preview": "Preview",
        "stop_preview": "Stop",
        "play_btn": "▶ 시작 (F9)",
        "pause_btn": "⏸ 일시정지 (F9)",
        "resume_btn": "▶ 계속 (F9)",
        "stop_btn": "■ 정지 (F10)",
        "ready_hint": "준비 완료 — 곡 선택 후 F9 ✨",
        "ready_loaded": "준비 완료 — F9 를 누르고 게임 클릭! ✨",
        "adv_closed": "⚙ 고급 설정  ▸",
        "adv_open": "⚙ 고급 설정  ▾",
        "play_mode": "게임 내 입력 방식",
        "mode_key": "키 입력 (A S D F J K L)",
        "mode_click": "7음 클릭",
        "cal_btn": "🎯 7음 위치 지정",
        "cal_done": "✓ 7음 저장됨",
        "cal_pending": "미지정 ({n}/7)",
        "speed": "속도: {v:.2f}x",
        "sustain_opt": "긴 음표 길게 누르기 (서스테인)",
        "humanize_opt": "자연스러운 연주감 (휴머나이즈)",
        "delay": "시작 전 카운트다운 (초):",
        "midi_track": "메인 트랙 (MIDI):",
        "no_midi": "MIDI 없음",
        "admin_ok": "✓ 관리자 권한으로 실행 중",
        "admin_warn": "⚠ 관리자 권한 아님 (키 입력 안 되면 run.bat 사용)",
        "dlg_pick_title": "MIDI 파일 선택",
        "dlg_midi_type": "MIDI 음악 파일",
        "notice": "알림",
        "err_title": "오류",
        "err_read": "읽기 오류",
        "err_preview": "미리듣기 오류",
        "only_midi": "MIDI 파일(.mid, .midi)만 지원됩니다.",
        "empty_midi": "이 MIDI 파일에는 음표가 없습니다.",
        "no_notes": "유효한 음표를 찾을 수 없습니다.",
        "loaded_info": "{n}개 음표 · 길이 ~{dur}",
        "cal_step": "게임에서 음표 {label} 을(를) 좌클릭하세요... (ESC 취소)",
        "cal_cancel": "위치 지정이 취소되었습니다.",
        "cal_saved": "✓ 7음 위치를 모두 저장했습니다!",
        "no_song_err": "먼저 MIDI 파일을 선택하세요!",
        "no_song_preview": "미리들을 MIDI 파일을 선택하세요!",
        "need_7_notes": "먼저 '고급 설정'에서 7음 위치를 지정하세요!",
        "paused": "⏸ 일시정지됨 (F9 로 계속)",
        "playing": "▶ 연주 중...",
        "stopped": "정지됨 — F9 로 다시 시작",
        "preview_stopped": "미리듣기 정지됨.",
        "preview_prep": "🎧 플루트 미리듣기 생성 중...",
        "preview_playing": "🎧 미리듣기 · {elapsed} / {total}",
        "preview_done": "✓ 미리듣기 완료! ♪",
        "countdown": "지금 게임 창을 클릭하세요! {sec}초 후 시작...",
        "finished": "✓ 연주 완료! ♪",
        "hitting": "♪ 연주 중: [ {key} ] · {idx}/{total} ({pct:.0f}%)",
    },
}

LANG_ORDER = ["vi", "en", "zh", "ja", "ko"]
LANG_BADGES = {"vi": "VI", "en": "EN", "zh": "中文", "ja": "日本語", "ko": "한국어"}

# Cozy game-inspired palette (warm cream, espresso brown, golden yellow)
THEME = {
    "bg": "#F6F1E0",          # Main cream background
    "card": "#EAE2CC",        # Soft oat/beige rounded card
    "card_inner": "#FAF7EC",  # Lighter cream badge/input
    "border": "#D6CBB0",      # Warm tan border
    "ink": "#4E4335",         # Warm espresso text
    "muted": "#8A7C66",       # Soft taupe secondary text
    "gold": "#F2C649",        # Primary golden accent
    "gold_hover": "#F7D36B",
    "gold_text": "#4A3B22",
    "green": "#9AD474",       # Cozy sage green (Play)
    "green_hover": "#ACE089",
    "green_text": "#2D471D",
    "coral": "#F08E8E",       # Soft coral pink (Stop)
    "coral_hover": "#F5A5A5",
    "coral_text": "#542121",
    "dark_pill": "#3D3A35",   # Espresso dark pill (like game's top bar)
    "dark_pill_hover": "#504C45",
    "dark_pill_text": "#F6F1E0",
    "track": "#D9D0B8",       # Slider / progress trough
    "disabled_bg": "#DFD7C1",
    "disabled_fg": "#A89B84",
    "disabled_border": "#CEC5AD",
}


def _rounded_rect_points(x1: float, y1: float, x2: float, y2: float, r: float) -> list[float]:
    r = max(0.0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    return [
        x1 + r, y1,
        x1 + r, y1,
        x2 - r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1 + r,
        x1, y1,
    ]


class CuteButton(tk.Canvas):
    """Pill-shaped cute button drawn on Canvas with hover feedback."""

    def __init__(
        self,
        parent: tk.Misc,
        text: str,
        command=None,
        bg_color: str = THEME["gold"],
        hover_color: str = THEME["gold_hover"],
        fg_color: str = THEME["gold_text"],
        border_color: str = "",
        parent_bg: str = THEME["bg"],
        height: int = 38,
        width: int | None = None,
        radius: int = 18,
        font: tuple = ("Segoe UI", 9, "bold"),
        icon: str = "",
        enabled: bool = True,
    ):
        super().__init__(
            parent,
            height=height,
            width=width if width is not None else 120,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2" if enabled else "arrow",
        )
        self._text = text
        self._command = command
        self._bg_color = bg_color
        self._hover_color = hover_color
        self._fg_color = fg_color
        self._border_color = border_color
        self._radius = radius
        self._font = font
        self._icon = icon
        self._enabled = enabled
        self._hovered = False

        self.bind("<Configure>", lambda _e: self._redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self._redraw()

    def _on_enter(self, _e=None) -> None:
        if not self._enabled:
            return
        self._hovered = True
        self._redraw()

    def _on_leave(self, _e=None) -> None:
        self._hovered = False
        self._redraw()

    def _on_click(self, _e=None) -> None:
        if self._enabled and self._command:
            self._command()

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)
        if not self._enabled:
            self._hovered = False
        self.config(cursor="hand2" if self._enabled else "arrow")
        self._redraw()

    def set_text(self, text: str) -> None:
        self._text = text
        self._redraw()

    def set_colors(self, bg_color: str, hover_color: str, fg_color: str) -> None:
        self._bg_color = bg_color
        self._hover_color = hover_color
        self._fg_color = fg_color
        self._redraw()

    def _redraw(self) -> None:
        self.delete("all")
        w = max(self.winfo_width(), int(self["width"]) if str(self["width"]).isdigit() else 120)
        h = max(self.winfo_height(), int(self["height"]) if str(self["height"]).isdigit() else 38)
        if not self._enabled:
            fill = THEME["disabled_bg"]
            fg = THEME["disabled_fg"]
            outline = THEME["disabled_border"]
        else:
            fill = self._hover_color if self._hovered else self._bg_color
            fg = self._fg_color
            outline = self._border_color if self._border_color else fill
        pts = _rounded_rect_points(1, 1, w - 1, h - 1, self._radius)
        self.create_polygon(
            pts,
            smooth=True,
            fill=fill,
            outline=outline,
            width=1.5 if (self._border_color or not self._enabled) else 0,
        )
        if self._icon == "flute":
            self._draw_flute_icon(18, h / 2, fg, fill)
            self.create_text(w / 2 + 9, h / 2, text=self._text, fill=fg, font=self._font)
        else:
            self.create_text(w / 2, h / 2, text=self._text, fill=fg, font=self._font)

    def _draw_flute_icon(self, cx: float, cy: float, color: str, hole_bg: str) -> None:
        # Diagonal flute body + flared bell
        self.create_line(cx - 6, cy - 6, cx + 5, cy + 5, width=4, capstyle=tk.ROUND, fill=color)
        self.create_line(cx + 3.5, cy + 3.5, cx + 6, cy + 6, width=6, capstyle=tk.ROUND, fill=color)
        # Mouthpiece ring
        self.create_line(cx - 5.5, cy - 2.5, cx - 2.5, cy - 5.5, width=1.5, fill=hole_bg)
        # Finger holes
        for d in (-1.0, 1.2, 3.4):
            self.create_oval(cx + d - 0.9, cy + d - 0.9, cx + d + 0.9, cy + d + 0.9, fill=hole_bg, outline="")
        # Tiny music note
        self.create_text(cx + 5.5, cy - 5.0, text="♪", fill=color, font=("Segoe UI", 8, "bold"))


class CuteProgressBar(tk.Canvas):
    """Rounded pill progress bar matching the cozy game aesthetic."""

    def __init__(self, parent: tk.Misc, parent_bg: str = THEME["bg"], height: int = 12):
        super().__init__(parent, height=height, bg=parent_bg, highlightthickness=0, bd=0)
        self._value = 0.0
        self.bind("<Configure>", lambda _e: self._redraw())

    def set(self, pct: float) -> None:
        self._value = max(0.0, min(100.0, float(pct)))
        self._redraw()

    def _redraw(self) -> None:
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 4 or h <= 2:
            return
        r = h / 2
        self.create_polygon(
            _rounded_rect_points(0, 0, w, h, r),
            smooth=True,
            fill=THEME["track"],
            outline="",
        )
        if self._value > 0:
            fw = max(h, (w * self._value) / 100.0)
            self.create_polygon(
                _rounded_rect_points(0, 0, fw, h, r),
                smooth=True,
                fill=THEME["gold"],
                outline="",
            )


class CuteSlider(tk.Canvas):
    """Golden game-style slider (inspired by in-game settings slider)."""

    def __init__(
        self,
        parent: tk.Misc,
        variable: tk.DoubleVar,
        from_: float = 0.5,
        to: float = 2.0,
        resolution: float = 0.05,
        command=None,
        parent_bg: str = THEME["card"],
    ):
        super().__init__(parent, height=24, bg=parent_bg, highlightthickness=0, bd=0, cursor="hand2")
        self._var = variable
        self._from = from_
        self._to = to
        self._res = resolution
        self._command = command

        self.bind("<Configure>", lambda _e: self._redraw())
        self.bind("<Button-1>", self._handle_pointer)
        self.bind("<B1-Motion>", self._handle_pointer)

    def _handle_pointer(self, event: tk.Event) -> None:
        w = max(self.winfo_width(), 40)
        pad = 11
        ratio = (event.x - pad) / max(1, w - 2 * pad)
        ratio = max(0.0, min(1.0, ratio))
        raw = self._from + ratio * (self._to - self._from)
        snapped = round(raw / self._res) * self._res
        snapped = max(self._from, min(self._to, round(snapped, 4)))
        self._var.set(snapped)
        self._redraw()
        if self._command:
            self._command(snapped)

    def _redraw(self) -> None:
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 24:
            return
        pad = 11
        cy = h / 2
        track_h = 8
        ty1 = cy - track_h / 2
        ty2 = cy + track_h / 2

        ratio = (self._var.get() - self._from) / max(1e-6, (self._to - self._from))
        ratio = max(0.0, min(1.0, ratio))
        kx = pad + ratio * (w - 2 * pad)

        # Background track
        self.create_polygon(
            _rounded_rect_points(pad, ty1, w - pad, ty2, track_h / 2),
            smooth=True,
            fill=THEME["track"],
            outline="",
        )
        # Filled golden track
        if kx > pad + 2:
            self.create_polygon(
                _rounded_rect_points(pad, ty1, kx, ty2, track_h / 2),
                smooth=True,
                fill=THEME["gold"],
                outline="",
            )
        # Round golden thumb with cream center dot
        r = 8
        self.create_oval(
            kx - r, cy - r, kx + r, cy + r,
            fill=THEME["gold"],
            outline=THEME["ink"],
            width=1.5,
        )
        self.create_oval(kx - 2.5, cy - 2.5, kx + 2.5, cy + 2.5, fill=THEME["card_inner"], outline="")


class CuteCard(tk.Frame):
    """Soft rounded-look container card using subtle border & warm beige fill."""

    def __init__(self, parent: tk.Misc, bg: str = THEME["card"], padx: int = 12, pady: int = 10):
        super().__init__(
            parent,
            bg=bg,
            padx=padx,
            pady=pady,
            highlightbackground=THEME["border"],
            highlightthickness=1,
            bd=0,
        )


class AutoPlayerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("PetitPlanet-MidiPlayer")
        self.root.resizable(False, False)
        self.root.configure(bg=THEME["bg"])
        self._apply_app_icon()

        self.file_path: str | None = None
        self.tracks: list[dict] = []
        self.notes: list[tuple[float, str, float]] = []
        self.lang = "vi"
        self.sustain_enabled = True
        self.humanize_enabled = True
        self.click_positions: dict[str, list[int]] = self._load_config()
        self.root.title(self._t("title"))

        self.is_playing = False
        self.is_paused = False
        self.stop_flag = False
        self.play_thread: threading.Thread | None = None
        self.calibrating = False
        self.advanced_open = False

        self.preview_player = AudioPreviewPlayer()
        self.is_previewing = False
        self.preview_start_t = 0.0
        self.preview_dur = 1.0

        self._f9_was_down = False
        self._f10_was_down = False

        self._build_ui()
        self._fit_window()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._poll_hotkeys()

    def _apply_app_icon(self) -> None:
        png_path = os.path.join(BASE_DIR, "assets", "icon.png")
        ico_path = os.path.join(BASE_DIR, "assets", "icon.ico")
        if os.path.exists(png_path):
            try:
                self._icon_img = tk.PhotoImage(file=png_path)
                self.root.iconphoto(True, self._icon_img)
            except Exception:
                pass
        if sys.platform == "win32" and os.path.exists(ico_path):
            try:
                self.root.iconbitmap(ico_path)
            except Exception:
                pass

    def _on_close(self) -> None:
        self.stop_flag = True
        self.is_playing = False
        self.stop_preview()
        self.root.destroy()

    def _fit_window(self) -> None:
        self.root.update_idletasks()
        req_h = self.root.winfo_reqheight()
        self.root.geometry(f"410x{req_h}")

    def _t(self, msg_key: str, **kwargs) -> str:
        tmpl = STRINGS.get(self.lang, STRINGS["vi"]).get(msg_key, msg_key)
        return tmpl.format(**kwargs) if kwargs else tmpl

    def _load_config(self) -> dict[str, list[int]]:
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    lang = data.get("language", "vi")
                    if lang in STRINGS:
                        self.lang = lang
                    self.sustain_enabled = bool(data.get("sustain", True))
                    self.humanize_enabled = bool(data.get("humanize", True))
                    return data.get("click_positions", {})
            except Exception:
                pass
        return {}

    def _save_config(self) -> None:
        try:
            os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "click_positions": self.click_positions,
                        "language": self.lang,
                        "sustain": self.sustain_enabled,
                        "humanize": self.humanize_enabled,
                    },
                    f,
                    indent=2,
                )
        except Exception:
            pass

    def _build_ui(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Cute.TCombobox",
            fieldbackground=THEME["card_inner"],
            background=THEME["card"],
            foreground=THEME["ink"],
            bordercolor=THEME["border"],
            arrowcolor=THEME["ink"],
        )

        bg = THEME["bg"]
        card_bg = THEME["card"]
        ink = THEME["ink"]
        muted = THEME["muted"]

        # ── Header ──────────────────────────────────────────────────────────
        header = tk.Frame(self.root, bg=bg)
        header.pack(fill="x", padx=16, pady=(14, 8))

        tk.Label(
            header,
            text="♪ Auto Music",
            font=("Segoe UI", 14, "bold"),
            bg=bg,
            fg=ink,
        ).pack(side="left")

        self.topmost_var = tk.BooleanVar(value=True)
        self.root.attributes("-topmost", True)
        self.pin_btn = CuteButton(
            header,
            text=self._t("pin_on"),
            command=self._toggle_topmost,
            bg_color=THEME["dark_pill"],
            hover_color=THEME["dark_pill_hover"],
            fg_color=THEME["gold"],
            parent_bg=bg,
            width=88,
            height=28,
            radius=14,
            font=("Segoe UI", 8, "bold"),
        )
        self.pin_btn.pack(side="right")

        self.lang_btn = CuteButton(
            header,
            text=f"🌐 {LANG_BADGES.get(self.lang, self.lang.upper())}",
            command=self._toggle_language,
            bg_color=THEME["card"],
            hover_color=THEME["border"],
            fg_color=ink,
            border_color=THEME["border"],
            parent_bg=bg,
            width=70,
            height=28,
            radius=14,
            font=("Segoe UI", 8, "bold"),
        )
        self.lang_btn.pack(side="right", padx=(0, 6))

        # ── Main Card 1: Song Picker ────────────────────────────────────────
        song_card = CuteCard(self.root, bg=card_bg, padx=12, pady=10)
        song_card.pack(fill="x", padx=16, pady=(0, 8))

        row_file = tk.Frame(song_card, bg=card_bg)
        row_file.pack(fill="x")

        self.choose_btn = CuteButton(
            row_file,
            text=self._t("choose_btn"),
            command=self.choose_file,
            bg_color=THEME["gold"],
            hover_color=THEME["gold_hover"],
            fg_color=THEME["gold_text"],
            parent_bg=card_bg,
            width=96,
            height=32,
            radius=16,
            font=("Segoe UI", 9, "bold"),
        )
        self.choose_btn.pack(side="left")

        self.file_label = tk.Label(
            row_file,
            text=self._t("no_file"),
            bg=card_bg,
            fg=muted,
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        )
        self.file_label.pack(side="left", padx=(10, 0), fill="x", expand=True)

        # Preview button placed right after song name; hidden until a MIDI is loaded
        self.preview_btn = CuteButton(
            row_file,
            text=self._t("preview"),
            command=self.toggle_preview,
            bg_color=THEME["dark_pill"],
            hover_color=THEME["dark_pill_hover"],
            fg_color=THEME["dark_pill_text"],
            parent_bg=card_bg,
            width=88,
            height=30,
            radius=15,
            font=("Segoe UI", 8, "bold"),
            icon="flute",
        )

        # Built-in MIDI library picker (folder midi/)
        row_lib = tk.Frame(song_card, bg=card_bg)
        row_lib.pack(fill="x", pady=(8, 0))

        self.library_label = tk.Label(
            row_lib,
            text=self._t("library_label"),
            bg=card_bg,
            fg=muted,
            font=("Segoe UI", 8, "bold"),
        )
        self.library_label.pack(side="left")

        self._builtin_files: dict[str, str] = self._scan_builtin_midis()
        self.library_var = tk.StringVar(value=self._t("library_hint") if self._builtin_files else self._t("no_builtin"))
        self.library_combo = ttk.Combobox(
            row_lib,
            textvariable=self.library_var,
            values=list(self._builtin_files.keys()),
            state="readonly" if self._builtin_files else "disabled",
            style="Cute.TCombobox",
        )
        self.library_combo.pack(side="left", padx=(8, 0), fill="x", expand=True)
        self.library_combo.bind("<<ComboboxSelected>>", self._on_library_select)

        self.info_label = tk.Label(
            song_card,
            text=self._t("midi_hint"),
            bg=card_bg,
            fg=muted,
            font=("Segoe UI", 8),
            anchor="w",
        )
        self.info_label.pack(fill="x", pady=(6, 0))

        # ── Main Controls: Play / Stop + Progress ───────────────────────────
        ctrl_row = tk.Frame(self.root, bg=bg)
        ctrl_row.pack(fill="x", padx=16, pady=(2, 8))

        self.play_btn = CuteButton(
            ctrl_row,
            text=self._t("play_btn"),
            command=self.toggle_play,
            bg_color=THEME["green"],
            hover_color=THEME["green_hover"],
            fg_color=THEME["green_text"],
            parent_bg=bg,
            height=40,
            radius=20,
            font=("Segoe UI", 10, "bold"),
            enabled=False,
        )
        self.play_btn.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.stop_btn = CuteButton(
            ctrl_row,
            text=self._t("stop_btn"),
            command=self.stop_play,
            bg_color=THEME["coral"],
            hover_color=THEME["coral_hover"],
            fg_color=THEME["coral_text"],
            parent_bg=bg,
            width=114,
            height=40,
            radius=20,
            font=("Segoe UI", 10, "bold"),
            enabled=False,
        )
        self.stop_btn.pack(side="right")

        self.progress = CuteProgressBar(self.root, parent_bg=bg, height=12)
        self.progress.pack(fill="x", padx=16, pady=(0, 8))

        # Highlighted Status & Timer Banner
        self.status_card = tk.Frame(
            self.root,
            bg=THEME["card_inner"],
            padx=12,
            pady=7,
            highlightbackground=THEME["border"],
            highlightthickness=1.5,
            bd=0,
        )
        self.status_card.pack(fill="x", padx=16, pady=(0, 10))

        self.status_label = tk.Label(
            self.status_card,
            text=self._t("ready_hint"),
            bg=THEME["card_inner"],
            fg=ink,
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        )
        self.status_label.pack(side="left", fill="x", expand=True)

        self.timer_label = tk.Label(
            self.status_card,
            text="",
            bg=THEME["card_inner"],
            fg=THEME["gold_text"],
            font=("Segoe UI", 9, "bold"),
            anchor="e",
        )
        self.timer_label.pack(side="right", padx=(8, 0))

        # ── Collapsible Advanced Toggle ─────────────────────────────────────
        self.adv_toggle_btn = CuteButton(
            self.root,
            text=self._t("adv_closed"),
            command=self._toggle_advanced,
            bg_color=THEME["card"],
            hover_color=THEME["border"],
            fg_color=ink,
            border_color=THEME["border"],
            parent_bg=bg,
            height=32,
            radius=16,
            font=("Segoe UI", 8, "bold"),
        )
        self.adv_toggle_btn.pack(fill="x", padx=16, pady=(0, 10))

        # ── Collapsible Advanced Container (Hidden by default) ──────────────
        self.adv_frame = CuteCard(self.root, bg=card_bg, padx=12, pady=10)

        # 1. Play Mode
        self.mode_title_label = tk.Label(
            self.adv_frame,
            text=self._t("play_mode"),
            bg=card_bg,
            fg=ink,
            font=("Segoe UI", 9, "bold"),
        )
        self.mode_title_label.pack(anchor="w")

        self.mode_var = tk.StringVar(value="key")
        mrow = tk.Frame(self.adv_frame, bg=card_bg)
        mrow.pack(fill="x", pady=(4, 0))

        self.mode_key_rb = tk.Radiobutton(
            mrow,
            text=self._t("mode_key"),
            variable=self.mode_var,
            value="key",
            bg=card_bg,
            fg=ink,
            selectcolor=THEME["card_inner"],
            activebackground=card_bg,
            activeforeground=ink,
            font=("Segoe UI", 9),
            cursor="hand2",
            bd=0,
            highlightthickness=0,
        )
        self.mode_key_rb.pack(side="left")

        self.mode_click_rb = tk.Radiobutton(
            mrow,
            text=self._t("mode_click"),
            variable=self.mode_var,
            value="click",
            bg=card_bg,
            fg=ink,
            selectcolor=THEME["card_inner"],
            activebackground=card_bg,
            activeforeground=ink,
            font=("Segoe UI", 9),
            cursor="hand2",
            bd=0,
            highlightthickness=0,
        )
        self.mode_click_rb.pack(side="left", padx=(14, 0))

        crow = tk.Frame(self.adv_frame, bg=card_bg)
        crow.pack(fill="x", pady=(6, 8))

        self.cal_btn = CuteButton(
            crow,
            text=self._t("cal_btn"),
            command=self.start_calibration,
            bg_color=THEME["card_inner"],
            hover_color=THEME["gold_hover"],
            fg_color=ink,
            border_color=THEME["border"],
            parent_bg=card_bg,
            width=150,
            height=28,
            radius=14,
            font=("Segoe UI", 8, "bold"),
        )
        self.cal_btn.pack(side="left")

        self.cal_status = tk.Label(
            crow,
            text=self._cal_status_text(),
            bg=card_bg,
            fg=muted,
            font=("Segoe UI", 8),
        )
        self.cal_status.pack(side="left", padx=(8, 0))

        # 2. Speed Slider
        srow = tk.Frame(self.adv_frame, bg=card_bg)
        srow.pack(fill="x", pady=(2, 4))

        self.speed_var = tk.DoubleVar(value=1.0)
        self.speed_label = tk.Label(
            srow,
            text=self._t("speed", v=1.0),
            bg=card_bg,
            fg=ink,
            font=("Segoe UI", 9),
            width=13,
            anchor="w",
        )
        self.speed_label.pack(side="left")

        self.speed_slider = CuteSlider(
            srow,
            variable=self.speed_var,
            from_=0.5,
            to=2.0,
            resolution=0.05,
            command=self._on_speed_change,
            parent_bg=card_bg,
        )
        self.speed_slider.pack(side="right", fill="x", expand=True, padx=(8, 0))

        # 2b. Musical Feel (Sustain & Humanize)
        frow = tk.Frame(self.adv_frame, bg=card_bg)
        frow.pack(fill="x", pady=(4, 4))

        self.sustain_var = tk.BooleanVar(value=self.sustain_enabled)
        self.sustain_cb = tk.Checkbutton(
            frow,
            text=self._t("sustain_opt"),
            variable=self.sustain_var,
            command=self._on_feel_change,
            bg=card_bg,
            fg=ink,
            selectcolor=THEME["card_inner"],
            activebackground=card_bg,
            activeforeground=ink,
            font=("Segoe UI", 8),
            cursor="hand2",
            bd=0,
            highlightthickness=0,
        )
        self.sustain_cb.pack(anchor="w")

        self.humanize_var = tk.BooleanVar(value=self.humanize_enabled)
        self.humanize_cb = tk.Checkbutton(
            frow,
            text=self._t("humanize_opt"),
            variable=self.humanize_var,
            command=self._on_feel_change,
            bg=card_bg,
            fg=ink,
            selectcolor=THEME["card_inner"],
            activebackground=card_bg,
            activeforeground=ink,
            font=("Segoe UI", 8),
            cursor="hand2",
            bd=0,
            highlightthickness=0,
        )
        self.humanize_cb.pack(anchor="w", pady=(2, 0))

        # 3. Countdown Delay
        drow = tk.Frame(self.adv_frame, bg=card_bg)
        drow.pack(fill="x", pady=(4, 4))

        self.delay_label = tk.Label(
            drow,
            text=self._t("delay"),
            bg=card_bg,
            fg=muted,
            font=("Segoe UI", 9),
        )
        self.delay_label.pack(side="left")

        self.delay_var = tk.IntVar(value=3)
        tk.Spinbox(
            drow,
            from_=0,
            to=10,
            textvariable=self.delay_var,
            width=4,
            bg=THEME["card_inner"],
            fg=ink,
            buttonbackground=THEME["border"],
            relief="flat",
            justify="center",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="right")

        # 4. MIDI Track Selector
        trow = tk.Frame(self.adv_frame, bg=card_bg)
        trow.pack(fill="x", pady=(4, 4))

        self.track_label = tk.Label(
            trow,
            text=self._t("midi_track"),
            bg=card_bg,
            fg=muted,
            font=("Segoe UI", 9),
        )
        self.track_label.pack(side="left")

        self.track_var = tk.StringVar(value=self._t("no_midi"))
        self.track_combo = ttk.Combobox(
            trow,
            textvariable=self.track_var,
            state="disabled",
            style="Cute.TCombobox",
            width=26,
        )
        self.track_combo.pack(side="right", fill="x", expand=True, padx=(8, 0))
        self.track_combo.bind("<<ComboboxSelected>>", lambda _e: self._reload_current_file())

        # 5. Admin Badge
        admin_col = "#3E6B27" if is_admin() else "#9C6514"
        self.admin_label = tk.Label(
            self.adv_frame,
            text=self._t("admin_ok" if is_admin() else "admin_warn"),
            bg=card_bg,
            fg=admin_col,
            font=("Segoe UI", 8),
            anchor="w",
        )
        self.admin_label.pack(fill="x", pady=(6, 0))

    def _toggle_language(self) -> None:
        idx = LANG_ORDER.index(self.lang) if self.lang in LANG_ORDER else 0
        self.lang = LANG_ORDER[(idx + 1) % len(LANG_ORDER)]
        self._save_config()
        self._apply_language()

    def _apply_language(self) -> None:
        self.root.title(self._t("title"))
        self.lang_btn.set_text(f"🌐 {LANG_BADGES.get(self.lang, self.lang.upper())}")
        self.pin_btn.set_text(self._t("pin_on" if self.topmost_var.get() else "pin_off"))
        self.choose_btn.set_text(self._t("choose_btn"))
        self.library_label.config(text=self._t("library_label"))
        if self.library_combo.current() < 0:
            self.library_var.set(self._t("library_hint") if self._builtin_files else self._t("no_builtin"))

        if not self.file_path:
            self.file_label.config(text=self._t("no_file"))
            self.info_label.config(text=self._t("midi_hint"))
            self.track_var.set(self._t("no_midi"))
        elif self.notes:
            dur = self.notes[-1][0]
            self.info_label.config(text=self._t("loaded_info", n=len(self.notes), dur=self._fmt_time(dur)))
        else:
            self.info_label.config(text=self._t("no_notes"))

        self.preview_btn.set_text(self._t("stop_preview" if self.is_previewing else "preview"))
        if self.is_playing:
            self.play_btn.set_text(self._t("resume_btn" if self.is_paused else "pause_btn"))
        else:
            self.play_btn.set_text(self._t("play_btn"))
        self.stop_btn.set_text(self._t("stop_btn"))
        self.adv_toggle_btn.set_text(self._t("adv_open" if self.advanced_open else "adv_closed"))

        self.mode_title_label.config(text=self._t("play_mode"))
        self.mode_key_rb.config(text=self._t("mode_key"))
        self.mode_click_rb.config(text=self._t("mode_click"))
        self.cal_btn.set_text(self._t("cal_btn"))
        self.cal_status.config(text=self._cal_status_text())
        self.speed_label.config(text=self._t("speed", v=float(self.speed_var.get())))
        self.sustain_cb.config(text=self._t("sustain_opt"))
        self.humanize_cb.config(text=self._t("humanize_opt"))
        self.delay_label.config(text=self._t("delay"))
        self.track_label.config(text=self._t("midi_track"))
        self.admin_label.config(text=self._t("admin_ok" if is_admin() else "admin_warn"))

        if not self.is_playing and not self.is_previewing and not self.calibrating:
            self._apply_status(self._t("ready_loaded" if self.notes else "ready_hint"), "", "idle")

    def _toggle_topmost(self) -> None:
        new_val = not self.topmost_var.get()
        self.topmost_var.set(new_val)
        self.root.attributes("-topmost", new_val)
        if new_val:
            self.pin_btn.set_colors(THEME["dark_pill"], THEME["dark_pill_hover"], THEME["gold"])
            self.pin_btn.set_text(self._t("pin_on"))
        else:
            self.pin_btn.set_colors(THEME["card"], THEME["border"], THEME["muted"])
            self.pin_btn.set_text(self._t("pin_off"))

    def _toggle_advanced(self) -> None:
        self.advanced_open = not self.advanced_open
        if self.advanced_open:
            self.adv_toggle_btn.set_text(self._t("adv_open"))
            self.adv_frame.pack(fill="x", padx=16, pady=(0, 14))
        else:
            self.adv_toggle_btn.set_text(self._t("adv_closed"))
            self.adv_frame.pack_forget()
        self._fit_window()

    def _cal_status_text(self) -> str:
        if len(self.click_positions) == 7:
            return self._t("cal_done")
        return self._t("cal_pending", n=len(self.click_positions))

    def _scan_builtin_midis(self) -> dict[str, str]:
        if not os.path.isdir(MIDI_DIR):
            return {}
        files = {}
        for fname in sorted(os.listdir(MIDI_DIR), key=str.lower):
            if os.path.splitext(fname)[1].lower() in (".mid", ".midi"):
                display = os.path.splitext(fname)[0]
                files[display] = os.path.join(MIDI_DIR, fname)
        return files

    def _on_library_select(self, _event=None) -> None:
        key = self.library_var.get()
        path = self._builtin_files.get(key)
        if path and os.path.exists(path):
            self._load_midi_file(path)

    def choose_file(self) -> None:
        path = filedialog.askopenfilename(
            title=self._t("dlg_pick_title"),
            filetypes=[(self._t("dlg_midi_type"), "*.mid *.midi")],
        )
        if not path:
            return

        ext = os.path.splitext(path)[1].lower()
        if ext not in (".mid", ".midi"):
            messagebox.showwarning(self._t("notice"), self._t("only_midi"))
            return

        self.library_combo.set(self._t("library_hint") if self._builtin_files else self._t("no_builtin"))
        self._load_midi_file(path)

    def _load_midi_file(self, path: str) -> None:
        self.stop_play()
        self.file_path = path
        name = os.path.basename(path)
        if len(name) > 20:
            name = name[:17] + "..."
        self.file_label.config(text=name, fg=THEME["ink"])

        try:
            self.tracks = inspect_midi_tracks(path)
            if not self.tracks:
                messagebox.showwarning(self._t("notice"), self._t("empty_midi"))
                return
            labels = [t["label"] for t in self.tracks]
            self.track_combo.config(state="readonly")
            self.track_combo["values"] = labels
            best_i = max(range(len(self.tracks)), key=lambda i: self.tracks[i]["avg_pitch"])
            self.track_combo.current(best_i)
        except Exception as e:
            messagebox.showerror(self._t("err_read"), str(e))
            return

        self._reload_current_file()

    @staticmethod
    def _fmt_time(sec: float) -> str:
        s = max(0, int(round(sec)))
        if s >= 60:
            return f"{s // 60}:{s % 60:02d}"
        return f"{sec:.1f}s"

    def _on_speed_change(self, val: float) -> None:
        self.speed_label.config(text=self._t("speed", v=float(val)))
        if self.is_previewing:
            self.stop_preview()

    def _on_feel_change(self) -> None:
        self.sustain_enabled = bool(self.sustain_var.get())
        self.humanize_enabled = bool(self.humanize_var.get())
        self._save_config()
        if self.is_previewing:
            self.stop_preview()

    def _reload_current_file(self) -> None:
        if not self.file_path:
            return
        self.stop_preview()
        try:
            sel = self.track_combo.current()
            t_idx = self.tracks[sel]["index"] if 0 <= sel < len(self.tracks) else None
            self.notes = parse_midi(self.file_path, track_index=t_idx, melody_only=True)

            if not self.notes:
                self.preview_btn.pack_forget()
                self.play_btn.set_enabled(False)
                self.info_label.config(text=self._t("no_notes"))
                return

            if not self.preview_btn.winfo_ismapped():
                self.preview_btn.pack(side="right", padx=(6, 0))
            self.play_btn.set_enabled(True)
            dur = self.notes[-1][0]
            self.info_label.config(text=self._t("loaded_info", n=len(self.notes), dur=self._fmt_time(dur)))
            self._apply_status(self._t("ready_loaded"), "", "idle")
            self.progress.set(0)
        except Exception as e:
            messagebox.showerror(self._t("err_title"), str(e))

    def start_calibration(self) -> None:
        if self.calibrating or self.is_playing:
            return
        self.calibrating = True
        self.mode_var.set("click")
        threading.Thread(target=self._calibrate_worker, daemon=True).start()

    def _calibrate_worker(self) -> None:
        new_pos: dict[str, list[int]] = {}
        try:
            while is_vk_pressed(VK_LBUTTON):
                time.sleep(0.02)

            for key, label in zip(KEY_ORDER, NOTE_LABELS):
                self._set_status(self._t("cal_step", label=label))
                while True:
                    if is_vk_pressed(VK_ESCAPE):
                        self._set_status(self._t("cal_cancel"))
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
            self._set_status(self._t("cal_saved"))
        finally:
            self.calibrating = False

    def toggle_play(self) -> None:
        if self.calibrating:
            return
        if not self.notes:
            self._set_status(self._t("no_song_err"))
            return
        if self.mode_var.get() == "click" and len(self.click_positions) < 7:
            self._set_status(self._t("need_7_notes"))
            return

        self.stop_preview()

        if not self.is_playing:
            self.is_playing = True
            self.is_paused = False
            self.stop_flag = False
            self.play_btn.set_text(self._t("pause_btn"))
            self.stop_btn.set_enabled(True)
            self.play_thread = threading.Thread(target=self._play_worker, daemon=True)
            self.play_thread.start()
        else:
            self.is_paused = not self.is_paused
            self.play_btn.set_text(self._t("resume_btn" if self.is_paused else "pause_btn"))
            self._set_status(self._t("paused" if self.is_paused else "playing"))

    def stop_play(self) -> None:
        self.stop_flag = True
        self.is_paused = False
        self.is_playing = False
        self.stop_preview()
        self.progress.set(0)
        self.play_btn.set_text(self._t("play_btn"))
        self.stop_btn.set_enabled(False)
        if self.notes:
            self._set_status(self._t("stopped"))

    def toggle_preview(self) -> None:
        if self.calibrating:
            return
        if self.is_previewing:
            self.stop_preview()
            if self.notes:
                self._set_status(self._t("preview_stopped"))
            return
        if not self.notes:
            self._set_status(self._t("no_song_preview"))
            return
        if self.is_playing:
            self.stop_play()

        self.is_previewing = True
        self.preview_btn.set_text(self._t("stop_preview"))
        self.preview_btn.set_colors(THEME["coral"], THEME["coral_hover"], THEME["coral_text"])
        self._set_status(self._t("preview_prep"), style="active")

        notes_copy = list(self.notes)
        speed = float(self.speed_var.get())
        sustain = bool(self.sustain_var.get())
        humanize = bool(self.humanize_var.get())

        def _worker() -> None:
            try:
                wav_path, dur = render_preview_wav(
                    notes_copy,
                    speed=speed,
                    instrument="flute",
                    sustain=sustain,
                    humanize=humanize,
                )
                if not self.is_previewing:
                    if os.path.exists(wav_path):
                        os.remove(wav_path)
                    return
                self.root.after(0, lambda: self._start_preview_playback(wav_path, dur))
            except Exception as e:
                self.root.after(0, lambda err=str(e): self._on_preview_error(err))

        threading.Thread(target=_worker, daemon=True).start()

    def _start_preview_playback(self, wav_path: str, dur: float) -> None:
        if not self.is_previewing:
            return
        self.preview_player.play(wav_path)
        self.preview_start_t = time.perf_counter()
        self.preview_dur = max(0.5, dur)
        self._apply_status("🎧 Preview (Flute)", f"0:00 / {self._fmt_time(self.preview_dur)}", "active")
        self._poll_preview_progress()

    def _poll_preview_progress(self) -> None:
        if not self.is_previewing:
            return
        elapsed = time.perf_counter() - self.preview_start_t
        pct = min(100.0, (elapsed / self.preview_dur) * 100.0)
        self.progress.set(pct)
        e_sec = min(int(elapsed), int(self.preview_dur))
        self._apply_status(
            "🎧 Preview (Flute)",
            f"⏱ {e_sec // 60}:{e_sec % 60:02d} / {self._fmt_time(self.preview_dur)}",
            "active",
        )
        if self.preview_player.mode() == "stopped" and elapsed > 0.3:
            self.stop_preview()
            self._set_status(self._t("preview_done"), style="done")
            return
        self.root.after(120, self._poll_preview_progress)

    def _on_preview_error(self, err: str) -> None:
        self.stop_preview()
        messagebox.showerror(self._t("err_preview"), err)

    def stop_preview(self) -> None:
        if self.is_previewing:
            self.is_previewing = False
            self.preview_player.stop()
            self.preview_btn.set_text(self._t("preview"))
            self.preview_btn.set_colors(THEME["dark_pill"], THEME["dark_pill_hover"], THEME["dark_pill_text"])
            self.progress.set(0)
            self._apply_status(self._t("ready_loaded" if self.notes else "ready_hint"), "", "idle")

    def _play_worker(self) -> None:
        held_key: str | None = None
        held_mouse = False

        def _release_active() -> None:
            nonlocal held_key, held_mouse
            if held_key is not None:
                key_up(held_key)
                held_key = None
            if held_mouse:
                mouse_up()
                held_mouse = False

        try:
            delay = max(0, int(self.delay_var.get()))
            for sec in range(delay, 0, -1):
                if self.stop_flag:
                    return
                self._set_status(self._t("countdown", sec=sec), f"⏱ {sec}s", "active")
                time.sleep(1.0)

            mode = self.mode_var.get()
            init_speed = max(0.25, float(self.speed_var.get()))
            sustain = bool(self.sustain_var.get())
            humanize = bool(self.humanize_var.get())

            perf_notes = shape_performance(
                self.notes,
                speed=init_speed,
                sustain=sustain,
                humanize=humanize,
            )
            if not perf_notes:
                return

            total = len(perf_notes)
            total_song_dur = max(0.1, perf_notes[-1][0] + perf_notes[-1][2])
            start_wall = time.perf_counter()
            paused_total = 0.0
            last_note_t = 0.0
            elapsed_song = 0.0

            for idx, (note_t, key, hold_sec) in enumerate(perf_notes):
                if self.stop_flag:
                    return

                cur_speed = max(0.25, float(self.speed_var.get()))
                speed_ratio = init_speed / cur_speed
                dt_song = (note_t - last_note_t) * speed_ratio
                last_note_t = note_t
                elapsed_song += dt_song
                target_wall = start_wall + paused_total + elapsed_song

                # Wait until note onset
                while True:
                    if self.stop_flag:
                        return
                    if self.is_paused:
                        _release_active()
                        p0 = time.perf_counter()
                        while self.is_paused and not self.stop_flag:
                            time.sleep(0.03)
                        paused_total += time.perf_counter() - p0
                        target_wall = start_wall + paused_total + elapsed_song
                        continue
                    rem = target_wall - time.perf_counter()
                    if rem <= 0:
                        break
                    time.sleep(min(rem, 0.008))

                if self.stop_flag:
                    return

                # Press / hold note
                if mode == "click":
                    x, y = self.click_positions[key]
                    mouse_down_at(x, y)
                    held_mouse = True
                else:
                    key_down(key)
                    held_key = key

                pct = (idx + 1) * 100.0 / total
                t_sec = int(elapsed_song)
                timer_txt = f"⏱ {t_sec // 60}:{t_sec % 60:02d} / {self._fmt_time(total_song_dur)}"
                self.root.after(0, lambda p=pct, k=key, i=idx + 1, tt=timer_txt: self._update_progress(p, k, i, total, tt))

                # Hold note for its musical duration, staying responsive to Pause / Stop
                live_hold = max(0.03, hold_sec * speed_ratio)
                if idx + 1 < total:
                    next_gap = (perf_notes[idx + 1][0] - note_t) * speed_ratio
                    margin = 0.025 if perf_notes[idx + 1][1] == key else 0.012
                    live_hold = min(live_hold, max(0.025, next_gap - margin))

                release_wall = time.perf_counter() + live_hold
                while True:
                    if self.stop_flag:
                        return
                    if self.is_paused:
                        _release_active()
                        p0 = time.perf_counter()
                        while self.is_paused and not self.stop_flag:
                            time.sleep(0.03)
                        paused_total += time.perf_counter() - p0
                        break
                    rem = release_wall - time.perf_counter()
                    if rem <= 0:
                        break
                    time.sleep(min(rem, 0.008))

                _release_active()

            self._set_status(self._t("finished"), "", "done")
        finally:
            _release_active()
            self.is_playing = False
            self.is_paused = False
            self.root.after(0, self._on_play_finished)

    def _on_play_finished(self) -> None:
        self.play_btn.set_text(self._t("play_btn"))
        self.stop_btn.set_enabled(False)

    def _update_progress(self, pct: float, key: str, idx: int, total: int, timer_txt: str = "") -> None:
        self.progress.set(pct)
        self._apply_status(self._t("hitting", key=key, idx=idx, total=total, pct=pct), timer_txt, "active")

    def _apply_status(self, text: str, timer_text: str = "", style: str = "idle") -> None:
        palette = {
            "idle": (THEME["card_inner"], THEME["border"], THEME["ink"], THEME["muted"]),
            "active": (THEME["dark_pill"], THEME["dark_pill"], THEME["dark_pill_text"], THEME["gold"]),
            "done": ("#E5F3D8", THEME["green"], THEME["green_text"], THEME["green_text"]),
            "warn": ("#FCE7E7", THEME["coral"], THEME["coral_text"], THEME["coral_text"]),
        }
        bg_c, bd_c, fg_c, tm_c = palette.get(style, palette["idle"])
        self.status_card.config(bg=bg_c, highlightbackground=bd_c)
        self.status_label.config(text=text, bg=bg_c, fg=fg_c)
        self.timer_label.config(text=timer_text, bg=bg_c, fg=tm_c)

    def _set_status(self, text: str, timer_text: str = "", style: str = "idle") -> None:
        self.root.after(0, lambda: self._apply_status(text, timer_text, style))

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
