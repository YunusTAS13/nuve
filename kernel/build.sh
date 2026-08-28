#!/usr/bin/env bash
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL_DIR="$ROOT/kernel"
BUILD_DIR="$KERNEL_DIR/build"
mkdir -p "$BUILD_DIR"

SOURCE_ARG="${1:-kernel.nv}"
if [ -f "$SOURCE_ARG" ]; then
    SOURCE_FILE=$(CDPATH= cd -- "$(dirname -- "$SOURCE_ARG")" && pwd)/$(basename -- "$SOURCE_ARG")
else
    SOURCE_FILE="$KERNEL_DIR/$SOURCE_ARG"
fi
python3 "$ROOT/src/nuve.py" --target c --freestanding "$SOURCE_FILE" > "$BUILD_DIR/kernel.c"
gcc -m32 -ffreestanding -fno-pie -fno-stack-protector -fno-builtin -fno-asynchronous-unwind-tables -ffunction-sections -nostdinc -c "$BUILD_DIR/kernel.c" -o "$BUILD_DIR/kernel.o"
gcc -m32 -ffreestanding -fno-pie -fno-stack-protector -fno-builtin -fno-asynchronous-unwind-tables -ffunction-sections -nostdinc -c "$KERNEL_DIR/runtime.c" -o "$BUILD_DIR/runtime.o"
ld -m elf_i386 -T "$KERNEL_DIR/linker.ld" -o "$BUILD_DIR/kernel.elf" "$BUILD_DIR/kernel.o" "$BUILD_DIR/runtime.o"
objcopy -O binary "$BUILD_DIR/kernel.elf" "$BUILD_DIR/kernel.bin"

BYTES=$(wc -c < "$BUILD_DIR/kernel.bin")
SECTORS=$(( (BYTES + 511) / 512 ))
if [ "$SECTORS" -lt 1 ] || [ "$SECTORS" -gt 60 ]; then
    echo "Kernel boyutu BIOS demo sınırını aşıyor: $SECTORS sektör" >&2
    exit 1
fi
nasm -f bin -dKERNEL_SECTORS="$SECTORS" "$KERNEL_DIR/boot.asm" -o "$BUILD_DIR/boot.bin"
cat "$BUILD_DIR/boot.bin" "$BUILD_DIR/kernel.bin" > "$BUILD_DIR/nuve.img"
truncate -s $(( (SECTORS + 1) * 512 )) "$BUILD_DIR/nuve.img"
echo "Nüve kernel image hazır: $BUILD_DIR/nuve.img ($SECTORS kernel sektörü)"
echo "QEMU: qemu-system-i386 -drive format=raw,file=$BUILD_DIR/nuve.img"
