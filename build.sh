#!/bin/sh
# Builds ./vitals.
set -eu
cd "$(dirname "$0")"
PATH="$HOME/.blood/bin:$PATH"
sh tools/get_bgrep.sh
blood build vitals.main -o ./vitals
