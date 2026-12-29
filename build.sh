#!/bin/sh
# Builds ./vitals. The page is embedded first, so the program is a single file.
set -eu
cd "$(dirname "$0")"
PATH="$HOME/.blood/bin:$PATH"
sh tools/embed.sh
sh tools/get_bgrep.sh
blood build vitals.main -o ./vitals
