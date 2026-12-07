# PetitPlanet-MidiPlayer 🎵

🌐 [English](README.md) | **Tiếng Việt** | [简体中文](README.zh.md) | [日本語](README.ja.md) | [한국어](README.ko.md)

Công cụ hỗ trợ tự động chơi nhạc từ file MIDI cho nhạc cụ 7 phím (`A S D F J K L`) trong game **Petit Planet**, giao diện đơn giản, dễ dùng và có sẵn tính năng nghe thử tiếng sáo (**Flute Preview**).

![Giao diện PetitPlanet-MidiPlayer](docs/app-preview.png)

---

## ✨ Tính năng chính

- **2 cách chọn nhạc**: Chọn nhanh bài có sẵn trong app hoặc bấm **📂 Upload** file `.mid` / `.midi` từ máy của bạn.
- **Nghe thử trước khi chơi (Preview)**: Bấm nút **Preview** ngay cạnh tên bài để nghe trước giai điệu bằng tiếng sáo.
- **Phím tắt tiện lợi**: `F9` để Bắt đầu / Tạm dừng, `F10` để Dừng.
- **2 chế độ chơi**: Bấm phím tự động (`A S D F J K L`) hoặc tự click chuột vào 7 nốt trên màn hình.
- **Hỗ trợ đa ngôn ngữ**: Chuyển nhanh giữa **Tiếng Việt, English, 中文, 日本語, 한국어** bằng nút `🌐` ở góc trên.

---

## 📥 Cách tải và mở ứng dụng

### Trên Windows
1. Tải file **`PetitPlanet-MidiPlayer.exe`** ở mục Releases.
2. Mở file **`PetitPlanet-MidiPlayer.exe`** để sử dụng.
3. *(Lưu ý)* Nếu vào game mà nhân vật không tự đánh nốt, hãy **chuột phải vào app → Run as administrator** (Chạy với quyền Quản trị viên).

### Trên macOS
1. Tải file **`PetitPlanet-MidiPlayer.dmg`** ở mục Releases và mở lên.
2. Kéo **`PetitPlanet-MidiPlayer.app`** vào thư mục **Applications**.
3. Lần đầu mở, nếu macOS hiện cảnh báo bảo mật: bấm **chuột phải → Open → Open**.
4. Vào **System Settings → Privacy & Security → Accessibility** và bật cho phép **PetitPlanet-MidiPlayer** để app có thể bấm phím vào game.

---

## 🎮 Hướng dẫn sử dụng

1. **Chọn bài nhạc**:
   - Chọn bài từ danh sách **🎼 Có sẵn**, hoặc bấm **📂 Upload** để chọn file `.mid` / `.midi` trên máy.
2. **Nghe thử (tuỳ chọn)**:
   - Bấm nút **Preview** cạnh tên bài để nghe thử giai điệu sáo, bấm lại **Stop** để tắt.
3. **Vào game & phát nhạc**:
   - Mở game **Petit Planet** và cầm nhạc cụ (Flute) lên.
   - Bấm **▶ Bắt đầu (F9)** trên app, sau đó **click ngay vào cửa sổ game** trong lúc app đếm ngược (mặc định 3 giây).

![Giao diện nhạc cụ 7 phím trong game Petit Planet](docs/ingame-flute.jpg)

4. **Tạm dừng / Dừng**:
   - Nhấn **`F9`** bất cứ lúc nào để Tạm dừng / Tiếp tục.
   - Nhấn **`F10`** hoặc bấm **■ Dừng** để dừng hẳn.

---

## ⚙ Tùy chọn nâng cao (Advanced)

Bấm vào thanh **`⚙ Nâng cao (Advanced)`** để mở rộng các thiết lập bổ sung:

- **Cách chơi trong game**:
  - **Bấm phím (`A S D F J K L`)**: Mặc định, nhanh và chính xác.
  - **Click 7 nốt**: Dùng khi bạn muốn app tự click chuột lên màn hình. Bấm **🎯 Chấm vị trí 7 nốt** rồi click lần lượt từ nốt 1 đến nốt 7 trong game để lưu vị trí (nhấn `ESC` nếu muốn huỷ).
- **Tốc độ**: Kéo thanh trượt từ `0.50x` đến `2.00x` để đánh chậm hoặc nhanh hơn.
- **Đếm ngược trước khi đánh**: Chỉnh số giây chờ để kịp click vào cửa sổ game (`0–10` giây).
- **Âm chính (MIDI)**: Nếu file nhạc có nhiều lớp âm thanh (nhiều track), bạn có thể đổi track khác nghe hay hơn.
