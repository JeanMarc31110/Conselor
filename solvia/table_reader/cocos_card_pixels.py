"""Identify a PokerStars card texture by comparing its GL pixels to installed card PNGs."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import struct
import zlib


_CARD_FILE = re.compile(r"^(10|[2-9tjqka])([shdcobefan])$", re.I)
_SUITS = {"s": "S", "a": "S", "h": "H", "n": "H",
          "c": "C", "o": "C", "f": "C", "d": "D", "b": "D", "e": "D"}


@dataclass(frozen=True)
class CardTexture:
    code: str
    width: int
    height: int
    rgba: bytes
    opaque_pixels: tuple[int, ...]
    feature: tuple[int, ...] = ()


def _feature(pixels: bytes, width: int, height: int) -> tuple[int, ...]:
    """Compact spatial color fingerprint used to shortlist full-image matches."""
    values = []
    for gy in range(24):
        y = ((2 * gy + 1) * height) // 48
        for gx in range(16):
            x = ((2 * gx + 1) * width) // 32
            offset = (y * width + x) * 4
            values.append((pixels[offset] >> 4) << 8
                          | (pixels[offset + 1] >> 4) << 4
                          | (pixels[offset + 2] >> 4))
    return tuple(values)


def _card_code(stem: str) -> str | None:
    match = _CARD_FILE.fullmatch(stem)
    if not match:
        return None
    rank = match.group(1).upper()
    if rank == "10":
        rank = "T"
    return rank + _SUITS[match.group(2).lower()]


def _read_indexed_png(path: Path) -> tuple[int, int, bytes] | None:
    """Decode the 8-bit palette PNGs shipped in PokerStars' simple card theme."""
    raw = path.read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos, palette, transparency = 8, None, b""
    compressed = bytearray()
    width = height = depth = color_type = None
    while pos + 12 <= len(raw):
        length = struct.unpack_from(">I", raw, pos)[0]
        kind = raw[pos + 4:pos + 8]
        start = pos + 8
        end = start + length
        if end + 4 > len(raw):
            return None
        chunk = raw[start:end]
        if kind == b"IHDR":
            width, height, depth, color_type, compression, filtering, interlace = struct.unpack(">IIBBBBB", chunk)
            if compression or filtering or interlace:
                return None
        elif kind == b"PLTE":
            palette = chunk
        elif kind == b"tRNS":
            transparency = chunk
        elif kind == b"IDAT":
            compressed.extend(chunk)
        elif kind == b"IEND":
            break
        pos = end + 4
    if (depth, color_type) != (8, 3) or not width or not height or not palette or len(palette) % 3:
        return None
    try:
        scanlines = zlib.decompress(compressed)
    except zlib.error:
        return None
    stride = width
    previous = bytearray(stride)
    indices = bytearray()
    offset = 0

    def paeth(a: int, b: int, c: int) -> int:
        estimate = a + b - c
        da, db, dc = abs(estimate - a), abs(estimate - b), abs(estimate - c)
        return a if da <= db and da <= dc else b if db <= dc else c

    for _ in range(height):
        if offset + 1 + stride > len(scanlines):
            return None
        filter_type = scanlines[offset]
        offset += 1
        row = bytearray(scanlines[offset:offset + stride])
        offset += stride
        for x in range(stride):
            left = row[x - 1] if x else 0
            up = previous[x]
            upper_left = previous[x - 1] if x else 0
            if filter_type == 1:
                row[x] = (row[x] + left) & 0xFF
            elif filter_type == 2:
                row[x] = (row[x] + up) & 0xFF
            elif filter_type == 3:
                row[x] = (row[x] + (left + up) // 2) & 0xFF
            elif filter_type == 4:
                row[x] = (row[x] + paeth(left, up, upper_left)) & 0xFF
            elif filter_type != 0:
                return None
        indices.extend(row)
        previous = row
    rgba = bytearray()
    palette_size = len(palette) // 3
    for index in indices:
        if index >= palette_size:
            return None
        base = index * 3
        rgba.extend((palette[base], palette[base + 1], palette[base + 2],
                     transparency[index] if index < len(transparency) else 255))
    return width, height, bytes(rgba)


def load_card_textures(directory: str | Path) -> list[CardTexture]:
    """Load all canonical card identities and aliases from a PokerStars theme dir."""
    grouped: dict[str, list[CardTexture]] = {}
    for path in Path(directory).glob("*.png"):
        code = _card_code(path.stem)
        decoded = _read_indexed_png(path) if code else None
        if not decoded:
            continue
        width, height, rgba = decoded
        opaque = tuple(i for i in range(width * height) if rgba[i * 4 + 3] != 0)
        if not opaque:
            continue
        grouped.setdefault(code, []).append(
            CardTexture(code, width, height, rgba, opaque, _feature(rgba, width, height))
        )
    return [texture for code in sorted(grouped) for texture in grouped[code]]


def _distance(pixels: bytes, texture: CardTexture) -> tuple[float, float]:
    if len(pixels) != len(texture.rgba):
        return 1.0, 1.0
    width_times_height = texture.width * texture.height
    alpha_mismatches = sum(pixels[i * 4 + 3] != texture.rgba[i * 4 + 3]
                           for i in range(width_times_height))
    mismatches = 0
    for i in texture.opaque_pixels:
        offset = i * 4
        if (pixels[offset] != texture.rgba[offset]
                or pixels[offset + 1] != texture.rgba[offset + 1]
                or pixels[offset + 2] != texture.rgba[offset + 2]):
            mismatches += 1
    return mismatches / len(texture.opaque_pixels), alpha_mismatches / width_times_height


def match_card_texture(
    pixels: bytes,
    width: int,
    height: int,
    textures: list[CardTexture],
    *,
    max_mismatch: float = 0.03,
    min_margin: float = 0.04,
) -> tuple[str | None, dict]:
    """Return an exact card only when its full-image match is clear and bounded."""
    usable = [t for t in textures if t.width == width and t.height == height]
    if not usable:
        return None, {"reason": "no_template_match"}
    row_size = width * 4
    flipped = b"".join(pixels[y * row_size:(y + 1) * row_size]
                       for y in reversed(range(height)))
    if all(texture.feature for texture in usable):
        coarse: dict[str, int] = {}
        for oriented in (pixels, flipped):
            observed = _feature(oriented, width, height)
            for texture in usable:
                score = sum(a != b for a, b in zip(observed, texture.feature))
                prior = coarse.get(texture.code)
                if prior is None or score < prior:
                    coarse[texture.code] = score
        shortlist = sorted((score, code) for code, score in coarse.items())
        if len(shortlist) > 1 and shortlist[1][0] - shortlist[0][0] < 8:
            return None, {"reason": "ambiguous_coarse_match", "best": shortlist[0][1],
                          "coarse_gap": shortlist[1][0] - shortlist[0][0]}
        candidate_codes = {code for _, code in shortlist[:2]}
    else:
        candidate_codes = {texture.code for texture in usable}

    ranked: dict[str, tuple[float, float]] = {}
    for texture in usable:
        if texture.code not in candidate_codes:
            continue
        for oriented in (pixels, flipped):
            score, alpha_score = _distance(oriented, texture)
            if alpha_score > 0.01:
                continue
            prior = ranked.get(texture.code)
            if prior is None or score < prior[0]:
                ranked[texture.code] = (score, alpha_score)
    ordered = sorted((score, code, alpha) for code, (score, alpha) in ranked.items())
    if not ordered:
        return None, {"reason": "no_template_match"}
    best_score, best_code, best_alpha = ordered[0]
    runner_up = ordered[1][0] if len(ordered) > 1 else 1.0
    detail = {"best": best_code, "mismatch": round(best_score, 6),
              "alpha_mismatch": round(best_alpha, 6), "next_mismatch": round(runner_up, 6)}
    if best_score > max_mismatch:
        detail["reason"] = "mismatch_too_large"
        return None, detail
    if runner_up - best_score < min_margin:
        detail["reason"] = "ambiguous_match"
        return None, detail
    return best_code, detail
