"""Find free hook and green screen clips and edit them into a video.

Needs Python 3.9+ and ffmpeg with ffprobe. No account, API key, or Python packages.

  clips.py search hooks "surprised reaction"      list matches and build a thumbnail sheet
  clips.py get hooks 564                          download one clip and build a frame sheet
  clips.py frames VIDEO --start 0 --length 1      look closely at part of any video
  clips.py hook CLIP VIDEO -o out.mp4             put a hook in front of a video
  clips.py meme CLIP BACKGROUND -o out.mp4        put a green screen clip on a video or image
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LIBRARIES = {
    "hooks": {
        "url": "https://video-hooks.socialbu.com/mcp",
        "search": "search_video_hooks",
        "get": "get_video_hook",
        "key": "id",
        "rows": "hooks",
        "row": "hook",
    },
    "memes": {
        "url": "https://greenscreen.socialbu.com/mcp",
        "search": "search_green_screen_clips",
        "get": "get_green_screen_clip",
        "key": "slug",
        "rows": "clips",
        "row": "clip",
    },
}
# The libraries refuse the default Python user agent.
AGENT = {"User-Agent": "socialbu-clip-skill/1.0"}
WIDTH, HEIGHT, FPS = 1080, 1920, 30
SAMPLES = 5  # Frames per second checked when locating a clip's visible area.
CUTOUT_DECODER = ["-c:v", "libvpx-vp9"]  # ffmpeg's own VP9 decoder drops the transparency.
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
ENCODE = [
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
]
FONTS = [
    "C:/Windows/Fonts/ariblk.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Black.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def fail(message: str) -> None:
    raise SystemExit(f"error: {message}")


# Library access


def open_url(request: urllib.request.Request, target: Path | None = None) -> bytes:
    """Fetch a URL, retrying dropped connections. Downloads resume where they stopped."""
    error: Exception | None = None
    for attempt in range(5):
        done = target.stat().st_size if target and target.exists() else 0
        if done:
            request.add_header("Range", f"bytes={done}-")
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                if target is None:
                    return response.read()
                with target.open("ab" if response.status == 206 else "wb") as handle:
                    shutil.copyfileobj(response, handle)
                return b""
        except urllib.error.HTTPError as problem:
            if problem.code == 416 and done:
                return b""
            if problem.code not in (429, 500, 502, 503, 504):
                fail(f"{request.full_url.split('?')[0]} answered {problem.code}")
            error = problem
        except OSError as problem:
            error = problem
        time.sleep(2 * (attempt + 1))
    fail(f"could not reach {request.host}: {error}")


def call(library: str, tool: str, arguments: dict) -> dict:
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": arguments}}
    headers = {**AGENT, "Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    request = urllib.request.Request(LIBRARIES[library]["url"], json.dumps(body).encode(), headers)
    reply = json.loads(open_url(request))
    if "error" in reply:
        fail(reply["error"].get("message", "the library rejected the request"))
    text = reply["result"]["content"][0]["text"]
    if reply["result"].get("isError"):
        fail(text)
    return json.loads(text)


def download(url: str, target: Path) -> Path:
    if not target.exists():
        partial = target.with_name(target.name + ".part")
        open_url(urllib.request.Request(url, headers=AGENT), partial)
        partial.replace(target)
    return target


# ffmpeg helpers


def ffmpeg(*args: object, cwd: str | None = None, verbose: bool = False) -> str:
    command = ["ffmpeg", "-hide_banner", "-nostdin", "-y", "-v", "info" if verbose else "error", *map(str, args)]
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        fail("ffmpeg failed\n" + result.stderr[-1500:])
    return result.stderr


def probe(path: Path) -> dict:
    if not path.is_file():
        fail(f"no such file: {path}")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height:stream_tags=alpha_mode:format=duration", "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    data = json.loads(result.stdout or "{}")
    video = next((item for item in data.get("streams", []) if item["codec_type"] == "video"), None)
    if video is None:
        fail(f"{path} has no video")
    return {
        "image": path.suffix.lower() in IMAGES,
        "duration": float(data["format"].get("duration", 0)),
        "audio": any(item["codec_type"] == "audio" for item in data["streams"]),
        "alpha": video.get("tags", {}).get("alpha_mode") == "1",
        "width": video["width"],
        "height": video["height"],
    }


def bar_free_box(path: Path, *window: str) -> tuple[int, int, int, int] | None:
    """The picture without black bars, as width, height, x, y."""
    log = ffmpeg(*window, "-i", path, "-an", "-vf", "fps=6,cropdetect=24:2:1", "-f", "null", "-", verbose=True)
    boxes = [tuple(map(int, item)) for item in re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", log)]
    boxes = [box for box in boxes if box[0] > 0 and box[1] > 0]
    return union((x, y, x + width, y + height) for width, height, x, y in boxes) if boxes else None


def union(edges) -> tuple[int, int, int, int]:
    left, top, right, bottom = (pick(values) for pick, values in zip((min, min, max, max), zip(*edges)))
    return right - left, bottom - top, left, top


def outlines(path: Path, size: tuple[int, int], filters: str, *before: str) -> list[list[tuple[float, float]]]:
    """Left and right edge points of the visible area in each sampled frame, in source pixels."""
    width = min(640, size[0] // 2 * 2)
    height = max(2, round(size[1] * width / size[0] / 2) * 2)
    raw = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", *before, "-i", str(path), "-an", "-vf",
         f"{filters},fps={SAMPLES},scale={width}:{height}:flags=area,format=gray", "-f", "rawvideo", "-"],
        capture_output=True,
    ).stdout
    solid = bytes(value > 127 for value in range(256))
    across, down = size[0] / width, size[1] / height
    frames = []
    for offset in range(0, len(raw) - width * height + 1, width * height):
        points = []
        for y in range(height):
            row = raw[offset + y * width:offset + (y + 1) * width].translate(solid)
            if row.count(1) > 2:
                points += [(row.find(1) * across, y * down), ((row.rfind(1) + 1) * across, y * down)]
        frames.append(points)
    return frames


def visible_box(frames: list, size: tuple[int, int]) -> tuple[int, int, int, int] | None:
    edges = [(min(x for x, _ in points), min(y for _, y in points), max(x for x, _ in points), max(y for _, y in points))
             for points in frames if points]
    if not edges:
        return None
    width, height, left, top = union(edges)
    return min(int(width) + 4, size[0] - int(left)), min(int(height) + 6, size[1] - int(top)), int(left), int(top)


def track_corners(frames: list) -> list[list[float]] | None:
    """Corners of the green area per sample: top left, top right, bottom left, bottom right as x, y pairs."""
    tracked: list[list[float]] = []
    for points in frames:
        if points:
            corners = [min(points, key=sum), max(points, key=lambda p: p[0] - p[1]),
                       min(points, key=lambda p: p[0] - p[1]), max(points, key=sum)]
            # Spread the picture slightly past the edge so no gap shows.
            middle = [sum(corner[axis] for corner in corners) / 4 for axis in (0, 1)]
            tracked.append([middle[axis] + (corner[axis] - middle[axis]) * 1.03 for corner in corners for axis in (0, 1)])
        elif tracked:
            tracked.append(tracked[-1])
    if not tracked:
        return None
    tracked = [tracked[0]] * (len(frames) - len(tracked)) + tracked
    typical = [sorted(values)[len(values) // 2] for values in zip(*tracked)]
    if all(abs(value - usual) < 12 for sample in tracked for value, usual in zip(sample, typical)):
        return [typical]  # The shot is still, so one position avoids jitter.
    return [[sum(values) / len(values) for values in zip(*tracked[max(0, index - 1):index + 2])] for index in range(len(tracked))]


def green_outlines(path: Path, *window: str) -> list[list[tuple[float, float]]]:
    clip = probe(path)
    return outlines(path, (clip["width"], clip["height"]), "format=yuva444p,chromakey=0x00FF00:0.18:0,alphaextract,negate", *window)


def green_shape(corners: list[list[float]] | None) -> tuple[float, float]:
    if not corners:
        fail("found no green area in this clip")
    x0, y0, x1, y1, x2, y2, x3, y3 = corners[len(corners) // 2]
    return (math.dist((x0, y0), (x1, y1)) + math.dist((x2, y2), (x3, y3))) / 2, (math.dist((x0, y0), (x2, y2)) + math.dist((x1, y1), (x3, y3))) / 2


def warp(samples: list[list[float]]) -> str:
    """Perspective filter that pins a picture to the tracked corners."""
    step = FPS // SAMPLES
    settings = []
    for index, name in enumerate(("x0", "y0", "x1", "y1", "x2", "y2", "x3", "y3")):
        values = [sample[index] for sample in samples]
        if len(values) == 1:
            settings.append(f"{name}={values[0]:.1f}")
            continue
        parts = [f"between(on,{at * step},{at * step + step - 1})*({first:.1f}+(on-{at * step})*{(second - first) / step:.3f})"
                 for at, (first, second) in enumerate(zip(values, values[1:]))]
        parts.append(f"gte(on,{(len(values) - 1) * step})*{values[-1]:.1f}")
        settings.append(f"{name}='{'+'.join(parts)}'")
    return "perspective=" + ":".join(settings) + ":sense=destination:interpolation=cubic" + (":eval=frame" if len(samples) > 1 else "")


def crop(box: tuple[int, int, int, int] | None) -> str:
    return "crop={}:{}:{}:{},".format(*box) if box else ""


def font_file() -> Path | None:
    return next((item for item in map(Path, FONTS) if item.is_file()), None)


def draws_text() -> bool:
    filters = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return font_file() is not None and " drawtext " in filters


def frame_sheet(path: Path, start: float = 0, length: float | None = None, name: str = "sheet") -> Path:
    """One image of 16 evenly spaced frames, each marked with its second, so a video can be checked by eye."""
    sheet = path.with_name(f"{path.stem}.{name}.jpg").resolve()
    video = probe(path)
    length = min(length or 1e9, video["duration"] - start)
    if length <= 0:
        fail("--start is past the end of the video")
    tile, grid = ("240:426", "8x2") if video["width"] < video["height"] else ("426:240", "4x4")
    step = max(1, int(length * FPS / 15.5))
    decoder, flatten = [], ""
    if video["alpha"]:
        decoder, flatten = CUTOUT_DECODER, "premultiply=inplace=1,"
    with tempfile.TemporaryDirectory() as temporary:
        stamp = ""
        if draws_text():
            shutil.copy(font_file(), Path(temporary) / "font.ttf")
            stamp = (f"drawtext=fontfile=font.ttf:text='%{{pts\\:flt\\:{start}}}':fontsize=26:fontcolor=yellow:"
                     "box=1:boxcolor=black@0.7:boxborderw=5:x=6:y=6,")
        # A frame rate above the source repeats frames, which is harmless.
        ffmpeg(*decoder, "-ss", start, "-t", length, "-i", path.resolve(), "-an", "-vf",
               f"fps={FPS},select='not(mod(n,{step}))',{flatten}format=yuv420p,scale={tile}:force_original_aspect_ratio=decrease,"
               f"pad={tile}:-1:-1:gray,{stamp}tile={grid}", "-frames:v", 1, sheet, cwd=temporary)
    return sheet


def fill(label: str, output: str, box_width: int, box_height: int, mode: str, focus: float = 0.5) -> str:
    """Fill a box by cropping, or fit the whole picture over a blurred copy of itself."""
    cover = f"scale={box_width}:{box_height}:force_original_aspect_ratio=increase,crop={box_width}:{box_height}:(iw-ow)*{focus}"
    if mode == "crop":
        return f"{label}{cover},setsar=1{output}"
    name = output.strip("[]")
    if mode == "square":
        label += f"crop='min(iw,ih)':ih:(iw-ow)*{focus},"
    return (
        f"{label}split[{name}a][{name}b];[{name}a]{cover},boxblur=30:3,eq=brightness=-0.15[{name}c];"
        f"[{name}b]scale={box_width}:{box_height}:force_original_aspect_ratio=decrease[{name}d];"
        f"[{name}c][{name}d]overlay=(W-w)/2:(H-h)/2,setsar=1{output}"
    )


def fit_mode(choice: str, size: tuple[float, float], box: tuple[float, float] = (WIDTH, HEIGHT)) -> str:
    """Crop when little is lost. A picture of a very different shape keeps its full frame."""
    if choice != "auto":
        return choice
    shapes = sorted((size[0] / size[1], box[0] / box[1]))
    return "crop" if shapes[0] / shapes[1] > 0.78 else "blur"


def caption(text: str | None, place: str, folder: Path, start: float, end: float) -> str:
    """Text clear of the buttons and captions that the apps draw over a video."""
    if not text:
        return "null"
    if not draws_text():
        fail("cannot draw --text. It needs an ffmpeg build with drawtext, and Arial, DejaVu Sans, or Liberation Sans")
    # Relative names avoid escaping drive letters inside a filter.
    shutil.copy(font_file(), folder / "font.ttf")
    lines = [line for part in text.replace("\\n", "\n").split("\n") for line in (textwrap.wrap(part, 21) or [""])]
    if len(lines) > 4:
        fail("--text is too long to read. Keep it under about 80 characters")
    top = {"top": 250, "middle": 960 - 46 * len(lines), "bottom": 1480 - 92 * len(lines)}[place]
    filters = []
    for index, line in enumerate(lines):
        (folder / f"line{index}.txt").write_text(line, encoding="utf-8")
        filters.append(
            f"drawtext=fontfile=font.ttf:textfile=line{index}.txt:expansion=none:fontsize=72:fontcolor=white:"
            f"borderw=7:bordercolor=black:x=(w-text_w)/2:y={top + index * 92}:enable='between(t,{start:.3f},{end:.3f})'"
        )
    return ",".join(filters)


# Commands


def cutout_size(box: tuple[int, int, int, int], share: float) -> tuple[float, float]:
    scale = min(WIDTH * share / box[0], HEIGHT * min(share, 0.7) / box[1])
    return box[0] * scale, box[1] * scale


def search(args: argparse.Namespace) -> None:
    library = LIBRARIES[args.library]
    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(lambda query: call(args.library, library["search"], {"query": query, "limit": args.limit})[library["rows"]], args.query))
    for query, matches in zip(args.query, found):
        print(f"{query}: {len(matches)} found")
    # Take each search's best match first, so one broad search does not fill the sheet.
    merged = {row[library["key"]]: row for rank in range(args.limit) for matches in found for row in matches[rank:rank + 1]}
    rows = list(merged.values())[:max(args.limit, 12)]
    if not rows:
        print("Try other plain words for the feeling, person, action, or object.")
        return
    args.dir.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        thumbnails = list(pool.map(
            lambda row: download(row["thumbnailUrl"], args.dir / f"thumb-{args.library}-{row[library['key']]}.jpg"), rows))
    for index, row in enumerate(rows, 1):
        kind = f" | {row['type']}" if "type" in row else ""
        print(f"{index}. {row[library['key']]} | {row['title']} | {row['durationSeconds']:.1f}s{kind}\n   {row['description']}\n   {row['url']}")
    columns = min(4, len(rows))
    grid = -(-len(rows) // columns) * columns
    tile = "300:534" if args.library == "hooks" else "400:300"
    scale = f"scale={tile}:force_original_aspect_ratio=decrease,pad={tile}:-1:-1:gray,setsar=1"
    parts = [f"[{index}:v]{scale}[t{index}]" for index in range(len(rows))]
    joined = "".join(f"[t{index}]" for index in range(len(rows)))
    slug = re.sub(r"[^a-z0-9]+", "-", " ".join(args.query).lower()).strip("-")[:40] or "search"
    sheet = args.dir / f"search-{args.library}-{slug}.jpg"
    inputs = [value for item in thumbnails for value in ("-i", item)]
    ffmpeg(*inputs, "-filter_complex",
           ";".join(parts) + f";{joined}concat=n={len(rows)}:v=1:a=0,tile={columns}x{grid // columns}", "-frames:v", 1, sheet)
    print(f"\nThumbnails in the same order, left to right then down: {sheet}")


def get(args: argparse.Namespace) -> None:
    library = LIBRARIES[args.library]
    key = int(args.clip) if library["key"] == "id" else args.clip
    row = call(args.library, library["get"], {library["key"]: key})[library["row"]]
    args.dir.mkdir(parents=True, exist_ok=True)
    # Cutouts carry transparency only in the WebM. Clips with a green area need the MP4.
    webm = row.get("type") not in (None, "partial_screen") and row.get("webmUrl")
    url = webm or row.get("mp4Url") or row["videoUrl"]
    name = f"{'hook' if args.library == 'hooks' else 'meme'}-{args.clip}{'-green' if row.get('type') == 'partial_screen' else ''}"
    path = download(url, args.dir / f"{name}.{'webm' if webm else 'mp4'}")
    print(f"clip: {path}\nframes: {frame_sheet(path)}\nlength: {probe(path)['duration']:.1f}s\npage: {row['url']}")
    if row.get("sourceCredit"):
        print(f"source: {row['sourceCredit']}")
    if webm:
        clip = probe(path)
        size = clip["width"], clip["height"]
        box = visible_box(outlines(path, size, "alphaextract", *CUTOUT_DECODER), size)
        if box:
            width, height = cutout_size(box, 0.75)
            print(f"cutout: {width:.0f}x{height:.0f} on the {WIDTH}x{HEIGHT} video at the default --size 0.75, standing on the bottom edge")
    if row.get("type") == "partial_screen":
        width, height = green_shape(track_corners(green_outlines(path)))
        print(f"green area: about {width:.0f}x{height:.0f}, a {width / height:.2f}:1 shape")


def frames(args: argparse.Namespace) -> None:
    part = f"-{args.start:g}s-{args.length:g}s" if args.length else ""
    print(f"frames: {frame_sheet(args.video, args.start, args.length, 'frames' + part)}")


def report(output: Path, closer: float, *notes: str) -> None:
    """Show the whole video and the seconds around the edit."""
    print(f"video: {output}\nframes: {frame_sheet(output)}\nclose-up: {frame_sheet(output, max(0, closer - 0.8), 1.6, 'edit')}\nlength: {probe(output)['duration']:.1f}s, {WIDTH}x{HEIGHT}")
    for note in notes:
        print(note)


def hook(args: argparse.Namespace) -> None:
    clip, video = probe(args.clip), probe(args.video)
    if video["image"]:
        fail("the main video is an image. Use a video file")
    length = min(args.length or clip["duration"], clip["duration"] - args.start)
    if length <= 0.3:
        fail(f"--start is past the end of the {clip['duration']:.1f}s hook")
    bars = bar_free_box(args.clip, "-ss", str(args.start), "-t", str(length))
    size = bars[:2] if bars else (clip["width"], clip["height"])
    own = args.clip.resolve() == args.video.resolve()  # The user's best moment, moved to the front.
    rest = video["duration"] - args.video_start
    if rest <= 0.3:
        fail(f"--video-start is past the end of the {video['duration']:.1f}s video")
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        graph = [
            fill(f"[0:v]{crop(bars)}", "[h]", WIDTH, HEIGHT, fit_mode(args.fit if own else "auto", size), args.focus if own else 0.5),
            f"[h]fps={FPS},setpts=PTS-STARTPTS,{caption(args.text, args.text_at, folder, 0, length)},format=yuv420p[hv]",
            fill("[1:v]", "[m]", WIDTH, HEIGHT, fit_mode(args.fit, (video["width"], video["height"])), args.focus),
            f"[m]fps={FPS},setpts=PTS-STARTPTS,format=yuv420p[mv]",
        ]
        for index, source, seconds, name in ((0, clip, length, "ha"), (1, video, rest, "ma")):
            shape = f"aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{seconds:.3f},asetpts=PTS-STARTPTS[{name}]"
            silent = not source["audio"] or (index == 0 and args.mute_hook)
            # Both parts are brought to one loudness so the cut does not jump.
            graph.append(f"anullsrc=r=48000:cl=stereo,{shape}" if silent else f"[{index}:a]loudnorm=I=-14:TP=-1.5:LRA=11,{shape}")
        graph.append("[hv][ha][mv][ma]concat=n=2:v=1:a=1[v][a]")
        ffmpeg("-ss", args.start, "-t", f"{length:.3f}", "-i", args.clip.resolve(),
               "-ss", args.video_start, "-i", args.video.resolve(),
               "-filter_complex", ";".join(graph), "-map", "[v]", "-map", "[a]", *ENCODE, args.output.resolve(), cwd=temporary)
    report(args.output, length, f"cut to your video at: {length:.1f}s")


def meme(args: argparse.Namespace) -> None:
    clip, background = probe(args.clip), probe(args.background)
    green = not clip.get("alpha")
    decoder = [] if green else CUTOUT_DECODER
    window = ["-ss", str(args.start)] + (["-t", str(args.length)] if args.length else [])
    length = min(args.length or clip["duration"], clip["duration"] - args.start)
    if length <= 0.3:
        fail(f"--start is past the end of the {clip['duration']:.1f}s clip")
    total = length if background["image"] else background["duration"]
    at = 0.0 if background["image"] else args.at
    if at >= total:
        fail(f"--at is past the end of the {total:.1f}s background")
    key = "chromakey=0x00FF00:0.18:0.06,despill=type=green"
    # A clip whose green is only part of the picture frames the background instead of sitting on it.
    framed = green and (args.inside or "-green" in args.clip.stem)
    seen, shown = (clip["width"], clip["height"]), (background["width"], background["height"])
    if framed:
        frames = green_outlines(args.clip, *window)
        corners = track_corners(frames)
    else:
        frames = outlines(args.clip, seen, f"format=yuva444p,{key},alphaextract" if green else "alphaextract", *decoder, *window)
    box = visible_box(frames, seen)
    if box is None:
        fail("found no green area in this clip" if framed else "found nothing visible in this clip")
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        still = ["-loop", "1", "-framerate", str(FPS)] if background["image"] else []
        keyed = f"{key}," if green else ""
        end = min(at + length, total)
        text = caption(args.text, args.text_at, folder, 0, total)
        if framed:
            if not background["image"]:
                total = min(length, total)
            across, down = green_shape(corners)
            inner = [max(2, int(value) // 2 * 2) for value in (across, down)]
            graph = [
                fill("[1:v]", "[b]", *inner, fit_mode(args.fit, shown, (across, down)), args.focus),
                f"[b]fps={FPS},scale={seen[0]}:{seen[1]}:flags=lanczos,setsar=1,format=yuv444p,{warp(corners)}[s]",
                f"[0:v]fps={FPS},setpts=PTS-STARTPTS,format=yuva444p,{keyed[:-1]}[k]",
                "[s][k]overlay=0:0:shortest=1[p]",
                fill("[p]", "[f]", WIDTH, HEIGHT, fit_mode("auto", seen)),
                f"[f]{text},format=yuv420p[v]",
            ]
        else:
            room_width, room_height = int(WIDTH * args.size), int(HEIGHT * min(args.size, 0.7))
            across = {"left": "0", "center": "(W-w)/2", "right": "W-w"}[args.side]
            graph = [
                fill("[1:v]", "[b]", WIDTH, HEIGHT, fit_mode(args.fit, shown), args.focus),
                f"[b]fps={FPS}[base]",
                f"[0:v]fps={FPS},format=yuva444p,{keyed}{crop(box)}"
                f"scale={room_width}:{room_height}:force_original_aspect_ratio=decrease,setpts=PTS-STARTPTS+{at:.3f}/TB[k]",
                # Cutouts are cropped at the waist or chest, so they stand on the bottom edge.
                f"[base][k]overlay={across}:H-h:eof_action=pass:enable='between(t,{at:.3f},{end:.3f})'[o]",
                f"[o]{text},format=yuv420p[v]",
            ]
        level = "aresample=48000,aformat=channel_layouts=stereo"
        tracks = []
        if clip["audio"] and args.sound in ("clip", "both"):
            graph.append(f"[0:a]{level},adelay={int(at * 1000)}:all=1[ca]")
            tracks.append("[ca]")
        if background["audio"] and args.sound in ("background", "both"):
            duck = f",volume=0.35:enable='between(t,{at:.3f},{end:.3f})'" if tracks else ""
            graph.append(f"[1:a]{level}{duck}[ba]")
            tracks.append("[ba]")
        if tracks:
            graph.append(f"{''.join(tracks)}amix=inputs={len(tracks)}:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5:LRA=11,apad[a]")
        else:
            graph.append("anullsrc=r=48000:cl=stereo[a]")
        ffmpeg(*decoder, *window, "-i", args.clip.resolve(), *still, "-i", args.background.resolve(),
               "-filter_complex", ";".join(graph), "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
               *ENCODE, args.output.resolve(), cwd=temporary)
    notes = [f"clip on screen: {at:.1f}s to {end:.1f}s"]
    if not framed:
        width, height = cutout_size(box, args.size)
        notes.append(f"clip covers: the bottom {height:.0f} of {HEIGHT} pixels, {width:.0f} wide")
    if at + length > total + 0.1 and not framed:
        notes.append(f"the clip needs {length:.1f}s and was cut short. Move --at earlier to show all of it")
    report(args.output, at, *notes)


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    finder = commands.add_parser("search", help="list clips that match a description")
    finder.add_argument("library", choices=LIBRARIES)
    finder.add_argument("query", nargs="+", help="one or more searches, each in quotes")
    finder.add_argument("--limit", type=int, default=8)
    getter = commands.add_parser("get", help="download one clip by the id or name that search printed")
    getter.add_argument("library", choices=LIBRARIES)
    getter.add_argument("clip")
    for command in (finder, getter):
        command.add_argument("--dir", type=Path, default=Path("clips"), help="folder for downloads (default: clips)")

    viewer = commands.add_parser("frames", help="build a sheet of 16 timestamped frames from any video")
    viewer.add_argument("video", type=Path)
    viewer.add_argument("--start", type=float, default=0)
    viewer.add_argument("--length", type=float)

    opener = commands.add_parser("hook", help="put a hook in front of a video")
    opener.add_argument("clip", type=Path)
    opener.add_argument("video", type=Path)
    opener.add_argument("--mute-hook", action="store_true", help="drop the hook's own sound")
    opener.add_argument("--video-start", type=float, default=0, help="second of your video to cut to")
    overlay = commands.add_parser("meme", help="put a green screen clip on a video or image")
    overlay.add_argument("clip", type=Path)
    overlay.add_argument("background", type=Path)
    overlay.add_argument("--at", type=float, default=0, help="second of the background where the clip appears")
    overlay.add_argument("--size", type=float, default=0.75, help="share of the screen width the clip may take, 0.2 to 1. Its height stops at 70 percent")
    overlay.add_argument("--side", choices=("left", "center", "right"), default="center")
    overlay.add_argument("--sound", choices=("clip", "background", "both", "none"), default="both")
    overlay.add_argument("--inside", action="store_true", help="show the background inside the clip's green area")
    for command in (opener, overlay):
        command.add_argument("-o", "--output", type=Path, required=True)
        command.add_argument("--start", type=float, default=0, help="second of the clip to start from")
        command.add_argument("--length", type=float, help="seconds of the clip to use")
        command.add_argument("--text", help="on-screen text, at most four short lines, no emoji. Use \\n for your own line breaks")
        command.add_argument("--text-at", choices=("top", "middle", "bottom"), default="top")
        command.add_argument("--fit", choices=("auto", "crop", "square", "blur"), default="auto",
                             help="how your video or image fills the screen: cropped, or whole or square over a blurred copy")
        command.add_argument("--focus", type=float, default=0.5, help="what to keep when cropping: 0 is the left edge, 1 the right")

    args = parser.parse_args()
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            fail(f"{tool} is not installed. macOS: brew install ffmpeg. Windows: winget install Gyan.FFmpeg. Linux: apt install ffmpeg")
    if args.command in ("hook", "meme"):
        args.output.parent.mkdir(parents=True, exist_ok=True)
    {"search": search, "get": get, "frames": frames, "hook": hook, "meme": meme}[args.command](args)


if __name__ == "__main__":
    main()
