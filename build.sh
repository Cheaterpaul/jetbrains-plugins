#!/usr/bin/env bash
# Regenerates the theme and packages it as an installable plugin jar.
#
# Optional environment variables (used by CI):
#   VERSION  overrides <version> in plugin.xml for the built jar
set -euo pipefail
cd "$(dirname "$0")"
python3 generate.py

rm -rf build/stage build/PinkIslands.jar
mkdir -p build/stage
cp -r src/main/resources/META-INF src/main/resources/themes build/stage/

if [[ -n "${VERSION:-}" ]]; then
  sed -i -E "s|<version>[^<]*</version>|<version>${VERSION}</version>|" build/stage/META-INF/plugin.xml
fi

(cd build/stage && python3 -I -m zipfile -c ../PinkIslands.jar META-INF themes)
echo "built build/PinkIslands.jar"

