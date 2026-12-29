#!/bin/sh
# Installs Vitals, or updates it: run it again. No root. It writes the two programs into one folder and nothing else.
#
#   curl -fsSL https://raw.githubusercontent.com/R7rainz/vitals/main/install.sh | sh
#
# VITALS_BIN_DIR picks the folder. VITALS_RELEASE_URL picks where to download from, for tests and mirrors.
set -eu

# Everything is inside a function, so half a download of this file runs nothing.
main() {
    url="${VITALS_RELEASE_URL:-https://github.com/R7rainz/vitals/releases/latest/download}"
    dir="${VITALS_BIN_DIR:-$HOME/.local/bin}"
    # Another program may be called bgrep. Never write over it.
    if [ -z "${VITALS_BIN_DIR:-}" ] && [ -e "$dir/bgrep" ] && [ ! -e "$dir/vitals" ]; then dir="$HOME/.vitals/bin"; fi

    case "$(uname -s)-$(uname -m)" in
        Darwin-arm64) target=macos-arm64 ;;
        Linux-aarch64) target=linux-arm64 ;;
        *) fail "there is no download for this computer yet. See https://github.com/R7rainz/vitals to build it" ;;
    esac
    name="vitals-$target.tar.gz"

    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    for file in "$name" "$name.sha256"; do
        curl -fsSL "$url/$file" -o "$tmp/$file" || fail "$url/$file could not be downloaded"
    done
    if command -v shasum >/dev/null; then sum="shasum -a 256"; else sum=sha256sum; fi
    # The sum is compared here, not with `-c`, so it can only ever be about the file just downloaded.
    [ "$($sum "$tmp/$name" | cut -d' ' -f1)" = "$(cut -d' ' -f1 "$tmp/$name.sha256")" ] ||
        fail "the download is damaged (its checksum does not match)"
    tar -xzf "$tmp/$name" -C "$tmp"
    [ -f "$tmp/vitals" ] && [ -f "$tmp/bgrep" ] || fail "the download is incomplete"

    mkdir -p "$dir"
    for file in bgrep vitals; do
        # Copy beside the old one and rename, so a running Vitals is never written into.
        cp "$tmp/$file" "$dir/.$file.new"
        chmod 755 "$dir/.$file.new"
        mv -f "$dir/.$file.new" "$dir/$file"
    done

    echo "Vitals is installed in $dir. If it is already running, restart it to use this version."
    case ":$PATH:" in
        *":$dir:"*) echo "Start it with: vitals" ;;
        *) printf '%s is not on your PATH. Add this line to your shell settings (such as ~/.zshrc):\n  export PATH="%s:$PATH"\n' "$dir" "$dir"
           echo "Or start it with: $dir/vitals" ;;
    esac
}

fail() {
    echo "vitals: $1. Nothing was installed." >&2
    exit 1
}

main
