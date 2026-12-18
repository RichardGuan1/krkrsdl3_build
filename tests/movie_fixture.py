"""Generate deterministic uncompressed AVI with an optional PCM sync tone."""
import struct


def chunk(name, data):
    return name + struct.pack("<I", len(data)) + data + b"\0" * (len(data) % 2)


def stream(kind, handler, scale, rate, count, size, width, height, fmt):
    header = struct.pack("<4s4sIHH8I4h", kind, handler, 0, 0, 0, 0, scale, rate, 0,
                         count, 0, 0xffffffff, size, 0, 0, width, height)
    return chunk(b"LIST", b"strl" + chunk(b"strh", header) + chunk(b"strf", fmt))


def movie(audio, tag=b"I420"):
    # Constant neutral U and V make planar I420 and interleaved NV12 identical.
    bgr = tag == b"DIB "
    w, h, fps, frames, rate = 80, 48, 20, 40, 16000
    size = w * h * 3 if bgr else w * h * 3 // 2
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
            append(b"00db", pixel * (w * h))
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
    if not media_foundation:
        (game / "bgr.avi").write_bytes(movie(False, b"DIB "))
        (game / "invalid.avi").write_bytes(b"invalid movie fixture")
