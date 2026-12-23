"""Write frames to an MP4 or a GIF.

    from video import VideoWriter
    with VideoWriter("life.mp4", fps=30) as vw:      # or "life.gif"
        for frame in frames:                          # HxWx3 uint8 numpy array or PIL image
            vw.add(frame)

GIF needs only Pillow. MP4 needs an ffmpeg binary: the one on your PATH, or the
one that ships with `pip install imageio-ffmpeg`. If neither exists, asking for
an .mp4 tells you so and writes a .gif next to it instead.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image


def find_ffmpeg() -> str | None:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg  # optional: pip install imageio-ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _as_array(frame) -> np.ndarray:
    if isinstance(frame, Image.Image):
        frame = np.asarray(frame.convert("RGB"))
    frame = np.asarray(frame)
    if frame.dtype != np.uint8:
        frame = np.clip(frame, 0, 255).astype(np.uint8)
    if frame.ndim == 2:
        frame = np.repeat(frame[..., None], 3, axis=2)
    return np.ascontiguousarray(frame[..., :3])


class VideoWriter:
    def __init__(self, path: str | os.PathLike, fps: int = 30, crf: int = 20,
                 gif_max_side: int = 640, gif_max_mb: float = 8.0):
        self.path = Path(path)
        self.fps = fps
        self.crf = crf
        self.gif_max_side = gif_max_side
        self.gif_max_mb = gif_max_mb
        self.kind = self.path.suffix.lower().lstrip(".")
        if self.kind not in ("mp4", "gif"):
            raise ValueError("output must end in .mp4 or .gif")
        self.ffmpeg = find_ffmpeg() if self.kind == "mp4" else None
        if self.kind == "mp4" and not self.ffmpeg:
            print("No ffmpeg found (install ffmpeg, or `pip install imageio-ffmpeg`). Writing a GIF instead.")
            self.path = self.path.with_suffix(".gif")
            self.kind = "gif"
        self.proc = None
        self.frames: list[Image.Image] = []
        self.size = None
        self.count = 0

    def add(self, frame) -> None:
        arr = _as_array(frame)
        h, w = arr.shape[:2]
        if self.kind == "mp4":
            if self.proc is None:
                self.size = (w - w % 2, h - h % 2)  # x264 needs even sizes
                self.proc = subprocess.Popen(
                    [self.ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                     "-s", f"{self.size[0]}x{self.size[1]}", "-r", str(self.fps), "-i", "-",
                     "-c:v", "libx264", "-preset", "medium", "-crf", str(self.crf),
                     "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(self.path)],
                    stdin=subprocess.PIPE)
            self.proc.stdin.write(arr[: self.size[1], : self.size[0]].tobytes())
        else:
            im = Image.fromarray(arr)
            scale = self.gif_max_side / max(w, h)
            if scale < 1:
                im = im.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
            self.frames.append(im)
        self.count += 1

    def close(self) -> Path:
        if self.kind == "mp4":
            if self.proc:
                self.proc.stdin.close()
                self.proc.wait()
        elif self.frames:
            frames, fps = self.frames, self.fps
            while True:
                self._save_gif(frames, fps)
                mb = self.path.stat().st_size / 1e6
                if mb <= self.gif_max_mb or len(frames) < 20:
                    break
                frames, fps = frames[::2], max(1, fps // 2)  # too big: keep every other frame
            self.frames = []
        return self.path

    def _save_gif(self, frames, fps) -> None:
        pal = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
        pal[0].save(self.path, save_all=True, append_images=pal[1:], loop=0,
                    duration=round(1000 / fps), optimize=True, disposal=1)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()
