"""Run: python3 tests/test_convert.py"""
import importlib.util
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      "..", "skills", "download-read-aloud", "scripts", "convert.py")
spec = importlib.util.spec_from_file_location("convert", SCRIPT)
convert = importlib.util.module_from_spec(spec)
spec.loader.exec_module(convert)


def frame(op, data):
    n = len(data)
    size = bytes([n]) if n < 126 else b"\x7e" + struct.pack(">H", n)
    return bytes([op]) + size + data


PACKET = b"\xf8\xff\xfe"  # one 20 ms frame of Opus silence


def stream(count=100, ms=2000, end=True):
    tail = json.dumps({"type": "SpeechComplete", "audio_sent_ms": ms}).encode()
    return frame(0x82, PACKET) * count + frame(0x89, b"") + (frame(0x81, tail) if end else b"")


class Tests(unittest.TestCase):
    def run_script(self, data, env=None):
        with tempfile.TemporaryDirectory() as d:
            raw, out = os.path.join(d, "raw.bin"), os.path.join(d, "a.mp3")
            with open(raw, "wb") as f:
                f.write(data)
            open(out, "w").close()  # name already taken
            r = subprocess.run([sys.executable, SCRIPT, raw, out], capture_output=True, text=True, env=env)
            return r, sorted(os.listdir(d)), os.path.getsize(out)

    def test_complete_and_never_overwrites(self):
        r, files, old = self.run_script(stream())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("COMPLETE", r.stdout)
        self.assertEqual(old, 0)
        self.assertEqual(len(files), 3)

    def test_without_ffmpeg(self):
        r, files, _ = self.run_script(stream(), env={"PATH": ""})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("a.opus", files)

    def test_short_audio_is_flagged(self):
        self.assertEqual(self.run_script(stream(count=50))[0].returncode, 2)

    def test_missing_end_marker_is_flagged(self):
        self.assertEqual(self.run_script(stream(end=False))[0].returncode, 2)

    def test_bad_input_fails(self):
        for data in (b"", b"<html>nope</html>", stream()[:-5]):
            r = self.run_script(data)[0]
            self.assertEqual(r.returncode, 1)
            self.assertIn("ERROR", r.stderr)

    def test_large_packets(self):
        packets, _ = convert.parse(frame(0x82, b"\xf8" + b"x" * 1200) * 200)
        with tempfile.TemporaryDirectory() as d:
            convert.write_ogg(packets, os.path.join(d, "a.opus"))


if __name__ == "__main__":
    unittest.main()
