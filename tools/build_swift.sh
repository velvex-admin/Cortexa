#!/usr/bin/env bash
# The fast sums of the flights (D-95), for 64-bit Linux on Intel and AMD processors. Without them Cortexa calculates the same in Python, more slowly.
set -euo pipefail
cd "$(dirname "$0")/../backend/cortexa/flight"
[ "$(uname -sm)" = "Linux x86_64" ] || { echo "not built: this is not 64-bit Linux on Intel or AMD"; exit 0; }
mark=$(sha256sum swift.c | cut -c1-16)
[ -f _swift.so ] && grep -qa "swift:$mark" _swift.so && exit 0
# no -march: it must run on every such processor; no contraction: every operation is rounded as written
gcc -O2 -std=c11 -Wall -Wextra -Werror -fPIC -shared -ffp-contract=off -static-libgcc -DMARK="\"swift:$mark\"" -o _swift.so.part swift.c -lm
mv _swift.so.part _swift.so
