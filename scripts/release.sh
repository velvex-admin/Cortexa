#!/usr/bin/env bash
# Builds the one file the owner needs: dist/cortexa-<version>.tar.gz with the interface already built.
set -euo pipefail
cd "$(dirname "$0")/.."
version="$(python3 -c "import re;print(re.search(r'__version__ = \"(.+?)\"', open('backend/cortexa/__init__.py').read())[1])")"
sha="$(curl -fsSL --retry 3 "https://github.com/prefix-dev/pixi/releases/download/v0.87.0/pixi-x86_64-unknown-linux-musl.tar.gz" | sha256sum | cut -d' ' -f1)"
[ "${#sha}" = 64 ] || { echo "no checksum for pixi"; exit 1; }
grep -q "cortexa-$version.tar.gz" docs/USER_GUIDE.md || { echo "docs/USER_GUIDE.md names another version"; exit 1; }
tools/build_swift.sh
[ -f backend/cortexa/flight/_swift.so ] || { echo "the fast sums are missing"; exit 1; }
(cd apps/web && npx tsc --noEmit -p . && npx vite build >/dev/null 2>&1)
stage="$(mktemp -d)"; out="$stage/cortexa-$version"
mkdir -p "$out/apps/web" dist
cp -r backend catalogue hangar register pixi.toml pixi.lock scripts "$out/"
cp -r apps/web/dist "$out/apps/web/dist"
mkdir -p "$out/docs" && cp -r docs/LICENCES.md "$out/docs/" 2>/dev/null || true
cp LICENSE NOTICE.md "$out/"
find "$out" -name __pycache__ -type d -prune -exec rm -rf {} +
sed -i "s/@PIXI_SHA256@/$sha/" "$out/scripts/install.sh"
rm -f "$out/scripts/release.sh"
tar -C "$stage" -czf "dist/cortexa-$version.tar.gz" "cortexa-$version"
rm -rf "$stage"
(cd dist && sha256sum "cortexa-$version.tar.gz")
du -h "dist/cortexa-$version.tar.gz"
