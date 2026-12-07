# PetitPlanet-MidiPlayer 🎵

🌐 **English** | [Tiếng Việt](README.vi.md) | [简体中文](README.zh.md) | [日本語](README.ja.md) | [한국어](README.ko.md)

A cozy, easy-to-use auto music player for 7-key instruments (`A S D F J K L`) in **Petit Planet**, featuring a built-in **Flute Preview** so you can listen to any MIDI melody before playing in-game.

![PetitPlanet-MidiPlayer UI](docs/app-preview.png)

---

## ✨ Features

- **2 ways to load music**: Pick from the **Built-in** MIDI library or click **📂 Upload** to open your own `.mid` / `.midi` file.
- **Flute Preview**: Click **Preview** next to the song name to hear how it sounds on the Flute before starting.
- **Quick Hotkeys**: Press `F9` to Start / Pause, and `F10` to Stop.
- **2 input modes**: Automatic keyboard presses (`A S D F J K L`) or clicking the 7 on-screen notes.
- **Multi-language UI**: Switch between **English, Tiếng Việt, 中文, 日本語, 한국어** anytime using the `🌐` button.

---

## 📥 Download & Setup

### Windows
1. Download **`PetitPlanet-MidiPlayer.exe`** from the Releases page.
2. Double-click **`PetitPlanet-MidiPlayer.exe`** to open the app.
3. *(Tip)* If the game ignores key presses, **right-click the app → Run as administrator**.

### macOS
1. Download **`PetitPlanet-MidiPlayer.dmg`** from the Releases page and open it.
2. Drag **`PetitPlanet-MidiPlayer.app`** into your **Applications** folder.
3. On first launch, if macOS shows a security prompt, **right-click → Open → Open**.
4. Open **System Settings → Privacy & Security → Accessibility** and enable **PetitPlanet-MidiPlayer** so it can send keystrokes to the game.

---

## 🎮 How to Use

1. **Pick a song**:
   - Choose a song from **🎼 Built-in**, or click **📂 Upload** to select a `.mid` / `.midi` file from your computer.
2. **Preview (optional)**:
   - Click **Preview** next to the song name to listen to the Flute melody; click **Stop** to stop previewing.
3. **Play in-game**:
   - Open **Petit Planet** and equip your instrument (Flute).
   - Click **▶ Start (F9)** in the app, then **immediately click into the game window** during the countdown (default 3 seconds).

![Petit Planet 7-Key Flute UI](docs/ingame-flute.jpg)

4. **Pause / Stop**:
   - Press **`F9`** anytime to Pause / Resume.
   - Press **`F10`** or click **■ Stop** to stop playback.

---

## ⚙ Advanced Settings

Click **`⚙ Advanced`** to expand extra options:

- **Input mode in game**:
  - **Key press (`A S D F J K L`)**: Default, fast and accurate.
  - **Click 7 notes**: Use this if you want the app to click the 7 note buttons on screen. Click **🎯 Calibrate 7 notes** and left-click notes 1 to 7 in-game to save their positions (press `ESC` to cancel).
- **Speed**: Drag the slider between `0.50x` and `2.00x` to play slower or faster.
- **Countdown before start**: Adjust how many seconds to wait before playing (`0–10` seconds).
- **Main Track (MIDI)**: Switch to a different MIDI track if a song has multiple instrument layers.
