"""
Local build script to package AutoMusicPlayer into .exe (Windows) or .app (macOS).
Usage:
    pip install -r requirements.txt
    python build.py
"""

import subprocess
import sys


def main() -> None:
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "AutoMusicPlayer.spec"]
    print("Running:", " ".join(cmd))
    subprocess.check_call(cmd)
    if sys.platform == "darwin":
        print("\nDone! Output: dist/AutoMusicPlayer.app")
    elif sys.platform == "win32":
        print("\nDone! Output: dist\\AutoMusicPlayer.exe")
    else:
        print("\nDone! Output: dist/AutoMusicPlayer")


if __name__ == "__main__":
    main()
