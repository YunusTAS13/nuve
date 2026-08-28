#!/usr/bin/env bash
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
IMAGE="$ROOT/kernel/build/nuve.img"
if [ ! -f "$IMAGE" ]; then
    "$ROOT/kernel/build.sh"
fi
exec qemu-system-i386 -m 16M -drive format=raw,file="$IMAGE"
