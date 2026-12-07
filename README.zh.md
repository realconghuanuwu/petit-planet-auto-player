# PetitPlanet-MidiPlayer 🎵

🌐 [English](README.md) | [Tiếng Việt](README.vi.md) | **简体中文** | [日本語](README.ja.md) | [한국어](README.ko.md)

一款专为 **Petit Planet** 7 键乐器（`A S D F J K L`）打造的自动演奏工具，界面简洁可爱，内置**长笛试听（Flute Preview）**功能，进游戏前即可试听旋律效果。

![PetitPlanet-MidiPlayer 界面](docs/app-preview.png)

---

## ✨ 主要功能

- **两种选曲方式**：可直接从**内置曲库**选择乐曲，或点击 **📂 上传** 导入本地 `.mid` / `.midi` 文件。
- **长笛试听（Preview）**：点击曲名旁的 **Preview** 按钮即可用长笛音色提前试听旋律。
- **便捷快捷键**：按 `F9` 开始 / 暂停，按 `F10` 停止。
- **两种演奏模式**：自动键盘按键（`A S D F J K L`）或自动点击屏幕上的 7 个音符位置。
- **多语言界面**：点击右上角 `🌐` 按钮即可在 **English / Tiếng Việt / 中文 / 日本語 / 한국어** 之间切换。

---

## 📥 下载与打开

### Windows
1. 在 Releases 页面下载 **`PetitPlanet-MidiPlayer.exe`**。
2. 双击运行 **`PetitPlanet-MidiPlayer.exe`**。
3. *(提示)* 若游戏内无法响应按键，请**右键应用 → 以管理员身份运行（Run as administrator）**。

### macOS
1. 在 Releases 页面下载 **`PetitPlanet-MidiPlayer.dmg`** 并双击打开。
2. 将 **`PetitPlanet-MidiPlayer.app`** 拖入 **Applications（应用程序）** 文件夹。
3. 首次打开若弹出安全提示，请**右键 → 打开（Open）→ 打开**。
4. 前往 **系统设置 → 隐私与安全性 → 辅助功能（Accessibility）**，勾选允许 **PetitPlanet-MidiPlayer**，以便向游戏发送按键。

---

## 🎮 使用方法

1. **选择乐曲**：
   - 从 **🎼 内置曲库** 中选择歌曲，或点击 **📂 上传** 选择电脑中的 `.mid` / `.midi` 文件。
2. **试听（可选）**：
   - 点击曲名旁的 **Preview** 试听长笛旋律，再次点击 **Stop** 即可停止。
3. **进入游戏开始演奏**：
   - 打开 **Petit Planet** 并装备乐器（长笛 / Flute）。
   - 在工具中点击 **▶ 开始 (F9)**，并在倒计时期间（默认 3 秒）**立即点击游戏窗口**。

![Petit Planet 游戏内 7 键乐器界面](docs/ingame-flute.jpg)

4. **暂停 / 停止**：
   - 随时按 **`F9`** 暂停或继续演奏。
   - 按 **`F10`** 或点击 **■ 停止** 结束演奏。

---

## ⚙ 高级设置（Advanced）

点击 **`⚙ 高级设置`** 可展开更多选项：

- **游戏内演奏方式**：
  - **按键 (`A S D F J K L`)**：默认模式，响应快且准确。
  - **点击 7 音符**：如需通过鼠标点击屏幕演奏，点击 **🎯 校准 7 音符位置**，按提示依次左键点击游戏中的第 1 至第 7 个音符即可保存（按 `ESC` 可取消）。
- **速度**：拖动滑块在 `0.50x` 至 `2.00x` 之间调节演奏快慢。
- **开始前倒计时**：设置点击开始后等待切换回游戏窗口的秒数（`0–10` 秒）。
- **主音轨 (MIDI)**：若 MIDI 文件包含多个音轨，可切换更适合主旋律的音轨。
