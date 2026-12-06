#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
: "${1:?Usage: bash build-decoder.sh /absolute/path/to/upstream/comp9}"
mkdir -p prep
cp "$1" prep/comp9
echo '976bf2d309707ab555e0c92720da5508ff0e5e6b846fc7082234262b06767f82  prep/comp9' | sha256sum -c -
gcc -O2 -w src/tools_src/packer/pack_tool.c -o pack-eval
gcc -O2 src/tools_src/sstrip.c -o strip-sections
(cd src && bash production.sh && python3 tools_src/packer/cut_dpath.py cmix.cutguard cmix.unpacked.map encoder_split.lds && cp cmix ../ship-on)
python3 pack.py
sha256sum ship-on.dec components/compact.dec
cmp ship-on.dec components/compact.dec
