#!/bin/bash
# Deploy the iPhone 6s (N71) iOS 16 builder on macOS 12 without admin rights.
#
# It downloads Apple's Command Line Tools packages, expands them under
# ~/Doubao/ios16-6s/tools/clt, creates user-level clang/git/make wrappers and
# unpacks the patched repo. No sudo, no installer, no GUI.
#
# Usage:
#   bash deploy-macos12-nosudo.sh              # toolchain + repo only
#   WITH_FIRMWARE=1 bash deploy-macos12-nosudo.sh   # also fetch the three IPSWs
#
set -euo pipefail

ROOT="${HOME}/Doubao/ios16-6s"
TOOLS="${ROOT}/tools/clt"
BIN="${ROOT}/tools/bin"
BUNDLE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CLT_BASE="https://swcdn.apple.com/content/downloads/03/28/012-92431-A_FKICGWU4EK/eflw1v4c64sgmvux4ljc083cfjj663wu9g"

say() { printf '\n== %s\n' "$*"; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

[[ "$(uname -s)" == "Darwin" ]] || die "run this on macOS"
mkdir -p "$TOOLS" "$BIN" "$ROOT/work"

# ---------------------------------------------------------------- CLT packages
say "Apple Command Line Tools packages (user-space, no sudo)"
PKGS=(
  "CLTools_Executables.pkg 8eeed85b32e5b72f137e5d0e23e6f9ac2f1bb4f9"
  "CLTools_macOSNMOS_SDK.pkg d20fe9e0ec7ca5493803ff49666425693cdeac89"
  "CLTools_macOSLMOS_SDK.pkg"
)
for entry in "${PKGS[@]}"; do
  set -- $entry
  pkg="$1"; want="${2:-}"
  if [[ ! -f "$TOOLS/$pkg" ]]; then
    say "download $pkg"
    curl -fL --retry 3 --progress-bar -o "$TOOLS/$pkg.part" "$CLT_BASE/$pkg"
    mv "$TOOLS/$pkg.part" "$TOOLS/$pkg"
  fi
  if [[ -n "$want" ]]; then
    got=$(shasum -a 1 "$TOOLS/$pkg" | awk '{print $1}')
    [[ "$got" == "$want" ]] || die "SHA1 mismatch for $pkg (got $got)"
  fi
done

say "expand packages (this is the slow part, several minutes)"
for entry in "${PKGS[@]}"; do
  set -- $entry
  pkg="$1"; name="${pkg%.pkg}"
  dest="$TOOLS/expanded/$name"
  marker="$dest/.expanded"
  if [[ -f "$marker" ]]; then
    echo "already expanded: $name"
    continue
  fi
  rm -rf "$dest"
  # --expand-full creates the destination and extracts the payload too.
  pkgutil --expand-full "$TOOLS/$pkg" "$dest" >/dev/null
  touch "$marker"
done

say "locate clang / git / make / SDK"
CLANG_BIN=$(find "$TOOLS/expanded" -path '*/usr/bin/clang' | head -1)
[[ -n "$CLANG_BIN" ]] || die "clang not found in the expanded CLT payload"
CLT_ROOT=$(dirname "$(dirname "$(dirname "$CLANG_BIN")")")
chmod +x "$CLT_ROOT/usr/bin/"* 2>/dev/null || true
GIT_BIN="$CLT_ROOT/usr/bin/git"
MAKE_BIN="$CLT_ROOT/usr/bin/make"
[[ -x "$GIT_BIN" ]] || die "git not found under $CLT_ROOT"
[[ -x "$MAKE_BIN" ]] || die "make not found under $CLT_ROOT"
SDK=$(find "$TOOLS/expanded" -name 'MacOSX.sdk' | head -1)
if [[ -z "$SDK" ]]; then
  SDK=$(find "$TOOLS/expanded" -name '*.sdk' | head -1)
fi
[[ -n "$SDK" ]] || die "MacOSX.sdk not found in the expanded CLT payloads"
xattr -dr com.apple.quarantine "$TOOLS/expanded" 2>/dev/null || true
echo "CLT_ROOT=$CLT_ROOT"
echo "SDK=$SDK"

# ------------------------------------------------------------- user wrappers
say "create user-level wrappers"
# clang and friends need the SDK and a macOS 12 deployment target injected.
for n in clang clang++; do
  cat > "$BIN/$n" <<EOF
#!/bin/sh
exec "$CLT_ROOT/usr/bin/$n" -isysroot "$SDK" -mmacosx-version-min=12.0 "\$@"
EOF
  chmod 755 "$BIN/$n"
done
for n in gcc cc g++ c++; do
  cat > "$BIN/$n" <<EOF
#!/bin/sh
exec "$CLT_ROOT/usr/bin/clang" -isysroot "$SDK" -mmacosx-version-min=12.0 "\$@"
EOF
  chmod 755 "$BIN/$n"
done

cat > "$BIN/git" <<EOF
#!/bin/sh
export GIT_EXEC_PATH="$CLT_ROOT/usr/libexec/git-core"
export GIT_TEMPLATE_DIR="$CLT_ROOT/usr/share/git-core/templates"
export PERL5LIB="$CLT_ROOT/usr/lib/perl5\${PERL5LIB:+:\$PERL5LIB}"
exec "$GIT_BIN" "\$@"
EOF
chmod 755 "$BIN/git"

cat > "$BIN/make" <<EOF
#!/bin/sh
exec "$MAKE_BIN" "\$@"
EOF
chmod 755 "$BIN/make"

cat > "$BIN/xcrun" <<EOF
#!/bin/sh
case "\${1:-}" in
  --show-sdk-path) echo "$SDK"; exit 0 ;;
  --find) shift; command -v "\$1"; exit \$? ;;
  -f) shift; exec "\$@" ;;
esac
exec "\$@"
EOF
chmod 755 "$BIN/xcrun"

for n in ld as ar ranlib nm strip lipo otool install_name_tool dsymutil; do
  [[ -x "$CLT_ROOT/usr/bin/$n" ]] && ln -sf "$CLT_ROOT/usr/bin/$n" "$BIN/$n"
done

cat > "$ROOT/env.sh" <<EOF
# source this before building
export DEVELOPER_DIR="$CLT_ROOT"
export SDKROOT="$SDK"
export MACOSX_DEPLOYMENT_TARGET=12.0
export GIT_EXEC_PATH="$CLT_ROOT/usr/libexec/git-core"
export PATH="$BIN:\$PATH"
EOF

# ------------------------------------------------------------------- repo
say "unpack the patched repo"
if [[ ! -d "$ROOT/iphone6s-ios16-src" ]]; then
  tar -xzf "$BUNDLE/repo.tar.gz" -C "$ROOT"
else
  echo "repo already present: $ROOT/iphone6s-ios16-src"
fi
cp -f "$BUNDLE/iphone6s-ios16-n71.patch" "$ROOT/" 2>/dev/null || true
cp -f "$BUNDLE/iPhone6s-iOS16-N71移植说明.md" "$ROOT/" 2>/dev/null || true
chmod +x "$ROOT/iphone6s-ios16-src/build-ipsw.sh"

# --------------------------------------------------------------- validation
say "validate the user-space toolchain"
# shellcheck disable=SC1090
source "$ROOT/env.sh"
git --version
clang --version | head -1
make --version | head -1
python3 - <<'PY'
import sys
assert sys.version_info >= (3, 9), sys.version
print("python", sys.version.split()[0])
PY

cat > "$ROOT/work/hello.c" <<'EOF'
#include <stdio.h>
int main(void){ puts("toolchain-ok"); return 0; }
EOF
clang -O2 "$ROOT/work/hello.c" -o "$ROOT/work/hello"
[[ "$("$ROOT/work/hello")" == "toolchain-ok" ]] || die "compiled test binary did not run"

cd "$ROOT/iphone6s-ios16-src"
bash -n build-ipsw.sh
gcc -O2 patchsrc/mthax-n71.c -o "$ROOT/work/mthax-n71"
"$ROOT/work/mthax-n71" 2>&1 | head -2 || true

say "done"
echo "root:    $ROOT"
echo "env:     source $ROOT/env.sh"
echo "repo:    $ROOT/iphone6s-ios16-src"
echo "build:   cd $ROOT/iphone6s-ios16-src && DEVICE=6s N71_IBOOT_KBAG=<96 hex> ./build-ipsw.sh"
echo
echo "note: the build itself still needs your macOS password for hdiutil/sudo."
echo "      This deployment does not need it."

if [[ "${WITH_FIRMWARE:-0}" == "1" ]]; then
  say "download the three IPSWs (about 14 GB)"
  cd "$ROOT/iphone6s-ios16-src"
  curl -fL --retry 3 -C - -o iPhone_4.7_15.8.8_19H422_Restore.ipsw \
    https://updates.cdn-apple.com/2025FallFCS/fullrestores/122-77510/5D4563BF-445C-4D8D-AF56-0BAC336265F3/iPhone_4.7_15.8.8_19H422_Restore.ipsw
  curl -fL --retry 3 -C - -o iPhone_4.7_P3_16.1_20B82_Restore.ipsw \
    https://updates.cdn-apple.com/2022FallFCS/fullrestores/012-93302/55AD63F9-AC84-4990-8CD8-4025CE5454DE/iPhone_4.7_P3_16.1_20B82_Restore.ipsw
  curl -fL --retry 3 -C - -o iPad_64bit_TouchID_ASTC_16.1_20B82_Restore.ipsw \
    https://updates.cdn-apple.com/2022FallFCS/fullrestores/012-93170/0E98AA01-052C-470B-9A14-7D610C1A97C6/iPad_64bit_TouchID_ASTC_16.1_20B82_Restore.ipsw
  ls -lh *.ipsw
fi
