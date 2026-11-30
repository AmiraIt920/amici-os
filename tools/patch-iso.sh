#!/bin/bash
# Заменяет меню загрузки готового ISO на меню Amici (с пунктом «Установить»).
# Использование: tools/patch-iso.sh вход.iso выход.iso
set -euo pipefail
IN="${1:?укажи входной ISO}"; OUT="${2:?укажи выходной ISO}"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT

LIST=$(xorriso -indev "$IN" -find /live -maxdepth 1 -type f 2>/dev/null | tr -d "'")
KERN=$(echo "$LIST" | grep -E '^/live/vmlinuz' | head -1)
INIT=$(echo "$LIST" | grep -E '^/live/initrd' | head -1)
[ -n "$KERN" ] && [ -n "$INIT" ] || { echo "Не найдены ядро или initrd в /live"; exit 1; }
echo "ядро: $KERN, initrd: $INIT"

OPTS="boot=live components quiet splash username=amici hostname=amici locales=ru_RU.UTF-8"

cat > "$W/grub.cfg" <<EOF
set default=0
set timeout=10
set menu_color_normal=white/black
set menu_color_highlight=black/light-gray
search --no-floppy --set=root --file /live/filesystem.squashfs

menuentry "Amici OS - Install" {
    linux $KERN $OPTS amici.install=1
    initrd $INIT
}
menuentry "Amici OS - Live (try without installing)" {
    linux $KERN $OPTS
    initrd $INIT
}
menuentry "Amici OS - Safe mode (nomodeset)" {
    linux $KERN $OPTS nomodeset
    initrd $INIT
}
menuentry "Reboot" { reboot }
menuentry "Power off" { halt }
EOF

MAPS=(-map "$W/grub.cfg" /boot/grub/grub.cfg)
if xorriso -indev "$IN" -find /isolinux -name live.cfg 2>/dev/null | grep -q live.cfg; then
cat > "$W/live.cfg" <<EOF
label amici-install
  menu label ^Amici OS - Install
  linux $KERN
  initrd $INIT
  append $OPTS amici.install=1

label amici-live
  menu label ^Amici OS - Live (try without installing)
  menu default
  linux $KERN
  initrd $INIT
  append $OPTS

label amici-safe
  menu label ^Amici OS - Safe mode
  linux $KERN
  initrd $INIT
  append $OPTS nomodeset
EOF
  MAPS+=(-map "$W/live.cfg" /isolinux/live.cfg)
fi

xorriso -indev "$IN" -outdev "$OUT" -boot_image any replay "${MAPS[@]}" -commit 2>&1 | tail -3
[ -s "$OUT" ] && echo "Готово: $OUT"
