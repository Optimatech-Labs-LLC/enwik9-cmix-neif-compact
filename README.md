# cmix-neif compact on enwik9

**89,331,944 bytes, decoder included.** OptimaTech Labs reduced Marcus Wölk’s cmix-neif 2.0 archive by 14,448 bytes. The self-extractor restored all 1,000,000,000 bytes of enwik9 in a clean directory. The run receipt records a direct comparison against the canonical corpus and a SHA-256 check. [Download the archive and receipt](https://github.com/Optimatech-Labs-LLC/enwik9-cmix-neif-compact/releases/tag/v0.1.0)

| Component | cmix-neif 2.0 | Compact | Bytes saved |
|---|---:|---:|---:|
| Packed transformer weights | 3,744,629 | 3,734,300 | 10,329 |
| Packed decoder | 183,885 | 179,766 | 4,119 |
| Compressed text | 85,417,870 | 85,417,870 | 0 |
| Trailer | 8 | 8 | 0 |
| **Self-extracting archive** | **89,346,392** | **89,331,944** | **14,448** |

Twelve integer matrices use predictions from earlier columns. Two use low-rank predictions. Encoding the corrections preserves the original weights. Size-oriented compilation and machine outlining reduced the packed decoder. The text stream comes directly from upstream, so this release reports decode time only. The score uses the Large Text Compression Benchmark’s archive size including the decoder. [Upstream result and methods](https://github.com/marwoelk/cmix-neif-2.0) · [Matt Mahoney’s benchmark](https://mattmahoney.net/dc/text.html)

## Verify the release

Download the release assets into one directory. On Linux, run `sha256sum -c SHA256SUMS`. With a local copy of canonical, uncompressed enwik9, run the following command from an x86-64-v3 Linux system with Python 3. The verifier also works in x64 Ubuntu on WSL2. Allow about 25 GB of free working space.

```sh
python3 verify.py --archive compact.archive9 --reference /absolute/path/to/enwik9
```

The verifier hashes the inputs and launches a copy of the archive in a new, empty directory. It checks the decoder’s exit status and compares every restored byte with the reference. A passing run writes a fresh receipt. Our Intel Core Ultra 9 275HX took 41 h 13 min 44 s to decode under WSL2 and about 3.1 s to verify the output. Peak child RSS was 10,224,624 KiB.

| File | SHA-256 |
|---|---|
| compact.archive9 | `963ac92f351b46661510a2c5fe51788a85c0749d6baf7ebda2228f3aa888e93e` |
| Restored enwik9 | `159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc` |

## Reproduce the archive

The tagged source includes the packed decoder, compact weights, assembly script and full verifier. To reproduce the scored archive from the official cmix-neif 2.0 archive, run these commands in the source directory. The assembly script checks both the input and output hashes.

```sh
curl -fLO https://marwoelk.de/cmix-neif-2.0/archive9
python3 assemble.py archive9 compact-rebuilt.archive9
cmp compact-rebuilt.archive9 compact.archive9
```

The modified decoder source is in `src/`, based on upstream commit `35d1957a5074db802fc134126afc77b76d931761`. The weight coding tools and matrix selection are in `weights/`. To compile the decoder separately, use the Ubuntu toolchain described in `src/environment.txt` and `src/install.sh`, obtain the publisher’s original `comp9`, and run `bash build-decoder.sh /absolute/path/to/comp9`. The script compares the compiled and shipped decoder bytes. Compiler and linker versions can affect that comparison. [Upstream binary distribution](https://marwoelk.de/cmix-neif-2.0/)

Marcus Wölk and the upstream cmix contributors developed the compressor and trained model. OptimaTech Labs made the weight-format and decoder-build changes in this derivative in 2026. See LICENSE and NOTICE.md for licensing and upstream attribution.
