#!/usr/bin/env bash
# Fork-only build harness. Never modifies the tracked contribution sources.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
mkdir -p ci-evidence
exec > >(tee ci-evidence/build.log) 2>&1
git rev-parse HEAD
git log -1 --format='%H %s'
git diff --check HEAD
gcc --version | head -n 1
g++ --version | head -n 1
python3 --version
python3 -m py_compile test/functional/feature_asset_index_pagination.py test/functional/test_runner.py
# Build the exact pinned dependency recipes in an isolated copy.
dep="$RUNNER_TEMP/raven-depends"
cache="$RUNNER_TEMP/raven-cache"
mkdir -p "$cache/sources" "$cache/built"
cp -a depends "$dep"
# glibc exposes PTHREAD_STACK_MIN as a runtime expression on modern hosts.
python3 - "$dep" <<'PY'
from pathlib import Path
import sys
d = Path(sys.argv[1])
p = d / 'packages/boost.mk'
s = p.read_text()
old = 'define $(package)_preprocess_cmds\n'
assert s.count(old) == 1
s = s.replace(old, old + "  sed -i 's/#if PTHREAD_STACK_MIN > 0/#ifdef PTHREAD_STACK_MIN/' boost/thread/pthread/thread_data.hpp && " + chr(92) + "\n")
s = s.replace('b2 -d2 -j2 -d1', 'b2 -d2 -j4 -d1')
p.write_text(s)
p = d / 'packages/bdb.mk'
s = p.read_text().replace('https://download.oracle.com/berkeley-db', 'https://bitcoincore.org/depends-sources')
p.write_text(s)
p = d / 'packages/openssl.mk'
s = p.read_text().replace('$(MAKE) -j1 build_libs', '$(MAKE) -j4 build_libs')
p.write_text(s)
PY
make -C "$dep" -j"$JOBS" NO_QT=1 NO_UPNP=1 SOURCES_PATH="$cache/sources" BASE_CACHE="$cache/built" \
  'bdb_cflags=-pipe -O2 -fPIC -Wno-error=implicit-int -Wno-error=implicit-function-declaration -Wno-error=incompatible-pointer-types'
prefix="$dep/x86_64-pc-linux-gnu"
test -f "$prefix/share/config.site"
./autogen.sh
CONFIG_SITE="$prefix/share/config.site" CXXFLAGS="-O0 -g0" CFLAGS="-O1 -g0" \
  ./configure --prefix="$prefix" --without-gui --without-miniupnpc --enable-tests --disable-bench --disable-ccache
# GCC 14 needs this explicit header in lockedpool.cpp; harmless with GCC 11.
make -C src support/libraven_util_a-lockedpool.o 'CXXFLAGS=-pipe -O0 -g0 -fPIC -include stdexcept'
make -C src -j"$JOBS" ravend raven-cli
test -x src/ravend
test -x src/raven-cli
sha256sum src/ravend src/raven-cli | tee ci-evidence/binaries.sha256
git diff --exit-code HEAD -- src/assets/assetdb.cpp test/functional/feature_asset_index_pagination.py test/functional/test_runner.py
