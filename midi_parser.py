"""
Lightweight pure-Python parser for .mid and .txt/.md tab files.
Maps melodies cleanly to the 7 keys: A S D F J K L (C D E F G A B).
"""

from collections import defaultdict
import re
import struct

KEY_ORDER = ["A", "S", "D", "F", "J", "K", "L"]
SEMITONE_TO_KEY = {
    0: "A", 1: "A",
    2: "S",
    3: "D", 4: "D",
    5: "F", 6: "F",
    7: "J", 8: "J",
    9: "K",
    10: "L", 11: "L",
}
WHITE_SEMITONES = {0, 2, 4, 5, 7, 9, 11}


def _read_vlq(data: bytes, pos: int):
    val = 0
    while True:
        b = data[pos]
        pos += 1
        val = (val << 7) | (b & 0x7F)
        if not (b & 0x80):
            break
    return val, pos


def _best_shift_to_c_major(pitches: list[int]) -> int:
    """Find the semitone shift (-5..+6) that maximizes white-key matches."""
    if not pitches:
        return 0
    best_shift = 0
    best_score = -1
    for sh in range(-5, 7):
        score = sum(1 for p in pitches if ((p + sh) % 12) in WHITE_SEMITONES)
        # Prefer smaller shift on ties
        if score > best_score or (score == best_score and abs(sh) < abs(best_shift)):
            best_score = score
            best_shift = sh
    return best_shift


def inspect_midi_tracks(path: str) -> list[dict]:
    """Return metadata for each track with notes in a MIDI file."""
    with open(path, "rb") as f:
        data = f.read()

    if len(data) < 14 or data[:4] != b"MThd":
        raise ValueError("File không phải định dạng MIDI hợp lệ.")

    _, _, _, ntrks, div = struct.unpack(">4sIHHH", data[:14])
    pos = 14
    tracks = []

    for idx in range(ntrks):
        if pos + 8 > len(data):
            break
        _, tlen = struct.unpack(">4sI", data[pos:pos + 8])
        pos += 8
        tend = pos + tlen
        tick = 0
        running = 0
        name = ""
        note_count = 0
        pitches = []

        while pos < tend:
            delta, pos = _read_vlq(data, pos)
            tick += delta
            status = data[pos]
            if status < 0x80:
                status = running
            else:
                pos += 1
                if status < 0xF0:
                    running = status

            if status == 0xFF:
                mtype = data[pos]
                pos += 1
                mlen, pos = _read_vlq(data, pos)
                mdata = data[pos:pos + mlen]
                pos += mlen
                if mtype == 0x03 and not name:
                    name = mdata.decode("utf-8", errors="replace").strip()
            elif status in (0xF0, 0xF7):
                slen, pos = _read_vlq(data, pos)
                pos += slen
            else:
                ev = status & 0xF0
                if ev in (0xC0, 0xD0):
                    pos += 1
                else:
                    d1, d2 = data[pos], data[pos + 1]
                    pos += 2
                    if ev == 0x90 and d2 > 0:
                        note_count += 1
                        pitches.append(d1)

        if note_count > 0:
            avg_pitch = sum(pitches) / len(pitches)
            label = f"Track {idx + 1}" + (f" ({name})" if name else "") + f" — {note_count} nốt"
            tracks.append({
                "index": idx,
                "name": name,
                "label": label,
                "note_count": note_count,
                "avg_pitch": avg_pitch,
            })

    return tracks


def parse_midi(path: str, track_index: int | None = None, melody_only: bool = True) -> list[tuple[float, str]]:
    """
    Parse a MIDI file into a list of (time_seconds, key_letter) events.
    Automatically handles tempo changes, per-section key changes, and melody extraction.
    """
    with open(path, "rb") as f:
        data = f.read()

    if len(data) < 14 or data[:4] != b"MThd":
        raise ValueError("File không phải định dạng MIDI hợp lệ.")

    _, _, _, ntrks, div = struct.unpack(">4sIHHH", data[:14])
    pos = 14

    all_tempos = [(0, 500000)]  # default 120 BPM
    all_keysigs = []
    tracks_events = []

    for idx in range(ntrks):
        if pos + 8 > len(data):
            break
        _, tlen = struct.unpack(">4sI", data[pos:pos + 8])
        pos += 8
        tend = pos + tlen
        tick = 0
        running = 0
        active = {}
        events = []

        while pos < tend:
            delta, pos = _read_vlq(data, pos)
            tick += delta
            status = data[pos]
            if status < 0x80:
                status = running
            else:
                pos += 1
                if status < 0xF0:
                    running = status

            if status == 0xFF:
                mtype = data[pos]
                pos += 1
                mlen, pos = _read_vlq(data, pos)
                mdata = data[pos:pos + mlen]
                pos += mlen
                if mtype == 0x51 and mlen == 3:
                    us_per_beat = (mdata[0] << 16) | (mdata[1] << 8) | mdata[2]
                    all_tempos.append((tick, us_per_beat))
                elif mtype == 0x59 and mlen == 2:
                    sf = struct.unpack("b", mdata[:1])[0]
                    all_keysigs.append((tick, sf))
            elif status in (0xF0, 0xF7):
                slen, pos = _read_vlq(data, pos)
                pos += slen
            else:
                ev = status & 0xF0
                if ev in (0xC0, 0xD0):
                    pos += 1
                else:
                    d1, d2 = data[pos], data[pos + 1]
                    pos += 2
                    if ev == 0x90 and d2 > 0:
                        active[d1] = tick
                    elif ev == 0x80 or (ev == 0x90 and d2 == 0):
                        if d1 in active:
                            events.append((active.pop(d1), tick, d1))

        # Close any unclosed notes
        for p, st in active.items():
            events.append((st, st + div // 2, p))

        tracks_events.append(events)

    # Choose track if not specified: pick the non-empty track with highest average pitch
    if track_index is None:
        candidates = [
            (i, sum(p for _, _, p in evs) / len(evs))
            for i, evs in enumerate(tracks_events)
            if evs
        ]
        if not candidates:
            return []
        track_index = max(candidates, key=lambda x: x[1])[0]

    raw_events = sorted(tracks_events[track_index])
    if not raw_events:
        return []

    # Build tempo map (deduplicate by tick, keeping latest)
    tempo_by_tick = {}
    for t, us in all_tempos:
        tempo_by_tick[t] = us
    tempo_points = sorted(tempo_by_tick.items())

    def tick_to_sec(target_tick: int) -> float:
        sec = 0.0
        prev_t = 0
        cur_us = tempo_points[0][1]
        for t, us in tempo_points:
            if t >= target_tick:
                break
            if t > prev_t:
                sec += ((t - prev_t) / div) * (cur_us / 1_000_000.0)
                prev_t = t
            cur_us = us
        sec += ((target_tick - prev_t) / div) * (cur_us / 1_000_000.0)
        return sec

    # Extract top melody line (strip chords and accompaniment below sustained melody)
    by_t = defaultdict(list)
    for st, en, p in raw_events:
        by_t[st].append((p, en))

    mel_ticks_pitches = []
    for st in sorted(by_t):
        top_p, _ = max(by_t[st], key=lambda x: x[0])
        if melody_only:
            sustained_max = max((p for s0, e0, p in raw_events if s0 < st < e0), default=-1)
            if top_p < sustained_max and len(by_t[st]) >= 2:
                continue
            # Ignore very low bass notes when higher melody exists in the track
            if top_p < 55 and any(p >= 60 for _, _, p in raw_events):
                continue
        mel_ticks_pitches.append((st, top_p))

    if not mel_ticks_pitches:
        return []

    # Per-key-signature section optimal transposition to C major
    ks_ticks = sorted(set([0] + [kt for kt, _ in all_keysigs]))
    ks_ticks.append(10**12)
    shifts = []
    for i in range(len(ks_ticks) - 1):
        t0, t1 = ks_ticks[i], ks_ticks[i + 1]
        sec_pitches = [p for t, p in mel_ticks_pitches if t0 <= t < t1]
        sh = _best_shift_to_c_major(sec_pitches)
        shifts.append((t0, t1, sh))

    def get_shift(t: int) -> int:
        for t0, t1, sh in shifts:
            if t0 <= t < t1:
                return sh
        return 0

    # Convert to (seconds_from_start, key_letter)
    first_sec = tick_to_sec(mel_ticks_pitches[0][0])
    result = []
    for st, p in mel_ticks_pitches:
        tp = p + get_shift(st)
        key = SEMITONE_TO_KEY[tp % 12]
        result.append((tick_to_sec(st) - first_sec, key))

    return result


def parse_text_tab(path: str, step_seconds: float = 0.28) -> list[tuple[float, str]]:
    """
    Parse a .txt or .md tab file containing keys A S D F J K L and pauses (—, -).
    """
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()

    # If markdown has fenced code blocks, extract only inside them to avoid headings
    code_blocks = re.findall(r"```[^\n]*\n(.*?)```", text, flags=re.DOTALL)
    content = "\n".join(code_blocks) if code_blocks else text

    valid_keys = set(KEY_ORDER)
    result = []
    cur_time = 0.0

    for line in content.splitlines():
        tokens = line.strip().split()
        if not tokens:
            continue
        has_note = False
        for tok in tokens:
            up = tok.upper().strip("()[].,")
            if up in valid_keys:
                result.append((cur_time, up))
                cur_time += step_seconds
                has_note = True
            elif tok in ("—", "-", "|", "/"):
                cur_time += step_seconds * 0.85
        if has_note:
            cur_time += step_seconds * 0.5

    return result
