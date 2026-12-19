"""Exercise runtime behavior in a fresh process and isolated save directory per case."""
import argparse
import array
import hashlib
import os
import re
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from tempfile import mkdtemp

from movie_fixture import compressed_movie, generate
from run import read_text

TESTS = Path(__file__).resolve().parent


def resources(game):
    (game / "empty").mkdir()
    (game / "names").mkdir()
    (game / "names" / "物語桜.txt").write_bytes(b"content")
    body = b"TJS/ns0" + bytes(9) + bytes.fromhex("03 00 04 00 00 00 00 7f 80 ff")
    (game / "bytes.pbd").write_bytes(body)
    (game / "short.pbd").write_bytes(body[:-1])
    # LZ4 frame, 64 KiB blocks. Four literal bytes, a 12-byte match, five final literals.
    plain = b"abcd" * 4 + b"12345"
    block = b"\x48abcd\x04\x00\x5012345"
    lz4 = bytes.fromhex("04 22 4d 18 60 40 82")
    frame = lz4 + len(block).to_bytes(4, "little") + block + bytes(4)
    (game / "plain.bin").write_bytes(plain)
    (game / "packed.bin").write_bytes(frame)
    # v4 with empty tables, no resources and a one-byte integer root.
    offsets = struct.pack("<8I", 56, 56, 65, 68, 68, 71, 80, 80)
    extra = struct.pack("<3I", 74, 77, 80)
    checksum = struct.pack("<I", zlib.adler32(offsets + extra))
    header = b"PSB\0" + struct.pack("<HH", 4, 0) + offsets + checksum + extra
    psb = header + bytes.fromhex("0d 00 0d") * 8 + bytes([5, 42])
    (game / "mini.psb").write_bytes(psb)
    size = struct.pack("<I", len(psb) | 0x80000000)
    (game / "mini.lz4").write_bytes(lz4 + size + psb + bytes(4))


def verify_audio(dest, report, seconds, seek_ms=0):
    # Measure cadence relative to the first pulse, not speaker/display latency.
    log = read_text(dest / "console.log")
    if "format=S16LE channels=2 freq=44100" not in log:
        raise RuntimeError(f"unexpected SDL disk audio format in {dest}")
    pcm = array.array("h", (dest / "audio.raw").read_bytes())
    if sys.byteorder == "big":
        pcm.byteswap()
    bursts = []
    last = -44100
    for i, value in enumerate(pcm[::2]):
        if abs(value) > 1000:
            if i - last > 44100 // 5:
                bursts.append([i, 0])
            bursts[-1][1] += 1
            last = i
    # AAC can leave a few ringing samples at the end of a clip. A 50 ms
    # marker contains about 2,100 loud samples, even after encoding.
    tones = [round(i * 1000 / 44100) for i, count in bursts if count >= 220]
    flashes = [int(ms) for ms in re.findall(r"(\d+)ms FLASH", report)]
    print(f"video flashes {len(flashes)} {flashes[:4]} ms, audio pulses {len(tones)} {tones[:4]} ms")
    expected = sum(t >= seek_ms for t in range(0, seconds * 1000, 500))
    if len(tones) != expected or len(flashes) != expected:
        raise RuntimeError(f"expected {expected} flashes and tones in {dest}")
    for series in (tones, flashes):
        drift = max(abs(t - series[0] - i * 500) for i, t in enumerate(series))
        print(f"last marker {series[-1]} ms, max cadence deviation {drift} ms")
        if drift > 100:
            raise RuntimeError(f"unexpected pulse cadence in {dest}: {drift} ms")


def run(exe, game, dest, scenario, *extra, save=None, renderer="software", seconds=2, seek_ms=0):
    print(f"Running {dest.name}", flush=True)
    dest.mkdir()
    save = save or dest / "saves"
    save.mkdir(exist_ok=True)
    cmd = [
        sys.executable, "-B", str(TESTS / "run.py"), "--exe", str(exe),
        "--game", str(game), "--renderer", renderer, "--window", "320x180", "--dump-last",
        "--harness", str(TESTS / "harness_regression.tjs"), "--out", str(dest),
        "--arg", f"scenario={scenario}",
        "--frames", "200000", "--timeout", str(max(20, seconds + 10)),
        "--arg", f"save-dir={save.as_posix()}", *extra,
    ]
    env = os.environ.copy()
    if renderer == "software":
        cmd.append("--dummy")
    if scenario == "audio":
        # run.py's --nosound removes -silent. Route audio to disk, never speakers.
        cmd.extend(["--nosound", "--arg", f"seconds={seconds}", "--arg", f"seekms={seek_ms}"])
        env.update(SDL_AUDIO_DRIVER="disk", SDL_AUDIO_DISK_OUTPUT_FILE=str(dest / "audio.raw"))
    with (dest / "runner.log").open("wb") as log:
        result = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
    state = dest / "state.txt"
    report = read_text(state) if state.is_file() else ""
    print(report, end="")
    if result.returncode or not report.rstrip().endswith("ms DONE"):
        raise RuntimeError(f"exit={result.returncode}, see {dest / 'runner.log'}")
    if renderer != "software":
        log = read_text(dest / "console.log")
        marker = {"opengl": "OpenGL Version:", "vulkan": "Vulkan backend initialized:"}[renderer]
        if marker not in log or "falling back to software" in log.lower():
            raise RuntimeError(f"{renderer} backend unconfirmed, see {dest / 'console.log'}")
    if scenario == "audio":
        verify_audio(dest, report, seconds, seek_ms)
    if scenario == "storage" and not (dest / "test.pbd").read_bytes().startswith(b"KBAD100\0"):
        raise RuntimeError(f"unexpected binary dictionary signature in {dest}")


def snapshot(folder):
    return [(path.name, path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).digest())
            for path in sorted(folder.glob("data*")) if path.is_file()]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=TESTS.parent / "out")
    parser.add_argument("--disk-audio", action="store_true", help="check SDL disk audio (S16LE stereo 44100 Hz)")
    parser.add_argument("--gpu", action="store_true",
                        help="also run render checks on OpenGL and Vulkan (requires a display driver)")
    parser.add_argument("--media-foundation", action="store_true",
                        help="test Windows native video (NV12, I420, BGR24 and null-layer recovery)")
    parser.add_argument("--ffmpeg", type=Path, help="FFmpeg CLI for optional H.264/AAC fixtures")
    parser.add_argument("--soak", action="store_true", help="also play two minutes of H.264/AAC")
    args = parser.parse_args()
    if args.soak and not (args.ffmpeg and args.disk_audio):
        parser.error("--soak requires --ffmpeg and --disk-audio")
    args.out.mkdir(parents=True, exist_ok=True)
    root = Path(mkdtemp(prefix="regression-", dir=args.out.resolve()))
    print(root)
    game = root / "game"
    shutil.copytree(TESTS / "smoke", game)
    generate(game, media_foundation=args.media_foundation)
    resources(game)
    failures = []

    def attempt(name, scenario, *extra, **options):
        try:
            run(args.exe, game, root / name, scenario, *extra, **options)
        except (RuntimeError, OSError) as exc:
            failures.append(f"{name}: {exc}")

    for clip in sorted(game.glob("*.avi")):
        print(clip.name, hashlib.sha256(clip.read_bytes()).hexdigest())
        attempt(clip.stem, "movie", "--arg", f"clip={clip.name}")
    if args.disk_audio:
        attempt("audio", "audio", "--arg", "clip=tone.avi")
    if args.ffmpeg:
        clip = compressed_movie(game, args.ffmpeg, 2)
        attempt("mp4", "movie", "--arg", f"clip={clip.name}")
        if args.disk_audio:
            attempt("mp4-audio", "audio", "--arg", f"clip={clip.name}")
            attempt("mp4-seek", "audio", "--arg", f"clip={clip.name}", seek_ms=1200)
            if not args.media_foundation:
                tail = compressed_movie(game, args.ffmpeg, 4, half_rate=True)
                attempt("mp4-tail", "audio", "--arg", f"clip={tail.name}", seconds=4)
        if args.soak:
            clip = compressed_movie(game, args.ffmpeg, 120)
            attempt("mp4-soak", "audio", "--arg", f"clip={clip.name}", seconds=120)
    for name in ("transition", "kag", "windows", "storage", "render"):
        attempt(name, name)

    if args.gpu:
        for renderer in ("opengl", "vulkan"):
            attempt(f"render-{renderer}", "render", renderer=renderer)

    saved = {}
    for marker in ("alpha", "beta"):
        folder = root / marker
        attempt(f"write-{marker}", "save", "--arg", f"marker={marker}", "--arg", "write=yes", save=folder)
        if not (folder / "data0.jpg").is_file():
            failures.append(f"missing save in {folder}")
        saved[marker] = snapshot(folder)
    for marker in reversed(saved):
        attempt(f"read-{marker}", "save", "--arg", f"marker={marker}", "--arg", "write=no", save=root / marker)
    for marker, original in saved.items():
        if snapshot(root / marker) != original:
            failures.append(f"changed save files in {root / marker}")
    if failures:
        sys.exit("\n".join(failures))


if __name__ == "__main__":
    main()
