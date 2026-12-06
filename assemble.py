"""Rebuild compact.archive9 from the published cmix-neif 2.0 archive."""
import argparse
import hashlib
import struct
from pathlib import Path

STOCK = "88dd7087404122d010261e6855afd88875d34dde1f0539377d3e832fc0f6b3fd"
COMPACT = "963ac92f351b46661510a2c5fe51788a85c0749d6baf7ebda2228f3aa888e93e"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    stock = args.stock.read_bytes()
    if hashlib.sha256(stock).hexdigest() != STOCK:
        raise SystemExit("Input must match the published cmix-neif 2.0 archive9.")
    text_size, _ = struct.unpack("<II", stock[-8:])
    text = stock[-8 - text_size:-8]
    components = Path(__file__).resolve().parent / "components"
    weights = (components / "candidate.np2").read_bytes()
    decoder = (components / "compact.dec").read_bytes()
    archive = decoder + weights + text + struct.pack("<II", len(text), len(weights))
    if hashlib.sha256(archive).hexdigest() != COMPACT:
        raise SystemExit("Assembled archive failed its SHA-256 check.")
    with args.output.open("xb") as output:
        output.write(archive)
    print(f"{COMPACT}  {args.output} ({len(archive):,} bytes)")


if __name__ == "__main__":
    main()
