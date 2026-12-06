"""Run the exact compact self-extractor and compare its full output with enwik9."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import struct
import subprocess
import tempfile
import time

ARCHIVE_SHA = "963ac92f351b46661510a2c5fe51788a85c0749d6baf7ebda2228f3aa888e93e"
CORPUS_SHA = "159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc"
ARCHIVE_SIZE = 89_331_944
CORPUS_SIZE = 1_000_000_000
CHUNK = 4 * 1024 * 1024

def check(path, size, expected):
    if path.stat().st_size != size:
        raise ValueError(f"Wrong file length: {path}")
    h = hashlib.sha256()
    with path.open("rb") as f:
        for data in iter(lambda: f.read(CHUNK), b""):
            h.update(data)
    if h.hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch: {path}")

def compare(reference, restored):
    if restored.is_symlink() or restored.stat().st_size != CORPUS_SIZE:
        raise ValueError("Unexpected restored file or length")
    n = 0
    h = hashlib.sha256()
    with reference.open("rb") as original, restored.open("rb") as output:
        while True:
            a, b = original.read(CHUNK), output.read(CHUNK)
            if a != b:
                raise ValueError(f"Mismatch in block beginning at byte {n}")
            if not b:
                break
            h.update(b)
            n += len(b)
    if n != CORPUS_SIZE or h.hexdigest() != CORPUS_SHA:
        raise ValueError("Restored corpus differs from canonical enwik9")
    return n, h.hexdigest()

def main():
    base = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=base/"compact.archive9")
    parser.add_argument("--reference", type=Path, default=base/"enwik9.reference")
    parser.add_argument("--check-inputs", action="store_true")
    args = parser.parse_args()
    check(args.archive, ARCHIVE_SIZE, ARCHIVE_SHA)
    check(args.reference, CORPUS_SIZE, CORPUS_SHA)
    with args.archive.open("rb") as f:
        f.seek(-8, 2)
        payload, weights = struct.unpack("<II", f.read(8))
    if (payload, weights) != (85_417_870, 3_734_300):
        raise ValueError("Unexpected archive trailer")
    print("Archive and canonical reference verified.", flush=True)
    if args.check_inputs:
        return
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise SystemExit("Use native x86-64 Linux or x64 Ubuntu on WSL2.")
    info = dict(line.split(":", 1) for line in Path("/proc/cpuinfo").read_text().split("\n\n")[0].splitlines() if ":" in line)
    info = {k.strip():v.strip() for k,v in info.items()}
    if not {"avx2","fma","bmi2"}.issubset(info.get("flags","").split()):
        raise SystemExit("CPU lacks required x86-64-v3 instructions.")
    work = Path(tempfile.mkdtemp(prefix="verified-decode-", dir=Path.cwd()))
    clean = work/"restore"
    clean.mkdir()
    executable = clean/"archive9"
    shutil.copyfile(args.archive, executable)
    executable.chmod(0o755)
    check(executable, ARCHIVE_SIZE, ARCHIVE_SHA)
    print(f"Run directory: {work}\nFollow: tail -f {work/'decode.log'}", flush=True)
    _, hard = resource.getrlimit(resource.RLIMIT_STACK)
    resource.setrlimit(resource.RLIMIT_STACK, (hard, hard))
    started = time.time()
    start = time.monotonic()
    with (work/"decode.log").open("xb") as log:
        subprocess.run(["./archive9"], cwd=clean, stdout=log, stderr=subprocess.STDOUT,
                       stdin=subprocess.DEVNULL, env={"PATH":"/usr/bin:/bin","LANG":"C","HOME":str(work)}, check=True)
    elapsed = time.monotonic()-start
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    n, digest = compare(args.reference, clean/"enwik9_uncompressed")
    check(executable, ARCHIVE_SIZE, ARCHIVE_SHA)
    receipt = dict(result="passed", archive_bytes=ARCHIVE_SIZE, archive_sha256=ARCHIVE_SHA,
                   decoded_bytes=n, restored_sha256=digest, compared_bytes=n, decoder_exit=0,
                   decoder_bytes=ARCHIVE_SIZE-payload-weights-8, packed_weights_bytes=weights,
                   text_payload_bytes=payload, trailer_bytes=8, decode_seconds=elapsed,
                   verify_output_seconds=time.monotonic()-start-elapsed, decode_started_unix=started,
                   cpu=info.get("model name"), kernel=platform.release(), peak_child_rss_kib=rss)
    tmp = work/"receipt.tmp"
    tmp.write_text(json.dumps(receipt,indent=2)+"\n")
    os.replace(tmp,work/"receipt.json")
    print(json.dumps(receipt,indent=2),flush=True)

if __name__ == "__main__":
    main()
