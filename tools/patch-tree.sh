#!/bin/bash
# Подменяет меню загрузки в дереве будущего ISO (папка binary/) на меню Amici с пунктом «Установить».
# Использование: tools/patch-tree.sh binary
set -euo pipefail
T="${1:-binary}"
KERN=$(cd "$T" && ls -1 live/vmlinuz* 2>/dev/null | head -1)
INIT=$(cd "$T" && ls -1 live/initrd* 2>/dev/null | head -1)
[ -n "$KERN" ] && [ -n "$INIT" ] || { echo "Не найдены ядро или initrd в $T/live"; exit 1; }
KERN="/$KERN"; INIT="/$INIT"
echo "ядро: $KERN, initrd: $INIT"

OPTS="boot=live components quiet splash username=amici hostname=amici locales=ru_RU.UTF-8"

mkdir -p "$T/boot/grub"
cat > "$T/boot/grub/grub.cfg" <<EOF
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

if [ -d "$T/isolinux" ]; then
cat > "$T/isolinux/live.cfg" <<EOF
label amici-install
  menu label ^Amici OS - Install
  menu default
  linux $KERN
  initrd $INIT
  append $OPTS amici.install=1

label amici-live
  menu label ^Amici OS - Live (try without installing)
  linux $KERN
  initrd $INIT
  append $OPTS

label amici-safe
  menu label ^Amici OS - Safe mode
  linux $KERN
  initrd $INIT
  append $OPTS nomodeset
EOF
fi
echo "меню Amici записано"
