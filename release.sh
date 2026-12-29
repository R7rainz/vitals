#!/bin/sh
# Builds the download for this computer into dist/: the program and bgrep in one archive, and its checksum.
# It publishes nothing. To release, attach both files to a GitHub release, where install.sh looks for them.
set -eu
cd "$(dirname "$0")"

case "$(uname -s)-$(uname -m)" in
    Darwin-arm64) target=macos-arm64 ;;
    Linux-aarch64) target=linux-arm64 ;;
    *) echo "release: no build for this computer yet" >&2; exit 1 ;;
esac
name="vitals-$target.tar.gz"

./build.sh
[ -x bgrep ] || { echo "release: bgrep is missing, see the message above" >&2; exit 1; }
mkdir -p dist
tar -czf "dist/$name" vitals bgrep bgrep-LICENSE.txt
cd dist
if command -v shasum >/dev/null; then shasum -a 256 "$name" >"$name.sha256"; else sha256sum "$name" >"$name.sha256"; fi
echo "dist/$name and dist/$name.sha256 are ready"
