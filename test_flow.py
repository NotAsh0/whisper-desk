import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch

import imageio_ffmpeg
from yt_dlp.extractor.youtube import YoutubeIE

from engine import decode, render, stamp, youtube
from models import HOME


class Flow(unittest.TestCase):
    def test_timing(self):
        self.assertEqual(stamp(3599.9999), "01:00:00,000")
        data = {"segments": [dict(start=0, end=1, text="old")]}
        with self.assertRaises(ValueError):
            render(data, "one\ntwo", "srt")
        self.assertIn("வணக்கம்", render(data, "வணக்கம்", "json"))

    def test_download(self):
        with tempfile.TemporaryDirectory() as folder:
            video = Path(folder) / "clip.mp4"
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error",
                            "-f", "lavfi", "-i", "color=s=160x90", "-i", str(HOME/"sample.wav"),
                            "-shortest", "-c:v", "mpeg4", "-c:a", "aac", str(video)], check=True)
            handler = functools.partial(SimpleHTTPRequestHandler, directory=folder)
            with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                Thread(target=server.serve_forever, daemon=True).start()
                info = dict(id="aaaaaaaaaaa", title="Local speech",
                            url=f"http://127.0.0.1:{server.server_port}/clip.mp4", ext="mp4")
                try:
                    with patch.object(YoutubeIE, "_real_extract", return_value=info):
                        path = youtube("https://youtu.be/aaaaaaaaaaa", folder, lambda s: None)
                    self.assertEqual(video.read_bytes(), Path(path).read_bytes())
                    self.assertGreater(len(decode(path)), 14*16000)
                finally:
                    server.shutdown()
