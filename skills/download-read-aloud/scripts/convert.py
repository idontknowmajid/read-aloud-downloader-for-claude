#!/usr/bin/env python3
"""Turn a raw claude.ai Read aloud stream into an MP3 (or .opus without ffmpeg).

Usage: convert.py RAW_FILE OUTPUT.mp3

The stream is a run of WebSocket-style frames. Binary frames each hold one Opus
packet; a text frame, SpeechComplete, gives the total length, which is used to
check that nothing is missing. Uses only the Python standard library.
"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

CRC = []
for x in range(256):
    r = x << 24
    for _ in range(8):
        r = ((r << 1) ^ 0x04C11DB7 if r & 0x80000000 else r << 1) & 0xFFFFFFFF
    CRC.append(r)


def parse(data):
    """Return (opus packets, expected length in ms or None)."""
    packets, expected, i = [], None, 0
    while i < len(data):
        if i + 2 > len(data):
            raise ValueError("stream is cut off")
        op, size = data[i], data[i + 1]
        i += 2
        if op not in (0x81, 0x82, 0x88, 0x89, 0x8A) or size & 0x80:
            raise ValueError(f"unknown data at byte {i - 2}; the stream format may have changed")
        if size in (126, 127):
            n = 2 if size == 126 else 8
            size = int.from_bytes(data[i:i + n], "big")
            i += n
        payload = data[i:i + size]
        if len(payload) != size:
            raise ValueError("stream is cut off")
        i += size
        if op == 0x82 and payload:
            packets.append(payload)
        elif op == 0x81:
            try:
                msg = json.loads(payload)
            except ValueError:
                continue
            if isinstance(msg, dict) and msg.get("type") == "SpeechComplete":
                expected = msg.get("audio_sent_ms")
    if not packets:
        raise ValueError("no audio in this file")
    return packets, expected


def samples(p):
    """Length of one Opus packet in 48 kHz samples (RFC 6716, section 3.1)."""
    config, code = p[0] >> 3, p[0] & 3
    if code == 3 and len(p) < 2:
        raise ValueError("bad audio packet")
    frames = (1, 2, 2)[code] if code < 3 else p[1] & 63
    if config < 12:
        size = (480, 960, 1920, 2880)[config & 3]
    elif config < 16:
        size = (480, 960)[config & 1]
    else:
        size = (120, 240, 480, 960)[config & 3]
    return size * frames


def write_ogg(packets, path):
    """Wrap the packets in an Ogg container without re-encoding (RFC 7845)."""
    seq = 0
    with open(path, "wb") as out:
        def page(group, granule, flags):
            nonlocal seq
            lacing = b"".join(b"\xff" * (len(p) // 255) + bytes([len(p) % 255]) for p in group)
            d = (b"OggS" + struct.pack("<BBqIII", 0, flags, granule, 1, seq, 0)
                 + bytes([len(lacing)]) + lacing + b"".join(group))
            c = 0
            for x in d:
                c = ((c << 8) & 0xFFFFFFFF) ^ CRC[(c >> 24) ^ x]
            out.write(d[:22] + struct.pack("<I", c) + d[26:])
            seq += 1

        channels = 2 if packets[0][0] & 4 else 1
        page([b"OpusHead" + struct.pack("<BBHIhB", 1, channels, 0, 48000, 0, 0)], 0, 2)
        page([b"OpusTags" + struct.pack("<I", 0) + struct.pack("<I", 0)], 0, 0)
        # Each page allows 255 lacing bytes; fill it without splitting a packet.
        groups, used = [[]], 0
        for p in packets:
            need = len(p) // 255 + 1
            if groups[-1] and (used + need > 255 or len(groups[-1]) == 50):
                groups.append([])
                used = 0
            groups[-1].append(p)
            used += need
        granule = 0
        for n, group in enumerate(groups):
            granule += sum(map(samples, group))
            page(group, granule, 4 if n == len(groups) - 1 else 0)


def free_name(path):
    """Never overwrite: add (2), (3)... if the name is taken."""
    base, ext = os.path.splitext(path)
    n = 2
    while os.path.exists(path):
        path = f"{base} ({n}){ext}"
        n += 1
    return path


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    raw, target = sys.argv[1:]
    try:
        with open(raw, "rb") as f:
            packets, expected = parse(f.read())
        ms = sum(map(samples, packets)) / 48
    except (OSError, ValueError) as e:
        sys.exit(f"ERROR: {e}")

    base = os.path.splitext(target)[0]
    ffmpeg = shutil.which("ffmpeg")
    with tempfile.TemporaryDirectory() as tmp:
        ogg = os.path.join(tmp, "audio.opus")
        write_ogg(packets, ogg)
        if ffmpeg:
            mp3 = os.path.join(tmp, "audio.mp3")
            r = subprocess.run([ffmpeg, "-v", "error", "-i", ogg, "-c:a", "libmp3lame", "-q:a", "2", mp3],
                               stdin=subprocess.DEVNULL, capture_output=True, text=True)
            if r.returncode:
                sys.exit(f"ERROR: ffmpeg failed: {r.stderr.strip()}")
            target = free_name(base + ".mp3")
            shutil.copyfile(mp3, target)
        else:
            target = free_name(base + ".opus")
            shutil.copyfile(ogg, target)
            print("NOTE: ffmpeg not found, so this is an .opus file (original quality).")

    print(f"SAVED: {target}")
    print(f"LENGTH: {int(ms // 60000)}:{ms % 60000 / 1000:04.1f}")
    if expected is None:
        print("INCOMPLETE?: the server's end marker is missing, so the audio may be cut short.")
        sys.exit(2)
    if abs(ms - expected) > 100:
        print(f"INCOMPLETE: got {ms / 1000:.1f}s of {expected / 1000:.1f}s.")
        sys.exit(2)
    print("COMPLETE: length matches the server's total.")


if __name__ == "__main__":
    main()
