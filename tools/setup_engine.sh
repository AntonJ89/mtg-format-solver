#!/usr/bin/env bash
# Build everything the simulator needs: Forge at the pinned commit with our patches, run/res and the runner classes.
#
# usage: tools/setup_engine.sh [forge_dir]        (default ../forge; about 4 minutes on a fresh machine)
#
# Needs JDK 17+, Maven, git. Does nothing if the last build used the same commit, patches and runner sources.
# The checkout in forge_dir is reset to the pinned commit, so don't keep your own changes there.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
forge=$(realpath -m "${1:-$root/../forge}")
commit=$(tr -d '[:space:]' < "$root/patches/FORGE_COMMIT")
mapfile -t patches < <(grep -v '^\s*\(#\|$\)' "$root/patches/series")

for p in "$root"/patches/*.patch; do  # a patch nobody listed would silently be left out of the build
  grep -qxF "$(basename "$p")" "$root/patches/series" || { echo "patches/$(basename "$p") is not in patches/series" >&2; exit 1; }
done

cd "$root"
stamp=$( { echo "$commit $forge"; cat patches/series; (cd patches && cat "${patches[@]}"); cat runner/src/mtgsim/*.java; } | sha256sum | cut -d' ' -f1)
if [ -f forge.jar ] && [ -e run/res/cardsfolder ] && [ "$(cat run/engine.stamp 2>/dev/null)" = "$stamp" ]; then
  echo "engine is up to date (Forge ${commit:0:8}, ${#patches[@]} patches)"
  exit 0
fi

if [ ! -d "$forge/.git" ]; then
  git clone -q --filter=blob:none --no-checkout https://github.com/Card-Forge/forge.git "$forge"
fi
git -C "$forge" cat-file -e "$commit^{commit}" 2>/dev/null || git -C "$forge" fetch -q origin
git -C "$forge" checkout -q -f --detach "$commit"
git -C "$forge" clean -fdq
for p in "${patches[@]}"; do
  git -C "$forge" apply "$root/patches/$p"
done

(cd "$forge" && mvn -B -q -T 4 -pl forge-gui-desktop -am -DskipTests -Dcheckstyle.skip package)
cp "$forge"/forge-gui-desktop/target/forge-gui-desktop-*-jar-with-dependencies.jar forge.jar
mkdir -p run runner/classes
ln -sfn "$forge/forge-gui/res" run/res
javac -cp forge.jar -d runner/classes runner/src/mtgsim/*.java
echo "$stamp" > run/engine.stamp
echo "built Forge ${commit:0:8} with ${#patches[@]} patches"
