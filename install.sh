#!/bin/sh
# Installs Vitals, or updates it: run it again. No root. It writes the two programs into one folder and nothing else.
#
#   curl -fsSL https://raw.githubusercontent.com/R7rainz/vitals/main/install.sh | sh
#
# VITALS_BIN_DIR picks the folder. VITALS_RELEASE_URL picks where to download from, for tests and mirrors. VITALS_PORT is where the
# running Vitals listens, when that is not the usual port.
set -eu

# Everything is inside a function, so half a download of this file runs nothing.
main() {
    url="${VITALS_RELEASE_URL:-https://github.com/R7rainz/vitals/releases/latest/download}"
    # Also where GitHub sends us on to. A mirror may be anything.
    only='=https'; [ -z "${VITALS_RELEASE_URL:-}" ] || only='=https,http,file'
    dir="${VITALS_BIN_DIR:-$HOME/.local/bin}"
    # Another program may be called bgrep. Never write over it.
    if [ -z "${VITALS_BIN_DIR:-}" ] && [ -e "$dir/bgrep" ] && [ ! -e "$dir/vitals" ]; then dir="$HOME/.vitals/bin"; fi
    # Ours holds the name of its own setting. This asks without running a stranger's program.
    if [ -e "$dir/vitals" ] && ! grep -q VITALS_HOME "$dir/vitals" 2>/dev/null; then
        fail "$dir/vitals is something else with the same name. Set VITALS_BIN_DIR to another folder"
    fi
    old=; [ ! -e "$dir/vitals" ] || old=yes
    [ ! -d "$dir/bgrep" ] || fail "$dir/bgrep is a folder"

    case "$(uname -s)-$(uname -m)" in
        Darwin-arm64) target=macos-arm64 ;;
        Linux-aarch64) target=linux-arm64 ;;
        Linux-x86_64) target=linux-x64 ;;
        *) fail "there is no download for this computer yet. See https://github.com/R7rainz/vitals to build it" ;;
    esac
    name="vitals-$target.tar.gz"

    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"; rm -f "$dir/.vitals.new" "$dir/.bgrep.new"' EXIT
    for file in "$name" "$name.sha256"; do
        curl -fsSL --proto "$only" "$url/$file" -o "$tmp/$file" || fail "$url/$file could not be downloaded"
    done
    if command -v shasum >/dev/null; then sum="shasum -a 256"; else sum=sha256sum; fi
    # The sum is compared here, not with `-c`, so it can only ever be about the file just downloaded.
    found=$($sum "$tmp/$name" | cut -d' ' -f1)
    [ -n "$found" ] || fail "the download could not be checked, because shasum and sha256sum are missing"
    [ "$found" = "$(cut -d' ' -f1 "$tmp/$name.sha256")" ] || fail "the download is damaged (its checksum does not match)"
    tar -xzf "$tmp/$name" -C "$tmp" || fail "the download could not be unpacked"
    [ -f "$tmp/vitals" ] && [ -f "$tmp/bgrep" ] || fail "the download is incomplete"
    # Such as a Linux with an older or another C library.
    "$tmp/vitals" version >/dev/null 2>&1 || fail "the download does not run on this computer. See https://github.com/R7rainz/vitals to build it"

    # Copy both beside the old ones, then rename, so a running Vitals is never written into and a full disk changes nothing.
    mkdir -p "$dir" || fail "$dir could not be made"
    for file in bgrep vitals; do
        cp "$tmp/$file" "$dir/.$file.new" && chmod 755 "$dir/.$file.new" || fail "$dir could not be written to"
    done
    mv -f "$dir/.bgrep.new" "$dir/bgrep" && mv -f "$dir/.vitals.new" "$dir/vitals" || fail "$dir could not be written to"

    echo "Vitals is installed in $dir."
    if [ -n "$old" ]; then
        # The agents run in the background, also without the app. While one works, this says so and changes nothing.
        "$dir/vitals" restart ${VITALS_PORT:+--port "$VITALS_PORT"} || true
        echo "Close the app and open it again, so that it is the new version too."
    fi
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
