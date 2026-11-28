#!/bin/sh
# Публикация нового пакета в apt-репозиторий. Использование: ./publish.sh amici-shell_0.2_amd64.deb
# Нужен пакет reprepro. Каталог $REPO отдаётся любым веб-сервером по адресу https://amici.pp.ua/apt
set -e
REPO="${REPO:-/var/www/amici-apt}"
mkdir -p "$REPO/conf"
cp "$(dirname "$0")/conf/distributions" "$REPO/conf/distributions"
reprepro -b "$REPO" includedeb stable "$@"
