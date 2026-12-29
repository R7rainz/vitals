#!/bin/sh
# Puts Blood's own file search (bgrep, MIT, github.com/anomalyco/blood) next to ./vitals. One fixed version, checked
# against its published checksum. Without it search_files still works, but with the much slower system grep.
set -eu
cd "$(dirname "$0")/.."
[ -x bgrep ] && [ -f bgrep-LICENSE.txt ] && exit 0
VERSION=0.1.9
case "$(uname -s)-$(uname -m)" in
    Darwin-arm64) target=macos-arm64 sum=dee688d0274f37107aac96eafc5f37cba7df2dbac00aa06e11bc685c518c37d1 ;;
    Linux-aarch64) target=linux-arm64 sum=ed2705dd278fcbf027e82de9860c0a25935fba0586cabb504ddf240d2f95bea4 ;;
    *) echo "bgrep: no build for this computer, search_files will use grep"; exit 0 ;;
esac
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL "https://anoma.ly/release/bgrep/files/$sum/bgrep-$VERSION-$target.tar.gz" -o "$tmp/bgrep.tar.gz" ||
    { echo "bgrep: could not be downloaded, search_files will use grep"; exit 0; }
echo "$sum  $tmp/bgrep.tar.gz" | shasum -a 256 -c - >/dev/null
tar -xzf "$tmp/bgrep.tar.gz" -C "$tmp"
found=$(find "$tmp" -type f -name bgrep | head -1)
chmod +x "$found"
# Its license travels with it in a release.
cat "$(dirname "$found")/LICENSE" "$(dirname "$found")/UNICODE-LICENSE.txt" >bgrep-LICENSE.txt
mv "$found" bgrep
