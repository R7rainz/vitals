"""Makes light.png, the one light on the ground of the pages: strongest under the name, wide, and gone before the text gets long. Run it after a change here.
Between two dark greys an ordinary gradient shows its steps as lines. Here a pattern of single dots leads from each step to the next, so no edge is left.
Only how strong the light is stands in the file. Its colour is --light in page.css. One dot covers two pixels of the page."""
import math, os, struct, zlib

WIDE, HIGH, PEAK = 1200, 450, 13  # dots, dots, and the strongest light out of 255


def threshold(x, y, bits=4):
    """An even order of all dots in a square of 16 by 16 (Bayer)."""
    t = 0
    for i in range(bits):
        a, b = x >> i & 1, y >> i & 1
        t = t * 4 + (2 * (a ^ b) + b)
    return (t + .5) / 4 ** bits


def strength(x, y):
    far = math.hypot((x - WIDE / 2) / (WIDE / 2), y / HIGH)
    return PEAK * (.5 + .5 * math.cos(math.pi * far)) ** 1.1 if far < 1 else 0


def png():
    order = [[threshold(x, y) for x in range(16)] for y in range(16)]
    rows = b"".join(b"\0" + bytes(int(strength(x, y) + order[y % 16][x % 16]) for x in range(WIDE)) for y in range(HIGH))
    part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", WIDE, HIGH, 8, 3, 0, 0, 0)) + part(b"PLTE", b"\xff" * 3 * (PEAK + 1))
            + part(b"tRNS", bytes(range(PEAK + 1))) + part(b"IDAT", zlib.compress(rows, 9)) + part(b"IEND", b""))


if __name__ == "__main__":
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "light.png"), "wb") as f:
        f.write(png())
