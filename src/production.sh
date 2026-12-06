#!/bin/bash

#SEED="$1"
#UPDATE_LIMIT="$2"

SEED="923"
UPDATE_LIMIT="3000"

CFLAGS_DEFINES="-DSEED=$SEED -DUPDATE_LIMIT=$UPDATE_LIMIT"

# The weight container that gets embedded as the fourth block.
WEIGHTS_FILE="weights-poc8m_w2048_tf2t3_pruned_v5k_np2.c5"

# ---------------------------------------------------------------------------
# Packaging.  There are no options: the toolchain, the section stripping and
# the packer are fixed here, because the submitted binary is defined by exactly
# this combination.  clang-18 + lld-18 is not a preference -- built with 17 the
# packed binary is 596 B larger, and it counts twice in the score.
# ---------------------------------------------------------------------------
LLVM_VER="18"
CXX_BIN="clang++-$LLVM_VER"
PROFDATA_BIN="llvm-profdata-$LLVM_VER"
STRIP_BIN="llvm-strip-$LLVM_VER"
OBJCOPY_SS="llvm-objcopy-$LLVM_VER"
PAK_SSTRIP="1"
# The packer is the context-mixing stub of tools_src/packer.
PAK_PACKER="cmstub"

# building with PGO
if [[ "1" == "1" && -s ./pgo_data/default.profdata ]]; then
  echo "Reusing existing PGO profile ./pgo_data/default.profdata"
else
  rm -rf pgo_data
  mkdir -p pgo_data
  make CC="$CXX_BIN" CFLAGS_DEFINES="$CFLAGS_DEFINES" prof_gen -j || exit 1

  ./cmix -c ./prof_input/input ./prof_comp > ./prof_output
  # The real -e run enters compression through the dictionary/preprocessor path;
  # include a small sample of that route so PGO does not overfit to nodict only.
  # Only the run with the dictionary may get a corpus-representative stream
  # (K1_TRAIN_FILE), because that is the route the -e path takes; the run
  # without dictionary above covers a path -e never takes.
  K1_TRAIN="./prof_input/input"
  ./cmix -c ./dictionary/english.dic "$K1_TRAIN" ./prof_comp_dict > ./prof_output_dict
  rm ./prof_comp ./prof_output ./prof_comp_dict ./prof_output_dict
  "$PROFDATA_BIN" merge -output=default.profdata ./pgo_data/*
  mv default.profdata pgo_data/
fi

# `|| exit 1`: without it the script would continue after a failed make (for
# example a stop by the section guard) and pack the binary of a previous run.
make CC="$CXX_BIN" CFLAGS_DEFINES="$CFLAGS_DEFINES" prof_use -j5 || exit 1
# Function order (cmstub only): the context-mixing packer codes
# the image better when functions with similar code lie next to each other.
# The order is computed from this first link - its stripped image after the
# packer's address transform and its linker map (symorder.py, deterministic)
# - and a second build links the functions in that order.  Same code, other
# layout; 2.327 B in S on cmix-neif-1.0.
if [[ "$PAK_PACKER" == "cmstub" && "1" == "1" ]]; then
  PAK_STUB_DIR="./tools_src/packer"
  cp -f cmix symorder.img
  "$STRIP_BIN" --strip-all symorder.img
  objcopy --remove-section=.comment \
    --remove-section=.note.gnu.property \
    --remove-section=.note.gnu.build-id \
    --remove-section=.note.ABI-tag \
    symorder.img
  "$OBJCOPY_SS" --strip-sections symorder.img
  gcc -O2 -w -o symorder_tool "$PAK_STUB_DIR/pack_tool.c" || exit 1
  ./symorder_tool xform symorder.img symorder.x || exit 1
  python3 "$PAK_STUB_DIR/symorder.py" symorder.x cmix.map > symbol_order.txt || exit 1
  rm -f symorder.img symorder.x symorder_tool
  make CC="$CXX_BIN" CFLAGS_DEFINES="$CFLAGS_DEFINES" prof_use -j5 \
    LINK_ORDER="-Wl,--symbol-ordering-file=$PWD/symbol_order.txt -Wl,--no-warn-symbol-ordering" || exit 1
fi
# Drop non-runtime ELF metadata before packing. The binary is already linked with
# -s; these sections are extra loader/comment notes and do not affect behavior.
# Keep the image WITH section headers for the section guard, which runs in
# the packer's build_packer.sh (after sstrip, objdump -d no longer works).
cp -f cmix cmix.cutguard 2>/dev/null || true
# The map of this link, kept next to the image: the helper build below links
# again and overwrites cmix.map, so the guard could not be re-run later.
cp -f cmix.map cmix.unpacked.map 2>/dev/null || true
"$STRIP_BIN" --strip-all cmix || true
# This must be GNU objcopy.  GNU objcopy and llvm-objcopy produce different
# program headers (9 bytes) and therefore different binaries; the GNU result is
# 64 B smaller once packed (128 B in S), and the release sha256 rests on it.
# .eh_frame/.eh_frame_hdr: GNU objcopy zeroes them in place (same length,
# 56 B of headers and content change).  The program has no exceptions and no
# unwind tables of its own; without a frame table an exception from libstdc++
# ends in terminate as it does today.
objcopy --remove-section=.comment \
  --remove-section=.note.gnu.property \
  --remove-section=.note.gnu.build-id \
  --remove-section=.note.ABI-tag \
  --remove-section=.eh_frame \
  --remove-section=.eh_frame_hdr \
  cmix 2>/dev/null || true

# sstrip: drop the section header table and .shstrtab.  llvm-objcopy
# --strip-sections first (same result), tools_src/sstrip.c as the fallback.
if [[ "$PAK_SSTRIP" == "1" ]]; then
  if "$OBJCOPY_SS" --strip-sections cmix 2>/dev/null; then
    echo "sstrip: $OBJCOPY_SS --strip-sections"
  else
    make CC="$CXX_BIN" sstrip || exit 1
    ./sstrip cmix cmix.sstripped || exit 1
    mv cmix.sstripped cmix
    chmod +x cmix
  fi
fi
