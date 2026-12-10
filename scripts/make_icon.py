"""Draw the Pantheon logo (a Greek temple) as app/web/pantheon.svg and app/web/pantheon.ico,
and the one-file exe's unpacking splash as app/web/splash.png.

Run:  uv run python -m scripts.make_icon
One shape list feeds both files, so the page logo and the .exe icon stay the same.
The .ico holds PNG images at the Windows sizes. Only the standard library is used.
"""

import struct
import zlib
from pathlib import Path

__all__ = ["SHAPES", "SIZES", "bmp", "ico", "inside", "main", "png", "splash", "svg"]

GRID = 64  # the shapes use a 64 x 64 grid
TILE = (10, 17, 24)  # the Overseer night blue
GOLD = (217, 180, 90)
TILE_RADIUS = 13
SIZES = (16, 24, 32, 48, 64, 128, 256)
SAMPLES = 4  # 4 x 4 samples a pixel smooth the edges
SPLASH = (360, 220)  # the splash: the logo on the main menu's near-black, text drawn under it
SPLASH_BG = (4, 8, 11)
SPLASH_LOGO = 112
OUT = Path(__file__).resolve().parent.parent / "app" / "web"

# (kind, values): "tri" is three points; "rect" is x, y, width, height. All are gold.
COLUMNS = [("rect", (13.4 + i * 10.4, 27, 6, 20)) for i in range(4)]
SHAPES = [
    ("tri", ((32, 7), (6, 21), (58, 21))),  # the pediment
    ("rect", (8, 22.5, 48, 3)),  # the entablature
    *COLUMNS,
    ("rect", (9, 48.5, 46, 3)),  # the top step
    ("rect", (6, 52.5, 52, 4)),  # the bottom step
]


def _in_tile(x: float, y: float) -> bool:
    r = TILE_RADIUS
    cx = min(max(x, r), GRID - r)
    cy = min(max(y, r), GRID - r)
    return 0 <= x <= GRID and 0 <= y <= GRID and (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def _in_tri(x: float, y: float, pts) -> bool:
    (ax, ay), (bx, by), (cx, cy) = pts
    d1 = (x - bx) * (ay - by) - (ax - bx) * (y - by)
    d2 = (x - cx) * (by - cy) - (bx - cx) * (y - cy)
    d3 = (x - ax) * (cy - ay) - (cx - ax) * (y - ay)
    return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))


def inside(x: float, y: float) -> str:
    """Return "gold", "tile" or "" for one point of the 64 x 64 grid."""
    if not _in_tile(x, y):
        return ""
    for kind, v in SHAPES:
        if kind == "tri" and _in_tri(x, y, v):
            return "gold"
        if kind == "rect" and v[0] <= x <= v[0] + v[2] and v[1] <= y <= v[1] + v[3]:
            return "gold"
    return "tile"


def _pixel(px: int, py: int, size: int) -> bytes:
    gold = tile = 0
    for sy in range(SAMPLES):
        for sx in range(SAMPLES):
            x = (px + (sx + 0.5) / SAMPLES) * GRID / size
            y = (py + (sy + 0.5) / SAMPLES) * GRID / size
            hit = inside(x, y)
            gold += hit == "gold"
            tile += hit == "tile"
    cover = gold + tile
    if not cover:
        return bytes(4)
    rgb = [round((g * gold + t * tile) / cover) for g, t in zip(GOLD, TILE, strict=True)]
    return bytes([*rgb, round(255 * cover / SAMPLES**2)])


def _encode(width: int, height: int, rows: bytes) -> bytes:
    """A PNG from RGBA rows, each row led by its filter byte."""

    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    head = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)  # 8-bit RGBA
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", head)
        + chunk(b"IDAT", zlib.compress(rows, 9))
        + chunk(b"IEND", b"")
    )


def png(size: int) -> bytes:
    """Return the logo as a PNG of size x size pixels."""
    rows = b"".join(
        b"\x00" + b"".join(_pixel(px, py, size) for px in range(size)) for py in range(size)
    )
    return _encode(size, size, rows)


def splash() -> bytes:
    """Return the splash the one-file exe shows while it unpacks: the logo on near-black."""
    width, height = SPLASH
    left, top = (width - SPLASH_LOGO) // 2, 34
    rows = []
    for y in range(height):
        row = bytearray(b"\x00")
        for x in range(width):
            r, g, b, a = SPLASH_BG + (255,)
            lx, ly = x - left, y - top
            if 0 <= lx < SPLASH_LOGO and 0 <= ly < SPLASH_LOGO:
                pr, pg, pb, pa = _pixel(lx, ly, SPLASH_LOGO)
                r, g, b = (round((c * pa + bg * (255 - pa)) / 255) for c, bg in
                           zip((pr, pg, pb), SPLASH_BG, strict=True))  # fmt: skip
            row += bytes((r, g, b, a))
        rows.append(bytes(row))
    return _encode(width, height, b"".join(rows))


def bmp(size: int) -> bytes:
    """Return the logo as an icon bitmap (32-bit BGRA, bottom-up, with an empty AND mask).

    The small icon sizes must be bitmaps: Explorer and the .NET window icon may not read PNG there.
    """
    head = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    rows = []
    for py in reversed(range(size)):
        row = b"".join(_pixel(px, py, size) for px in range(size))
        rows.append(
            b"".join(row[i : i + 4][2::-1] + row[i + 3 : i + 4] for i in range(0, len(row), 4))
        )
    mask = bytes(((size + 31) // 32) * 4 * size)
    return head + b"".join(rows) + mask


def ico() -> bytes:
    """Return a Windows .ico: a bitmap for each size under 256, and a PNG for 256."""
    images = [png(s) if s >= 256 else bmp(s) for s in SIZES]
    out = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    for size, data in zip(SIZES, images, strict=True):
        side = size % 256  # 0 means 256
        out += struct.pack("<BBBBHHII", side, side, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    return out + b"".join(images)


def svg() -> str:
    """Return the logo as an SVG document."""
    gold = "#{:02x}{:02x}{:02x}".format(*GOLD)
    tile = "#{:02x}{:02x}{:02x}".format(*TILE)
    parts = [f'<rect width="64" height="64" rx="{TILE_RADIUS}" fill="{tile}"/>']
    for kind, v in SHAPES:
        if kind == "tri":
            pts = " ".join(f"{x:g},{y:g}" for x, y in v)
            parts.append(f'<polygon points="{pts}"/>')
        else:
            parts.append(f'<rect x="{v[0]:g}" y="{v[1]:g}" width="{v[2]:g}" height="{v[3]:g}"/>')
    body = "\n  ".join(parts)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" '
        f'aria-label="Pantheon">\n  <title>Pantheon</title>\n  <g fill="{gold}">\n  {body}\n  '
        "</g>\n</svg>\n"
    )


def main() -> None:
    (OUT / "pantheon.svg").write_text(svg(), encoding="utf-8", newline="\n")
    (OUT / "pantheon.ico").write_bytes(ico())
    (OUT / "splash.png").write_bytes(splash())
    print(f"wrote pantheon.svg, pantheon.ico and splash.png in {OUT}")


if __name__ == "__main__":
    main()
