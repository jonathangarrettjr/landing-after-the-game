"""Six short excerpts for the source gallery. The movie supplies every frame.

Run with the same Python as studio.py. FFmpeg decodes each excerpt from
a closed group of pictures. Every second frame goes into the preview.
The output is a silent animated WebP, without generated in-between frames.
"""
from pathlib import Path
import argparse
import hashlib
import math
import subprocess

import imageio_ffmpeg
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parents[1]
MASTER = HERE / "renders" / "The Landing After the Game - 4K.mp4"
WEB = HERE / "gallery" / "Saturday.webp"
# Start frames in Blender. Each excerpt runs for 48 frames in the 24p film.
WINDOWS = (73, 409, 1153, 1789, 2353, 2965)
DURATION = 48
STEP = 2


def excerpts(source, windows, width):
    height = width * 9 // 16
    for first in windows:
        # Use presentation time. FFmpeg seeks to the preceding keyframe
        # and discards pictures before the requested start.
        change = (f"select=not(mod(n\\,{STEP})),"
                  f"scale={width}:{height}:flags=lanczos+accurate_rnd+full_chroma_int"
                  ":in_range=tv:in_color_matrix=bt709:out_range=pc,format=rgb24")
        args = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error",
                "-threads", "2", "-filter_threads", "1",
                "-ss", f"{(first-1)/24:.9f}", "-i", str(source),
                "-map", "0:v:0", "-an", "-sn", "-dn", "-vf", change,
                "-frames:v", str(DURATION // STEP), "-fps_mode", "passthrough",
                "-threads", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        with subprocess.Popen(args, stdout=subprocess.PIPE) as process:
            for i in range(0, DURATION, STEP):
                pixels = process.stdout.read(3 * width * height)
                if len(pixels) != 3 * width * height:
                    raise RuntimeError(f"Missing frame {first + i}")
                yield Image.frombytes("RGB", (width, height), pixels)
            assert not process.stdout.read() and process.wait() == 0
        print("Excerpt from frame", first, flush=True)


def assemble(frames, path, quality):
    edges = [round(t * 1000 * STEP / 24) for t in range(len(frames) + 1)]
    durations = [b-a for a, b in zip(edges, edges[1:])]
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".partial.webp")
    frames[0].save(temp, format="WEBP", save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, method=5, quality=quality)
    hashes = set()
    worst = total = 0
    with Image.open(temp) as back:
        assert back.size == frames[0].size and back.n_frames == len(frames)
        assert not back.info["loop"]
        for n, ref in enumerate(frames):
            back.seek(n)
            rgb = back.convert("RGB")
            hashes.add(hashlib.sha256(rgb.tobytes()).digest())
            total += back.info["duration"]
            delta = np.asarray(ref, dtype=np.float32) - np.asarray(rgb)
            worst = max(worst, float(np.mean(np.square(delta))))
    assert total == edges[-1] and len(hashes) == len(frames)
    print(path.name, frames[0].size, len(frames), total, "ms",
          round(temp.stat().st_size / 2**20, 2), "MiB", "lowest RGB PSNR",
          round(10 * math.log10(255**2 / max(worst, 1.e-9)), 2), "dB", flush=True)
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--movie", type=Path, default=MASTER)
    parser.add_argument("--output", type=Path, default=WEB)
    parser.add_argument("--width", type=int, default=800)
    parser.add_argument("--quality", type=int, default=78)
    parser.add_argument("--starts", type=int, nargs="+", default=WINDOWS)
    args = parser.parse_args()
    assert args.width % 16 == 0 and 320 <= args.width <= 1280
    assert args.output.suffix.lower() == ".webp"
    assert args.movie.is_file() and all(k >= 1 for k in args.starts)
    frames = list(excerpts(args.movie, args.starts, args.width))
    assemble(frames, args.output, args.quality)


if __name__ == "__main__":
    main()
