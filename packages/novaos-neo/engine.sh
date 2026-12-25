#!/bin/bash
# Compiles the engine of Neo AI: llama-server of llama.cpp, from one fixed commit of its source.
#   engine.sh DIR   -> DIR/llama-server, its libraries, LICENSE files
# Needs git, cmake, ninja and g++ (Debian: git cmake ninja-build g++). About 4 minutes with 4 cores.
# It runs on every 64-bit PC: the fastest of the enclosed CPU variants is picked when it starts.
set -euo pipefail
OUT=$(realpath -m "$1")
TAG=b13712
COMMIT=0376b39f91ade6d482b3a863771cb18114c6fa9e
WORK=${NEO_WORK:-$(mktemp -d)}
if [ ! -d "$WORK/src" ]; then
	git -c advice.detachedHead=false clone -q --depth 1 -b "$TAG" https://github.com/ggml-org/llama.cpp "$WORK/src"
fi
[ "$(git -C "$WORK/src" rev-parse HEAD)" = "$COMMIT" ] || { echo "llama.cpp $TAG is not the expected commit" >&2; exit 1; }
cmake -S "$WORK/src" -B "$WORK/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON \
	-DGGML_NATIVE=OFF -DGGML_BACKEND_DL=ON -DGGML_CPU_ALL_VARIANTS=ON -DGGML_OPENMP=OFF -DGGML_CCACHE=OFF \
	-DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF \
	-DLLAMA_OPENSSL=OFF -DCMAKE_BUILD_WITH_INSTALL_RPATH=ON '-DCMAKE_INSTALL_RPATH=$ORIGIN' >"$WORK/cmake.log" || { tail -30 "$WORK/cmake.log" >&2; exit 1; }
ninja -C "$WORK/build" llama-server >"$WORK/build.log" || { tail -40 "$WORK/build.log" >&2; exit 1; }
mkdir -p "$OUT"
cp -a "$WORK"/build/bin/llama-server "$WORK"/build/bin/lib*.so* "$OUT/"
find "$OUT" -name 'lib*.so' -type l -delete          # only needed to compile against them
find "$OUT" -type f -exec strip --strip-unneeded {} +
cp "$WORK/src/LICENSE" "$OUT/LICENSE-llama.cpp"
cp "$WORK/src/licenses/LICENSE-jsonhpp" "$OUT/"
sed -n '/^\/\/  *Copyright/,/^\/\/  *MIT License/p' "$WORK/src/vendor/cpp-httplib/httplib.h" | sed 's#^// *##' >"$OUT/LICENSE-cpp-httplib"
sed '1,/^Copyright/d' "$WORK/src/LICENSE" >>"$OUT/LICENSE-cpp-httplib"      # the text of the MIT licence
echo "$TAG $COMMIT" >"$OUT/VERSION"
[ -n "${NEO_WORK:-}" ] || rm -rf "$WORK"
