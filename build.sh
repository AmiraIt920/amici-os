#!/bin/bash
# Сборка Amici OS. Запускать на Debian 13 или Ubuntu: sudo ./build.sh
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" -eq 0 ] || { echo "Запусти от root: sudo ./build.sh"; exit 1; }
VER="${AMICI_VERSION:-0.8.11}"
apt-get update
apt-get install -y live-build debootstrap xorriso squashfs-tools mtools dosfstools \
  grub-efi-ia32-bin grub-efi-amd64-bin grub-pc-bin
# Файлы, побывавшие в Windows: убираем символы конца строки CRLF
find auto config tools server -type f ! -name '*.png' -exec sed -i 's/\r$//' {} +
chmod +x config/hooks/live/*.hook.chroot auto/config tools/*.sh config/includes.chroot/usr/local/sbin/* config/includes.chroot/usr/local/bin/* config/includes.chroot/usr/local/lib/amici/*.py
chmod 0440 config/includes.chroot/etc/sudoers.d/amici
echo "$VER" > config/includes.chroot/etc/amici-release
# свои звуки: всё из папки sound/ попадает в /usr/share/amici/sound/ (после правки CRLF, чтобы не испортить аудио)
mkdir -p config/includes.chroot/usr/share/amici/sound
cp -r sound/. config/includes.chroot/usr/share/amici/sound/ 2>/dev/null || true
rm -f config/includes.chroot/usr/share/amici/sound/.gitkeep
# включаем службу поиска драйверов (ссылку создаём тут, в Windows ссылки теряются)
W=config/includes.chroot/etc/systemd/system/multi-user.target.wants
mkdir -p "$W" && ln -sf /etc/systemd/system/amici-hw.service "$W/amici-hw.service"
# Свой репозиторий обновлений подключается, если положить публичный ключ amici.key.asc рядом
if [ -f amici.key.asc ]; then
  for t in chroot binary; do
    cp amici.key.asc "config/archives/amici.key.$t"
    cp optional/amici.list "config/archives/amici.list.$t"
  done
fi
lb clean || true
lb config
lb build
ISO=$(ls -1 ./*.iso | head -1)
# Меню загрузки Amici с пунктом «Установить»: правим дерево ISO и пересобираем образ
cp "$ISO" "$ISO.orig"
if tools/patch-tree.sh binary && rm -f "$ISO" .build/binary_iso && lb binary_iso && ls ./*.iso >/dev/null 2>&1; then
  rm -f "$ISO.orig"; echo "Меню Amici добавлено в образ"
else
  echo "ВНИМАНИЕ: свое меню загрузки добавить не удалось, оставляю стандартное"
  rm -f ./*.iso; mv "$ISO.orig" "$ISO"
fi
mkdir -p output
mv ./*.iso "output/amici-os-$VER.iso"
tools/make-ia32.sh || echo "ВНИМАНИЕ: bootia32.efi не собрался, образ всё равно готов"
echo "ISO: output/amici-os-$VER.iso"
echo "Запись на флешку: sudo tools/write-usb.sh output/amici-os-$VER.iso /dev/sdX"
