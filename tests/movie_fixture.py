"""Generate AVI fixtures and optionally transcode them to H.264/AAC."""
import struct
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def chunk(name, data):
    return name + struct.pack("<I", len(data)) + data + b"\0" * (len(data) % 2)


def stream(kind, handler, scale, rate, count, size, width, height, fmt):
    header = struct.pack("<4s4sIHH8I4h", kind, handler, 0, 0, 0, 0, scale, rate, 0,
                         count, 0, 0xffffffff, size, 0, 0, width, height)
    return chunk(b"LIST", b"strl" + chunk(b"strh", header) + chunk(b"strf", fmt))


def movie(audio, tag=b"I420"):
    bgr = tag == b"DIB "
    w, h, fps, frames, rate = (81 if bgr else 80), 48, 20, 40, 16000
    padding = bytes((-3 * w) % 4)
    size = (w * 3 + len(padding)) * h if bgr else w * h * 3 // 2
    main = struct.pack("<14I", 1000000 // fps, size * fps + (rate * 2 if audio else 0),
                       0, 16, frames, 0, 1 + int(audio), size, w, h, 0, 0, 0, 0)
    fmt = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24 if bgr else 12,
                      0 if bgr else int.from_bytes(tag, "little"), size, 0, 0, 0, 0)
    header = chunk(b"avih", main) + stream(b"vids", tag, 1, fps, frames, 0, w, h, fmt)
    if audio:
        pcm = struct.pack("<HHIIHH", 1, 1, rate, 2 * rate, 2, 16)
        header += stream(b"auds", bytes(4), 2, 2 * rate, frames * rate // fps, 2, 0, 0, pcm)
    data = bytearray(b"movi")
    index = bytearray()

    def append(tag, payload):
        index.extend(struct.pack("<4sIII", tag, 16, len(data), len(payload)))
        data.extend(chunk(tag, payload))

    for n in range(frames):
        # Each frame carries its index as luminance. White stripe and tone coincide.
        stripe = 235 if n % 10 == 0 else 40
        luma = bytes([stripe]) * (w * 4) + bytes([40 + n * 4]) * (w * (h - 4))
        if bgr:
            pixel = bytes((48, 96, 40 + n * 4))
            # Positive DIB height stores the top four rows last.
            row = pixel * w + padding
            top = bytes((12, 34, 180)) * w + padding
            append(b"00db", row * (h - 4) + top * 4)
        elif tag == b"I420":
            # A red strip at the bottom distinguishes planar U/V from interleaved NV12.
            plane = bytes([128]) * (w * (h - 4) // 4)
            u = plane + bytes([90]) * w
            v = plane + bytes([240]) * w
            append(b"00dc", luma[:-4 * w] + bytes([81]) * (4 * w) + u + v)
        else:
            append(b"00dc", luma + bytes([128]) * (w * h // 2))
        if audio:
            tone = struct.pack("<16h", *([6000] * 8 + [-6000] * 8))
            append(b"01wb", tone * 50 if n % 10 == 0 else bytes(1600))
    return chunk(b"RIFF", b"AVI " + chunk(b"LIST", b"hdrl" + header) +
                 chunk(b"LIST", data) + chunk(b"idx1", index))


def generate(game, media_foundation=False):
    tag = b"NV12" if media_foundation else b"I420"
    (game / "tone.avi").write_bytes(movie(True, tag))
    (game / "silent.avi").write_bytes(movie(False, tag))
    if media_foundation:
        (game / "i420.avi").write_bytes(movie(False, b"I420"))
    (game / "bgr.avi").write_bytes(movie(False, b"DIB "))
    invalid = "invalid-mf.avi" if media_foundation else "invalid.avi"
    (game / invalid).write_bytes(b"invalid movie fixture")


def compressed_movie(game, ffmpeg, seconds, *, half_rate=False):
    """Use identical input on both backends. Seek targets fall between keyframes."""
    suffix = "-10fps" if half_rate else ""
    clip = game / f"compressed-{seconds}{suffix}.mp4"
    # Keep the even frames so every flash survives the drop from 20 to 10 fps.
    rate = ["-vf", r"select=not(mod(n\,2))", "-r", "10"] if half_rate else []
    if clip.exists():
        raise FileExistsError(clip)
    with TemporaryDirectory(dir=game) as tmp:
        source = Path(tmp) / "source.avi"
        source.write_bytes(movie(True))
        subprocess.run([
            str(ffmpeg), "-nostdin", "-loglevel", "error", "-n", "-stream_loop", "-1",
            "-i", str(source), "-t", str(seconds), *rate, "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-g", "40", "-sc_threshold", "0", "-bf", "2", "-c:a", "aac", "-ar", "44100",
            "-ac", "2", str(clip),
        ], check=True, timeout=120)
    return clip
