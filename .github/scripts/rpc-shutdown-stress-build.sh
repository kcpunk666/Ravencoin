#!/usr/bin/env bash
set -euo pipefail
test "$(git rev-parse HEAD)" = "$TARGET_SHA"
if [[ "$PROFILE" == modern ]]; then
  export CC=gcc-13 CXX=g++-13
  "$CC" --version
  "$CXX" --version
  grep '#define BOOST_LIB_VERSION' /usr/include/boost/version.hpp
  dpkg-query -W 'libboost*-dev' libssl-dev libdb5.3++-dev libevent-dev
  ./autogen.sh
  CXXFLAGS="-O0 -g0 -fPIC" CFLAGS="-O1 -g0" ./configure --without-gui --without-miniupnpc --with-incompatible-bdb --enable-tests --disable-bench --disable-ccache
else
  gcc --version
  g++ --version
  dep="$RUNNER_TEMP/raven-depends"
  cache="$RUNNER_TEMP/raven-cache"
  mkdir -p "$cache/sources" "$cache/built"
  cp -a depends "$dep"
  # Same isolated legacy dependency adjustments as our asset pagination CI.
  # No tracked Ravencoin source or forced header is modified.
  python3 - "$dep" <<'PY'
from pathlib import Path
import sys
d = Path(sys.argv[1])
p = d / 'packages/boost.mk'
s = p.read_text().replace('https://boostorg.jfrog.io/artifactory/main/release/', 'https://archives.boost.io/release/')
old = 'define $(package)_preprocess_cmds\n'
assert s.count(old) == 1
s = s.replace(old, old + "  sed -i 's/#if PTHREAD_STACK_MIN > 0/#ifdef PTHREAD_STACK_MIN/' boost/thread/pthread/thread_data.hpp && " + chr(92) + "\n")
s = s.replace('b2 -d2 -j2 -d1', 'b2 -d2 -j4 -d1')
p.write_text(s)
p = d / 'packages/bdb.mk'
p.write_text(p.read_text().replace('https://download.oracle.com/berkeley-db', 'https://bitcoincore.org/depends-sources'))
p = d / 'packages/openssl.mk'
p.write_text(p.read_text().replace('$(MAKE) -j1 build_libs', '$(MAKE) -j4 build_libs'))
PY
  make -C "$dep" -j"$JOBS" NO_QT=1 NO_UPNP=1 SOURCES_PATH="$cache/sources" BASE_CACHE="$cache/built" \
    'bdb_cflags=-pipe -O2 -fPIC -Wno-error=implicit-int -Wno-error=implicit-function-declaration -Wno-error=incompatible-pointer-types'
  prefix="$dep/x86_64-pc-linux-gnu"
  test -f "$prefix/share/config.site"
  if [[ "${EVENT_VARIANT:-pinned}" == legacy ]]; then
    legacy="$GITHUB_WORKSPACE/libevent-legacy"
    git -C "$legacy" log -1 --format='%H %s' | tee "$EVIDENCE/libevent-source.log"
    # Replace only the private copied dependency prefix, not the target source.
    rm -rf "$prefix/include/event2"
    rm -f "$prefix/include/event.h" "$prefix/lib"/libevent*.a "$prefix/lib/pkgconfig"/libevent*.pc
    (
      cd "$legacy"
      ./autogen.sh
      ./configure --prefix="$prefix" --disable-shared --disable-openssl --disable-libevent-regress --disable-samples --with-pic
      make -j"$JOBS"
      make install
    )
  fi
  export PKG_CONFIG_PATH="$prefix/lib/pkgconfig"
  pkg-config --modversion libevent | tee "$EVIDENCE/libevent-version.log"
  case "${EVENT_VARIANT:-pinned}" in
    pinned) test "$(pkg-config --modversion libevent)" = 2.1.12-stable ;;
    legacy) test "$(pkg-config --modversion libevent)" = 2.1.8-stable ;;
    *) exit 1 ;;
  esac

  grep '#define BOOST_LIB_VERSION' "$prefix/include/boost/version.hpp"
  ./autogen.sh
  CONFIG_SITE="$prefix/share/config.site" CXXFLAGS="-O0 -g0" CFLAGS="-O1 -g0" \
    ./configure --prefix="$prefix" --without-gui --without-miniupnpc --enable-tests --disable-bench --disable-ccache
fi
# Confirm tests and the wallet are enabled; avoid a false pass from a disabled runner.
python3 - <<'PY'
import configparser
c = configparser.ConfigParser()
c.read('test/config.ini')
for opt in ('ENABLE_RAVEND', 'ENABLE_UTILS', 'ENABLE_WALLET'):
    assert c['components'].getboolean(opt), opt
PY
make -C src -j"$JOBS" ravend raven-cli
test -x src/ravend
test -x src/raven-cli
sha256sum src/ravend src/raven-cli | tee "$EVIDENCE/binaries.sha256"
git diff --exit-code HEAD -- src test configure.ac
