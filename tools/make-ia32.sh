#!/bin/sh
# Собирает 32-битный UEFI-загрузчик bootia32.efi (нужен планшетам вроде Acer Switch 10).
# Нужен пакет: grub-efi-ia32-bin
set -e
cd "$(dirname "$0")"
cat > grub-embed.cfg <<'CFG'
search --no-floppy --file --set=root /live/filesystem.squashfs
set prefix=($root)/boot/grub
configfile ($root)/boot/grub/grub.cfg
CFG
grub-mkstandalone -O i386-efi -o bootia32.efi \
  --modules="part_gpt part_msdos fat iso9660 search search_fs_file configfile normal linux all_video gfxterm gfxmenu font png jpeg gettext echo test ls cat reboot halt boot loopback regexp sleep chain" \
  --locales="" --themes="" \
  "boot/grub/grub.cfg=./grub-embed.cfg"
rm -f grub-embed.cfg
echo "Готово: tools/bootia32.efi"
