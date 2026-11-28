#!/bin/bash
# Записывает ISO на флешку и добавляет 32-битный UEFI-загрузчик.
# Использование: sudo tools/write-usb.sh output/amici-os-0.1.iso /dev/sdX
set -euo pipefail
ISO="${1:?укажи ISO}"; DEV="${2:?укажи устройство флешки, например /dev/sdb}"
HERE="$(cd "$(dirname "$0")" && pwd)"
[ -b "$DEV" ] || { echo "$DEV не найдено"; exit 1; }
[ -f "$HERE/bootia32.efi" ] || "$HERE/make-ia32.sh"
echo "ВНИМАНИЕ: $DEV будет полностью стёрт."; lsblk "$DEV"
read -r -p "Введи YES для продолжения: " A; [ "$A" = YES ] || exit 1
dd if="$ISO" of="$DEV" bs=4M status=progress conv=fsync
sync; partprobe "$DEV" 2>/dev/null || true; sleep 3
ESP=$(lsblk -nrpo NAME,FSTYPE "$DEV" | awk '$2=="vfat"{print $1; exit}')
[ -n "$ESP" ] || { echo "EFI-раздел не найден, скопируй bootia32.efi в EFI/boot/ вручную"; exit 1; }
M=$(mktemp -d); mount "$ESP" "$M"
mkdir -p "$M/EFI/boot"; cp "$HERE/bootia32.efi" "$M/EFI/boot/bootia32.efi"
sync; umount "$M"; rmdir "$M"
echo "Готово: флешка грузится на 64-битном и 32-битном UEFI."
