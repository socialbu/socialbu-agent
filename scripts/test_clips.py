#!/usr/bin/env python3
"""Render small videos with the clip script and check what ends up on screen. Uses no network."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/viral-video-hooks/scripts/clips.py"
RED, GREEN, BLUE, WHITE = "0xFF0000", "0x00FF00", "0x0000FF", "0xFFFFFF"


class ClipsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def make(self, name, source, *options):
        path = self.folder / name
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", source, *options, str(path)], check=True)
        return path

    def render(self, command, *arguments):
        output = self.folder / "out.mp4"
        result = subprocess.run([sys.executable, str(SCRIPT), command, *map(str, arguments), "-o", str(output)], capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(output)],
                              capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual("1080,1920", size)
        return output

    def color(self, video, second, x, y):
        """The strongest channels of one pixel, such as "r" for red or "rgb" for white."""
        pixel = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(video), "-frames:v", "1",
                                "-vf", f"format=rgb24,crop=1:1:{x}:{y}", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        return "".join(name for name, value in zip("rgb", pixel) if value > 150)

    def test_hook_plays_first_and_loses_its_black_bars(self):
        hook = self.make("hook.mp4", f"color={RED}:s=180x240:r=30:d=2,pad=180:320:0:40:black")
        video = self.make("video.mp4", f"color={BLUE}:s=180x320:r=30:d=2")
        output = self.render("hook", hook, video, "--length", 1, "--text", "Wait for it")
        self.assertEqual("r", self.color(output, 0.5, 40, 20))
        self.assertEqual("b", self.color(output, 1.5, 40, 20))

    def test_transparent_cutout_appears_on_time_at_the_bottom(self):
        cutout = self.make("cutout.webm", f"color={WHITE}:s=80x80:r=30:d=1,format=yuva420p,pad=320:180:120:50:black@0", "-c:v", "libvpx-vp9")
        video = self.make("video.mp4", f"color={BLUE}:s=180x320:r=30:d=3")
        output = self.render("meme", cutout, video, "--at", 1)
        self.assertEqual("b", self.color(output, 0.5, 540, 1800))
        self.assertEqual("rgb", self.color(output, 1.5, 540, 1800))
        self.assertEqual("b", self.color(output, 1.5, 540, 200))

    def test_picture_fills_the_green_area_of_a_scene(self):
        scene = self.make("scene.mp4", f"color={RED}:s=360x640:r=30:d=1,drawbox=x=60:y=100:w=200:h=160:color={GREEN}:t=fill")
        picture = self.make("picture.png", f"color={BLUE}:s=300x240", "-frames:v", "1")
        output = self.render("meme", scene, picture, "--inside")
        for x, y in ((200, 320), (760, 760)):
            self.assertEqual("b", self.color(output, 0.5, x, y))
        self.assertEqual("r", self.color(output, 0.5, 540, 1500))


if __name__ == "__main__":
    unittest.main()
