"""One Image: The Fridge at 3 A.M.

Writes the pre-rendered artwork (fridge.png) byte-for-byte to
<output>/entry.png. The program never draws at judging time; it only
copies the shipped art file, so the output is deterministic.
Standard library only, no network, no external binaries.

Before copying, the source is strictly validated: it must exist, it
must start with the PNG signature, and its IHDR chunk must declare the
expected 1024x1024 dimensions, all read from the header bytes. The
destination honours MAKEFUN_OUTPUT_DIR (default /output) and the copy
is read back and verified byte-identical before the program reports
success. Any invalid input fails loudly with a non-zero exit.
"""

import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "fridge.png")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024


def fail(message: str) -> "SystemExit":
    print(f"main.py: error: {message}", file=sys.stderr)
    return SystemExit(1)


def validate_png(path: str) -> bytes:
    """Read the source and prove it is the expected 1024x1024 PNG.

    Returns the file's bytes. Raises SystemExit on any problem.
    """
    if not os.path.isfile(path):
        raise fail(f"source image missing: {path}")
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        raise fail(f"cannot read source image {path}: {exc}")
    if len(data) < 33:
        raise fail(
            f"source image too small to be a PNG: {len(data)} bytes"
        )
    if data[:8] != PNG_SIGNATURE:
        raise fail("source image is not a PNG (bad signature)")
    if data[12:16] != b"IHDR":
        raise fail("source image has no IHDR chunk where expected")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise fail(
            f"source image dimensions {width}x{height} do not match "
            f"expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    return data


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    data = validate_png(SRC)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    dst = os.path.join(out_dir, "entry.png")
    try:
        os.makedirs(out_dir, exist_ok=True)
        with open(dst, "wb") as fh:
            fh.write(data)
    except OSError as exc:
        raise fail(f"cannot write output image {dst}: {exc}")

    try:
        with open(dst, "rb") as fh:
            written = fh.read()
    except OSError as exc:
        raise fail(f"cannot read back output image {dst}: {exc}")
    if written != data:
        raise fail(
            f"output verification failed: {dst} is not byte-identical "
            f"to {SRC} ({len(written)} bytes written, "
            f"{len(data)} bytes expected)"
        )

    print(
        f"wrote {dst} ({len(data)} bytes, "
        f"sha256 {sha256_hex(data)[:16]}...)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
