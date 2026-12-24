#!/usr/bin/env python3
"""Validate sing-box SRS rule-set files.

Checks each file, in order:
  1. size >= MIN_SIZE (default 32 bytes) — only guards against empty
     responses / error pages / truncated fetches. Deliberately NOT 256:
     legitimate service-routing files are tiny (geosite-zoom.srs is 69 B,
     geosite-reddit.srs 194 B, geosite-linkedin.srs 204 B).
  2. magic bytes ``SRS`` and version byte in 1..5.
  3. the payload at offset 4 is a complete zlib stream: the first byte
     must be a zlib header (CMF 0x78, compression method 8 = deflate)
     and ``zlib.decompressobj`` must reach end-of-stream with no trailing
     bytes and non-empty output. zlib verifies its own Adler-32 checksum
     during decompression, so a passing decompress proves the payload's
     method and checksum are intact.

Usage: python3 scripts/validate_srs.py [--min-size N] <file.srs>...
Exit code is non-zero on the first failure; per-file results are printed.
"""

import argparse
import sys
import zlib

MIN_SIZE = 32


def check_srs(path: str, min_size: int) -> tuple[int, int, int]:
    """Return (file_size, version, decompressed_size) or raise AssertionError."""
    data = open(path, "rb").read()
    size = len(data)
    assert size >= min_size, f"{path}: size {size} < {min_size} (empty/truncated fetch?)"
    assert len(data) >= 4, f"{path}: too short for an SRS header"
    assert data[:3] == b"SRS", f"{path}: bad magic {data[:3]!r}, expected b'SRS'"
    version = data[3]
    assert 1 <= version <= 5, f"{path}: bad version {version}, expected 1..5"
    # zlib stream starts right after the 4-byte header. CMF 0x78 means
    # CINFO 7 (32 KiB window) + CM 8 (deflate); FCHECK requires the
    # 16-bit CMF/FLG value to be a multiple of 31.
    assert data[4] == 0x78 and (data[4] * 256 + data[5]) % 31 == 0, (
        f"{path}: bad zlib header {data[4:6].hex()}, expected CMF 0x78 + valid FCHECK"
    )
    dec = zlib.decompressobj()
    out = dec.decompress(data[4:])
    out += dec.flush()
    assert dec.eof, f"{path}: zlib stream truncated (no end-of-stream marker)"
    assert not dec.unused_data, f"{path}: {len(dec.unused_data)} trailing bytes after zlib stream"
    assert out, f"{path}: zlib payload decompresses to empty output"
    return size, version, len(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--min-size", type=int, default=MIN_SIZE)
    ap.add_argument("files", nargs="+")
    args = ap.parse_args()
    for path in args.files:
        try:
            size, version, dsize = check_srs(path, args.min_size)
        except (AssertionError, zlib.error, OSError) as exc:
            print(f"FAIL {path}: {exc}", file=sys.stderr)
            return 1
        print(f"OK   {path}: {size} B, SRS v{version}, zlib payload -> {dsize} B")
    print(f"validated {len(args.files)} SRS file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
