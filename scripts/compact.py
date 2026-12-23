"""Repack a local Blender seekable Zstandard stream. Python 3.14 or newer.

Use only with a trusted file you created. Preserve block order and every
uncompressed byte. Reject unrecognized layouts, including per-frame CRC
tables. Always use a new output name. No Blender installation is needed
for this step. Check the new file in Blender before distributing a copy.
"""
import argparse
import hashlib
import os
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ZIP = 0x8F92EAB1
SKIP = 0x184D2A5E
END = struct.Struct("<IBI")
PAIR = struct.Struct("<II")


def index(fp):
    end = fp.seek(-END.size, 2)
    n, desc, magic = END.unpack(fp.read(END.size))
    if not 0 < n <= 50000 or desc or magic != ZIP:
        raise ValueError("Unrecognized Blender seek index")
    offset = end - (n + 1) * PAIR.size
    fp.seek(offset)
    tag, length = PAIR.unpack(fp.read(PAIR.size))
    if tag != SKIP or length != PAIR.size * n + END.size:
        raise ValueError("Unrecognized table")
    result = list(PAIR.iter_unpack(fp.read(PAIR.size * n)))
    if sum(c for c, u in result) != offset or any(
            not 0 < c <= 16 * 1024**2 or not 0 < u <= 16 * 1024**2
            for c, u in result):
        raise ValueError("Unexpected frame length")
    fp.seek(0)
    return result


def compact(source, target, threads, levels):
    from compression import zstd

    def compress(pair):
        blob, size = pair
        raw = zstd.decompress(blob)
        if len(raw) != size:
            raise ValueError("Wrong block size in source")
        best = blob
        if len(blob) >= 1500:
            for level in levels:
                data = zstd.compress(raw, level=level)
                if len(data) < len(best):
                    best = data
        return best, size

    # Exclusive creation protects the original and all existing files.
    with source.open("rb") as old:
        blocks = index(old)
        if not zstd.decompress(old.read(blocks[0][0])).startswith(b'BLENDER'):
            raise ValueError("Unrecognized Blender header")
        old.seek(0)
        with target.open("xb") as output, ThreadPoolExecutor(max_workers=threads) as pool:
            output_index = []
            chunk = ((old.read(c), u) for c, u in blocks)
            for i, (blob, size) in enumerate(pool.map(compress, chunk, buffersize=2 * threads), start=1):
                output.write(blob)
                output_index.append((len(blob), size))
                if i % 250 == 0:
                    print(i, "of", len(blocks), flush=True)
            n = len(output_index)
            output.write(PAIR.pack(SKIP, PAIR.size * n + END.size))
            for item in output_index:
                output.write(PAIR.pack(*item))
            output.write(END.pack(n, 0, ZIP))
            output.flush()
            os.fsync(output.fileno())

        # Read back the saved file. Use its own index for each new length.
        h = hashlib.sha256()
        with target.open("rb") as new:
            for (c, u), (j, k) in zip(index(old), index(new), strict=True):
                before, after = zstd.decompress(old.read(c)), zstd.decompress(new.read(j))
                if u != k or u != len(before) or before != after:
                    raise ValueError("Verification failed")
                h.update(after)
    print("Verified", len(blocks), "unchanged blocks. Raw SHA-256", h.hexdigest())
    print("File sizes", source.stat().st_size, "to", target.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=4)
    parser.add_argument("--levels", type=int, nargs="+", default=[6, 13])
    args = parser.parse_args()
    if any(n < 1 or n > 18 for n in args.levels):
        parser.error("Use compression levels between 1 and 18.")
    compact(args.source, args.output, args.workers, args.levels)
