#!/bin/bash
# usage: packaging/build-deb.sh [version]   (a leading "v" is stripped)
set -euo pipefail
cd "$(dirname "$0")/.."
V="${1:-0.2.0}"; V="${V#v}"
ID=io.github.hsiliev.gPyro
R="build/gpyro_${V}_all"
rm -rf build
mkdir -p "$R/usr/share/icons/hicolor/scalable/apps" "$R/DEBIAN" "$R/usr/lib/gpyro" "$R/usr/bin" "$R/usr/share/applications" "$R/usr/share/mime/packages"
cp -r gpyro main.py "$R/usr/lib/gpyro/"
find "$R" -name __pycache__ -prune -exec rm -rf {} +
sed -i "s/^__version__ = .*/__version__ = \"$V\"/" "$R/usr/lib/gpyro/gpyro/__init__.py"
printf '#!/bin/sh\nexec /usr/bin/python3 /usr/lib/gpyro/main.py "$@"\n' > "$R/usr/bin/gpyro"
chmod 755 "$R/usr/bin/gpyro"
mkdir -p "$R/usr/share/doc/gpyro"; { printf 'Copyright 2026 Hristo Iliev <hsiliev@gmail.com>\n\n'; cat LICENSE; } > "$R/usr/share/doc/gpyro/copyright"
cp "gpyro/icons/hicolor/scalable/apps/$ID.svg" "$R/usr/share/icons/hicolor/scalable/apps/"
cp "packaging/$ID.desktop" "$R/usr/share/applications/"
cp "packaging/$ID.xml" "$R/usr/share/mime/packages/"
sed "s/@VERSION@/$V/" packaging/control > "$R/DEBIAN/control"
find "$R" -type d -exec chmod 755 {} +
find "$R/usr" -type f ! -perm -u+x -exec chmod 644 {} +
chmod 755 "$R/usr/lib/gpyro/main.py"
fakeroot dpkg-deb --build "$R" build/
echo "built build/gpyro_${V}_all.deb"
