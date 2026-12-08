"""
Flute (and future instrument) audio preview engine.
Pure Python + ctypes (winmm.dll) + numpy (with stdlib fallback).
Loads 7 note samples from samples/<instrument>/{A,S,D,F,J,K,L}.wav,
or synthesizes warm flute tones if samples are not yet recorded.
"""

import ctypes
import os
import random
import shutil
import subprocess
import sys
import tempfile
import wave
from typing import Iterable

import numpy as np

from midi_parser import shape_performance

SAMPLE_RATE = 44100
KEY_ORDER = ["A", "S", "D", "F", "J", "K", "L"]
# C5 D5 E5 F5 G5 A5 B5 (cozy flute register)
FLUTE_FREQS = {
    "A": 523.25,
    "S": 587.33,
    "D": 659.25,
    "F": 698.46,
    "J": 783.99,
    "K": 880.00,
    "L": 987.77,
}

BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
SAMPLES_DIR = os.path.join(BASE_DIR, "samples")

_winmm = ctypes.windll.winmm if sys.platform == "win32" else None


def _mci(cmd: str) -> str:
    if _winmm is None:
        return ""
    buf = ctypes.create_unicode_buffer(512)
    _winmm.mciSendStringW(cmd, buf, 511, 0)
    return buf.value


def get_instrument_dir(instrument: str = "flute") -> str:
    return os.path.join(SAMPLES_DIR, instrument)


def has_recorded_samples(instrument: str = "flute") -> bool:
    d = get_instrument_dir(instrument)
    return all(os.path.exists(os.path.join(d, f"{k}.wav")) for k in KEY_ORDER)


def _synthesize_flute_note(freq: float, duration: float = 0.85) -> np.ndarray:
    """Synthesize a soft, breathy, cozy game-style flute tone (mono float32)."""
    n = int(SAMPLE_RATE * duration)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)

    # Gentle vibrato after attack
    vib_depth = 0.004 * np.clip((t - 0.08) / 0.2, 0.0, 1.0)
    phase = 2.0 * np.pi * freq * (t + vib_depth * np.sin(2.0 * np.pi * 5.2 * t) / (2.0 * np.pi * 5.2))

    # Fundamental + soft 2nd/3rd harmonics for warm wooden/bamboo flute timbre
    tone = (
        0.78 * np.sin(phase)
        + 0.18 * np.sin(2.0 * phase)
        + 0.05 * np.sin(3.0 * phase)
    )

    # Subtle breathy air puff on attack
    rng = np.random.default_rng(int(freq * 100))
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    # Simple 1-pole lowpass on noise
    breath = np.zeros_like(noise)
    alpha = 0.15
    acc = 0.0
    for i in range(n):
        acc = acc + alpha * (noise[i] - acc)
        breath[i] = acc
    breath_env = np.exp(-t * 14.0) * 0.14

    # Smooth ADSR envelope
    attack = np.clip(t / 0.045, 0.0, 1.0)
    decay = np.exp(-np.maximum(0.0, t - 0.045) * 2.2)
    release_len = int(SAMPLE_RATE * 0.12)
    env = attack * decay
    if release_len < n:
        env[-release_len:] *= np.linspace(1.0, 0.0, release_len, dtype=np.float32)

    sig = (tone * env + breath * breath_env) * 0.55
    return sig.astype(np.float32)


def ensure_default_flute_samples(overwrite: bool = False) -> None:
    """Populate samples/flute/*.wav from samples/flute_default (or synthesize if absent)."""
    d = get_instrument_dir("flute")
    default_dir = os.path.join(SAMPLES_DIR, "flute_default")
    os.makedirs(d, exist_ok=True)
    for key in KEY_ORDER:
        p = os.path.join(d, f"{key}.wav")
        if overwrite or not os.path.exists(p):
            backup = os.path.join(default_dir, f"{key}.wav")
            if os.path.exists(backup):
                shutil.copy2(backup, p)
                continue
            sig = _synthesize_flute_note(FLUTE_FREQS[key])
            pcm = np.clip(sig * 32767.0, -32768, 32767).astype(np.int16)
            with wave.open(p, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(SAMPLE_RATE)
                wf.writeframes(pcm.tobytes())


def restore_default_samples(instrument: str = "flute") -> None:
    """Restore default samples for an instrument (prefers samples/<instrument>_default)."""
    if instrument == "flute":
        ensure_default_flute_samples(overwrite=True)


def _load_wav_mono_float(path: str) -> np.ndarray:
    with wave.open(path, "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())

    if sw == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 4:
        data = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    elif sw == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    else:
        raise ValueError(f"Unsupported WAV sample width: {sw}")

    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)

    if sr != SAMPLE_RATE and len(data) > 1:
        new_len = int(len(data) * SAMPLE_RATE / sr)
        x_old = np.linspace(0.0, 1.0, len(data), endpoint=False)
        x_new = np.linspace(0.0, 1.0, new_len, endpoint=False)
        data = np.interp(x_new, x_old, data).astype(np.float32)

    return data


def load_instrument_samples(instrument: str = "flute") -> dict[str, np.ndarray]:
    if instrument == "flute":
        ensure_default_flute_samples()
    d = get_instrument_dir(instrument)
    samples: dict[str, np.ndarray] = {}
    for key in KEY_ORDER:
        p = os.path.join(d, f"{key}.wav")
        if os.path.exists(p):
            s = _load_wav_mono_float(p)
        else:
            s = _synthesize_flute_note(FLUTE_FREQS[key])
        # Soft 8ms attack to avoid any harsh transient click
        att = min(int(0.008 * SAMPLE_RATE), len(s))
        if att > 1:
            s = s.copy()
            s[:att] *= np.linspace(0.0, 1.0, att, dtype=np.float32)
        samples[key] = s
    return samples


def _soften_harsh_highs(sig: np.ndarray, cutoff_hz: float = 3200.0) -> np.ndarray:
    """Apply a gentle low-pass filter to warm up bright/piercing flute highs."""
    try:
        from scipy.signal import butter, sosfilt
        sos = butter(2, cutoff_hz / (0.5 * SAMPLE_RATE), btype="low", output="sos")
        return sosfilt(sos, sig).astype(np.float32)
    except Exception:
        return sig


def _shape_sample_duration(sample: np.ndarray, hold_sec: float) -> np.ndarray:
    """Shape a recorded/synthesized note sample to match `hold_sec` smoothly."""
    release_sec = 0.095
    target_len = max(int(0.06 * SAMPLE_RATE), int((hold_sec + release_sec) * SAMPLE_RATE))

    if target_len <= len(sample):
        out = sample[:target_len].copy()
    else:
        # Smoothly loop the steady middle body with crossfade for sustained long notes
        n = len(sample)
        loop_start = int(n * 0.22)
        loop_end = int(n * 0.72)
        if loop_end - loop_start < int(0.06 * SAMPLE_RATE):
            out = sample.copy()
        else:
            body = sample[loop_start:loop_end]
            # Ping-pong crossfaded body avoids phase clicks
            xf = min(int(0.025 * SAMPLE_RATE), len(body) // 4)
            rev = body[::-1].copy()
            if xf > 1:
                fade_out = np.linspace(1.0, 0.0, xf, dtype=np.float32)
                fade_in = np.linspace(0.0, 1.0, xf, dtype=np.float32)
                cycle = np.concatenate([
                    body[:-xf],
                    body[-xf:] * fade_out + rev[:xf] * fade_in,
                    rev[xf:-xf],
                    rev[-xf:] * fade_out + body[:xf] * fade_in,
                ])
            else:
                cycle = np.concatenate([body, rev])

            head = sample[:loop_start]
            needed = max(0, target_len - len(head))
            reps = (needed // len(cycle)) + 2
            sustain_part = np.tile(cycle, reps)[:needed]
            # Subtle natural breath decay on very long holds
            t_sus = np.linspace(0.0, needed / SAMPLE_RATE, needed, endpoint=False, dtype=np.float32)
            sustain_part = sustain_part * np.exp(-t_sus * 0.45)
            out = np.concatenate([head, sustain_part])

    # Apply smooth release tail starting around `hold_sec`
    rel_len = min(int(release_sec * SAMPLE_RATE), len(out))
    if rel_len > 1:
        # Cosine fade-out feels much smoother than linear
        t_rel = np.linspace(0.0, np.pi * 0.5, rel_len, dtype=np.float32)
        out[-rel_len:] *= np.cos(t_rel)
    return out


def render_preview_wav(
    notes: Iterable[tuple[float, str]] | Iterable[tuple[float, str, float]],
    speed: float = 1.0,
    instrument: str = "flute",
    sustain: bool = True,
    humanize: bool = True,
) -> tuple[str, float]:
    """Mix notes into a temporary WAV file and return (wav_path, duration_seconds)."""
    note_list = list(notes)
    if not note_list:
        raise ValueError("Không có nốt nhạc để nghe thử.")

    perf_notes = shape_performance(
        note_list,
        speed=speed,
        sustain=sustain,
        humanize=humanize,
    )
    samples = load_instrument_samples(instrument)
    max_end = max(t + max(h, len(samples[k]) / SAMPLE_RATE) for t, k, h in perf_notes if k in samples)
    total_dur = max_end + 0.25
    mix = np.zeros(int(total_dur * SAMPLE_RATE) + 1, dtype=np.float32)

    rng = random.Random(1337)
    for note_t, key, hold_sec in perf_notes:
        s = samples.get(key)
        if s is None:
            continue
        shaped_s = _shape_sample_duration(s, hold_sec) if sustain else s
        gain = rng.uniform(0.92, 1.06) if humanize else 1.0
        start_idx = int(note_t * SAMPLE_RATE)
        end_idx = start_idx + len(shaped_s)
        if end_idx > len(mix):
            end_idx = len(mix)
        mix[start_idx:end_idx] += shaped_s[: end_idx - start_idx] * gain

    mix = _soften_harsh_highs(mix, cutoff_hz=3200.0)
    peak = float(np.max(np.abs(mix)))
    if peak > 0.01:
        mix = mix * (0.38 / peak)

    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    fd, tmp_path = tempfile.mkstemp(prefix="midi_preview_", suffix=".wav")
    os.close(fd)
    with wave.open(tmp_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())

    return tmp_path, perf_notes[-1][0] + perf_notes[-1][2] + 0.25


class AudioPreviewPlayer:
    """Async WAV preview player (Windows MCI / macOS afplay)."""

    ALIAS = "midi_auto_preview"

    def __init__(self) -> None:
        self._current_path: str | None = None
        self._proc: subprocess.Popen | None = None
        self.is_playing = False

    def play(self, wav_path: str) -> None:
        self.stop()
        self._current_path = wav_path
        if sys.platform == "win32":
            _mci(f'open "{wav_path}" type waveaudio alias {self.ALIAS}')
            _mci(f"play {self.ALIAS}")
        elif sys.platform == "darwin":
            self._proc = subprocess.Popen(["afplay", wav_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            self._proc = subprocess.Popen(["aplay", wav_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.is_playing = True

    def mode(self) -> str:
        if not self.is_playing:
            return "stopped"
        if sys.platform == "win32":
            return _mci(f"status {self.ALIAS} mode").strip().lower()
        if self._proc is None or self._proc.poll() is not None:
            return "stopped"
        return "playing"

    def stop(self) -> None:
        if sys.platform == "win32":
            if self.is_playing or self._current_path:
                _mci(f"stop {self.ALIAS}")
                _mci(f"close {self.ALIAS}")
        elif self._proc is not None:
            if self._proc.poll() is None:
                self._proc.terminate()
            self._proc = None
        self.is_playing = False
        if self._current_path and os.path.exists(self._current_path):
            try:
                os.remove(self._current_path)
            except OSError:
                pass
        self._current_path = None
