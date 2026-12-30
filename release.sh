#!/bin/sh
# Builds the download for this computer into dist/: the program, bgrep and their licences in one archive, and its checksum.
# It publishes nothing. .github/workflows/release.yml runs it for every kind of computer and drafts the release.
set -eu
cd "$(dirname "$0")"

# `nobody` leaves out who built it: their account name and what macOS notes about the files.
case "$(uname -s)-$(uname -m)" in
    Darwin-arm64) target=macos-arm64 nobody="--no-mac-metadata --no-xattrs --uid 0 --gid 0 --uname root --gname root" ;;
    Linux-aarch64) target=linux-arm64 nobody="--owner=0 --group=0 --numeric-owner" ;;
    # For every such processor. Blood's own choice, x86-64-v3, does not run on those from before 2013 and on some small ones.
    Linux-x86_64) target=linux-x64 nobody="--owner=0 --group=0 --numeric-owner"; export BLOOD_CPU=generic ;;
    *) echo "release: no build for this computer yet" >&2; exit 1 ;;
esac
name="vitals-$target.tar.gz"

./build.sh
[ -x bgrep ] || { echo "release: bgrep is missing, see the message above" >&2; exit 1; }
# Both programs contain parts of Blood and of what it builds on. Blood builds with the version in package.blood, whichever is the
# default here, and keeps the notices of each version beside it.
blood="$HOME/.blood/toolchains/v$(sed -n 's/^ *toolchain: "\(.*\)"$/\1/p' package.blood)"
cat "$blood/LICENSE" "$blood/UNICODE-LICENSE.txt" "$blood/THIRD-PARTY-NOTICES.md" >THIRD-PARTY-NOTICES.md ||
    { echo "release: the notices of Blood are missing, see the message above" >&2; exit 1; }
mkdir -p dist
tar $nobody -czf "dist/$name" vitals LICENSE bgrep bgrep-LICENSE.txt THIRD-PARTY-NOTICES.md
cd dist
if command -v shasum >/dev/null; then shasum -a 256 "$name" >"$name.sha256"; else sha256sum "$name" >"$name.sha256"; fi
echo "dist/$name and dist/$name.sha256 are ready"
