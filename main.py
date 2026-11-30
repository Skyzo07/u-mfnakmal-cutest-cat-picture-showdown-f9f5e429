#!/usr/bin/env python3
"""Cutest Cat Picture Showdown — entry program.

Reads the shipped cat picture (assets/cat.png), proves it is a whole,
well-formed PNG, and writes it out to /output/entry.png, then reads the
output back through the same checker and prints the gate report.

Standard library only. No network, no randomness, no clock: the same input
always produces the same output file, byte for byte.

Gate (from the competition rules): /output/entry.png must be a whole PNG or
JPEG, at most 1,048,576 bytes and at most 1024 x 1024 pixels.
"""

import os
import struct
import sys
import zlib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576
MAX_SIDE = 1024

# Channels per pixel for 8-bit colour types (0 grey, 2 RGB, 3 palette,
# 4 grey+alpha, 6 RGBA). Filtering works on raw bytes, so palette images
# need no special case beyond their channel count.
_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


class PngError(ValueError):
    """Raised when a byte string is not a whole, valid PNG."""


def _chunk_crc(chunk_type, payload):
    return zlib.crc32(chunk_type + payload) & 0xFFFFFFFF


def _one_chunk(chunk_type, payload):
    return (
        struct.pack(">I", len(payload))
        + chunk_type
        + payload
        + struct.pack(">I", _chunk_crc(chunk_type, payload))
    )


def split_chunks(data):
    """Yield (type, payload) for every chunk, verifying CRCs as we go.

    Also enforces the framing rules: the 8-byte signature first, IHDR as
    the first chunk, IEND as the last chunk, and nothing trailing after it.
    """
    if len(data) < 8 or data[:8] != PNG_SIGNATURE:
        raise PngError("missing PNG signature")
    pos = 8
    chunks = []
    seen_iend = False
    while pos < len(data):
        if seen_iend:
            raise PngError("trailing bytes after IEND")
        if pos + 8 > len(data):
            raise PngError("truncated chunk header")
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        chunk_type = data[pos + 4:pos + 8]
        end = pos + 8 + length + 4
        if end > len(data):
            raise PngError("truncated chunk %r" % chunk_type)
        payload = data[pos + 8:pos + 8 + length]
        stored_crc = struct.unpack(">I", data[pos + 8 + length:end])[0]
        if stored_crc != _chunk_crc(chunk_type, payload):
            raise PngError("CRC mismatch in chunk %r" % chunk_type)
        chunks.append((chunk_type, payload))
        if chunk_type == b"IEND":
            seen_iend = True
        pos = end
    if not chunks or chunks[0][0] != b"IHDR":
        raise PngError("first chunk is not IHDR")
    if not seen_iend:
        raise PngError("missing IEND chunk")
    return chunks


def _paeth(left, up, up_left):
    """The PNG Paeth predictor, exactly as the spec defines it."""
    estimate = left + up - up_left
    d_left = abs(estimate - left)
    d_up = abs(estimate - up)
    d_up_left = abs(estimate - up_left)
    if d_left <= d_up and d_left <= d_up_left:
        return left
    if d_up <= d_up_left:
        return up
    return up_left


def _unfilter(raw, width, height, bytes_per_row):
    """Undo the per-scanline filters, returning plain pixel bytes."""
    stride = bytes_per_row + 1  # one filter-type byte per row
    if len(raw) != stride * height:
        raise PngError(
            "decompressed size %d, expected %d" % (len(raw), stride * height)
        )
    bpp = _BYTES_PER_PIXEL  # filter window: bytes per pixel, min 1
    out = bytearray()
    prev = bytearray(bytes_per_row)
    for y in range(height):
        row = raw[y * stride:(y + 1) * stride]
        kind = row[0]
        scan = bytearray(row[1:])
        if kind == 0:
            pass
        elif kind == 1:
            for i in range(bpp, bytes_per_row):
                scan[i] = (scan[i] + scan[i - bpp]) & 0xFF
        elif kind == 2:
            for i in range(bytes_per_row):
                scan[i] = (scan[i] + prev[i]) & 0xFF
        elif kind == 3:
            for i in range(bytes_per_row):
                left = scan[i - bpp] if i >= bpp else 0
                scan[i] = (scan[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif kind == 4:
            for i in range(bytes_per_row):
                left = scan[i - bpp] if i >= bpp else 0
                up_left = prev[i - bpp] if i >= bpp else 0
                scan[i] = (scan[i] + _paeth(left, prev[i], up_left)) & 0xFF
        else:
            raise PngError("unknown filter type %d on row %d" % (kind, y))
        out += scan
        prev = scan
    return bytes(out)


# Set while decoding; the filter window is the pixel width in bytes.
_BYTES_PER_PIXEL = 1


def decode_png(data):
    """Validate a PNG fully and return its pixels.

    Returns (width, height, bit_depth, colour_type, pixel_bytes) where
    pixel_bytes is the unfiltered scanline data, row after row, with no
    filter bytes. Raises PngError on any defect.
    """
    global _BYTES_PER_PIXEL
    chunks = split_chunks(data)
    ihdr = chunks[0][1]
    if len(ihdr) != 13:
        raise PngError("IHDR is %d bytes, expected 13" % len(ihdr))
    width, height, bit_depth, colour_type = struct.unpack(">IIBB", ihdr[:10])
    if width == 0 or height == 0:
        raise PngError("zero dimension in IHDR")
    if bit_depth != 8:
        raise PngError("bit depth %d, only 8 is supported" % bit_depth)
    if colour_type not in _CHANNELS:
        raise PngError("colour type %d is not supported" % colour_type)
    channels = _CHANNELS[colour_type]
    bytes_per_row = width * channels
    _BYTES_PER_PIXEL = max(channels, 1)
    idat = b"".join(payload for ctype, payload in chunks if ctype == b"IDAT")
    if not idat:
        raise PngError("no IDAT data")
    try:
        raw = zlib.decompress(idat)
    except zlib.error as exc:
        raise PngError("IDAT zlib stream is broken: %s" % exc)
    pixels = _unfilter(raw, width, height, bytes_per_row)
    return width, height, bit_depth, colour_type, pixels


def _filter_row(kind, row, prev, bpp):
    """Filter one unfiltered scanline; returns the filtered bytes."""
    out = bytearray(len(row))
    if kind == 0:
        return bytes(row)
    for i, value in enumerate(row):
        left = row[i - bpp] if i >= bpp else 0
        up = prev[i] if prev else 0
        if kind == 1:
            pred = left
        elif kind == 2:
            pred = up
        elif kind == 3:
            pred = (left + up) >> 1
        else:  # kind == 4
            up_left = prev[i - bpp] if (prev and i >= bpp) else 0
            pred = _paeth(left, up, up_left)
        out[i] = (value - pred) & 0xFF
    return bytes(out)


def _filter_score(filtered):
    """Sum of absolute values, treating bytes as signed — the usual
    heuristic for picking the filter that compresses best."""
    return sum(b if b < 128 else 256 - b for b in filtered)


def encode_png(width, height, bit_depth, colour_type, pixels):
    """Rebuild a PNG from unfiltered pixel bytes.

    Each scanline tries all five filter types and keeps the one whose
    filtered bytes score lowest (smallest sum of absolute signed values),
    then the whole stream is compressed at zlib level 9. A photo like
    this one compresses far better filtered than raw: filter 0 alone
    blows past the 1 MiB gate, while the per-row choice stays under it.
    """
    channels = _CHANNELS[colour_type]
    bytes_per_row = width * channels
    if len(pixels) != bytes_per_row * height:
        raise PngError("pixel buffer has the wrong length")
    bpp = max(channels, 1)
    raw = bytearray()
    prev = None
    for y in range(height):
        start = y * bytes_per_row
        row = pixels[start:start + bytes_per_row]
        best = min(
            (_filter_score(_filter_row(kind, row, prev, bpp)), kind)
            for kind in range(5)
        )[1]
        raw.append(best)
        raw += _filter_row(best, row, prev, bpp)
        prev = row
    ihdr = struct.pack(">IIBBBBB", width, height, bit_depth, colour_type, 0, 0, 0)
    return (
        PNG_SIGNATURE
        + _one_chunk(b"IHDR", ihdr)
        + _one_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _one_chunk(b"IEND", b"")
    )


def gate_report(path, data, width, height):
    """Check the competition gate and print one report line per fact."""
    size_ok = len(data) <= MAX_BYTES
    dims_ok = width <= MAX_SIDE and height <= MAX_SIDE
    verdict = "PASS" if (size_ok and dims_ok) else "FAIL"
    print("output: %s" % path)
    print("dimensions: %dx%d (limit %dx%d) -> %s"
          % (width, height, MAX_SIDE, MAX_SIDE, "ok" if dims_ok else "OVER"))
    print("bytes: %d (limit %d) -> %s"
          % (len(data), MAX_BYTES, "ok" if size_ok else "OVER"))
    print("gate: %s" % verdict)
    return verdict == "PASS"


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    asset_path = os.path.join(here, "assets", "cat.png")
    out_path = "/output/entry.png"

    with open(asset_path, "rb") as handle:
        asset = handle.read()
    width, height, bit_depth, colour_type, pixels = decode_png(asset)
    print("asset: %s (%dx%d, %d bytes, colour type %d, %d chunks)"
          % (asset_path, width, height, len(asset), colour_type,
             len(split_chunks(asset))))

    encoded = encode_png(width, height, bit_depth, colour_type, pixels)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as handle:
        handle.write(encoded)

    with open(out_path, "rb") as handle:
        written = handle.read()
    out_w, out_h, out_bd, out_ct, out_pixels = decode_png(written)
    if (out_w, out_h) != (width, height):
        raise PngError("output dimensions changed on re-read")
    if (out_bd, out_ct) != (bit_depth, colour_type):
        raise PngError(
            "output IHDR changed: bit depth %d / colour type %d, asset had "
            "%d / %d" % (out_bd, out_ct, bit_depth, colour_type))
    if out_pixels != pixels:
        raise PngError("output pixels differ from the asset")
    print("pixels: output matches the asset exactly")
    print("header: output IHDR matches the asset (bit depth %d, colour "
          "type %d, %d chunks)" % (out_bd, out_ct, len(split_chunks(written))))
    ok = gate_report(out_path, written, out_w, out_h)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
