#!/bin/bash
# Fetches WebKit, the engine of Safari and of every browser on an iPad, for `node tests/ipad/run.mjs --browser webkit`.
# It is Playwright's own build for the Playwright that is installed here, taken out of Playwright's official image at
# mcr.microsoft.com (its download server cannot be reached from the cloud machines): the one layer with WebKit in it,
# 110 MB, checked against the sum the image gives. Nothing else is installed but the few system libraries it lacks.
# usage: tests/ipad/webkit.sh [FOLDER]   (default ~/.cache/ipad-webkit, where the tests look for it; else WEBKIT=FOLDER/pw_run.sh)
set -euo pipefail
DIR=${1:-$HOME/.cache/ipad-webkit}
IMAGE=https://mcr.microsoft.com/v2/playwright
if [ ! -x "$DIR/pw_run.sh" ]; then
  mkdir -p "$(dirname "$DIR")"; rmdir "$DIR" 2> /dev/null || true
  [ ! -e "$DIR" ] || { echo "$DIR holds something else" >&2; exit 1; }
  export NODE_PATH=${NODE_PATH:-$(npm root -g)}
  VERSION=$(node -p "require( 'playwright/package.json' ).version")
  case "$(uname -m)" in x86_64) ARCH=amd64;; aarch64 | arm64) ARCH=arm64;; *) echo "no WebKit for $(uname -m)" >&2; exit 1;; esac
  TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
  json() { node -e "const j = JSON.parse( require( 'fs' ).readFileSync( process.argv[ 1 ], 'utf8' ) ); console.log( $2 )" "$1"; }
  curl -fsSL -m 60 -H 'Accept: application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json' "$IMAGE/manifests/v$VERSION-noble-$ARCH" -o "$TMP/image.json"
  curl -fsSL -m 60 "$IMAGE/blobs/$(json "$TMP/image.json" j.config.digest)" -o "$TMP/how.json"
  # (the image's layers in the order of the steps that made them; steps that changed no file have none)
  N=$(json "$TMP/how.json" "j.history.filter( ( h ) => ! h.empty_layer ).findIndex( ( h ) => / install webkit\\b/.test( h.created_by ) )")
  [ "$N" -ge 0 ] || { echo "the image has no layer with WebKit" >&2; exit 1; }
  SUM=$(json "$TMP/image.json" "j.layers[ $N ].digest.replace( 'sha256:', '' )")
  curl -fsSL -m 900 "$IMAGE/blobs/sha256:$SUM" -o "$TMP/webkit.tgz"
  echo "$SUM  $TMP/webkit.tgz" | sha256sum --quiet -c -
  tar -xzf "$TMP/webkit.tgz" -C "$TMP" --no-same-owner --wildcards 'ms-playwright/webkit-*'
  mv "$TMP"/ms-playwright/webkit-* "$DIR"
fi
# the system libraries it needs (Ubuntu 24.04; the names of its packages). libGLESv2 and libEGL are opened only when a page
# opens, so ldd does not name them: without them the browser starts and closes at its first page.
PACKAGES="libevent-2.1-7t64 libgstreamer-plugins-bad1.0-0 libavif16 libenchant-2-2 libmanette-0.2-0 libwayland-server0 libgles2 libegl1 libegl-mesa0 libgl1-mesa-dri"
missing() {
  ( cd "$DIR/minibrowser-wpe" && for f in bin/* lib/*.so*; do LD_LIBRARY_PATH="$PWD/lib:$PWD/sys/lib" ldd "$f" 2>/dev/null; done | awk '/not found/ { print $1 }' | sort -u )
  local has; has=$(ldconfig -p)
  for lib in libGLESv2.so.2 libEGL.so.1; do [[ "$has" == *"$lib "* ]] || echo "$lib"; done
}
if [ -n "$(missing)" ]; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get install -y --no-install-recommends $PACKAGES > /dev/null 2>&1 || { apt-get update > /dev/null && apt-get install -y --no-install-recommends $PACKAGES > /dev/null; }
  [ -z "$(missing)" ] || { echo "still missing: $(missing | tr '\n' ' ')" >&2; exit 1; }
fi
echo "$DIR/pw_run.sh"
