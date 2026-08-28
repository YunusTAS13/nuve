#!/usr/bin/env bash
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
"$ROOT/kernel/build.sh" gui.nv
exec "$ROOT/kernel/run.sh"
