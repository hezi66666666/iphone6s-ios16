#!/bin/bash
# Patch a stock (encrypted) or already-decrypted iBoot IM4P/raw image.
#
# Usage:
#   tools/patch-iboot.sh <input> <output.im4p> [kbag]
#   IBOOT_KBAG=<96 hex> tools/patch-iboot.sh <input> <output.im4p>
#   tools/patch-iboot.sh --decrypted <raw-iBoot> <output.im4p>
#
# <input> may be an IM4P (e.g. iBoot.n71.RELEASE.im4p) or a raw decrypted
# iBoot when --decrypted is used. The output is always an IM4P with type ibot.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$SCRIPT_DIR"

usage() {
    sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
    exit 2
}

DECRYPTED=0
if [[ "${1:-}" == "--decrypted" ]]; then
    DECRYPTED=1
    shift
fi
[[ $# -ge 2 && $# -le 3 ]] || usage

INPUT="$1"
OUTPUT="$2"
KEY="${3:-${IBOOT_KBAG:-}}"

[[ -f "$INPUT" ]] || { echo "input not found: $INPUT" >&2; exit 1; }
[[ -x bin/img4 && -x bin/iBootpatch2 ]] || {
    echo "missing bin/img4 or bin/iBootpatch2; run setup_tools/build once first" >&2
    exit 1
}
if [[ "$DECRYPTED" == "0" && -z "$KEY" ]]; then
    echo "no KBAG supplied. Use IBOOT_KBAG=<96 hex> or --decrypted <raw-iBoot>." >&2
    exit 1
fi
if [[ -n "$KEY" && ! "$KEY" =~ ^[0-9a-fA-F]{96}$ ]]; then
    echo "KBAG must be exactly 96 hex characters (48 bytes: IV + key)." >&2
    exit 1
fi

TMP="$(mktemp -d "${TMPDIR:-/tmp}/ibootpatch.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
DEC="$TMP/iBoot.dec"
PATCHED="$TMP/iBoot.patch"

if [[ "$DECRYPTED" == "1" ]]; then
    cp "$INPUT" "$DEC"
else
    echo "decrypting $INPUT"
    bin/img4 -i "$INPUT" -o "$DEC" -k "$KEY"
fi

# img4 exits 0 even when it only strips the IM4P wrapper, so verify that the
# result is really plaintext before handing it to iBootpatch2.
if ! LC_ALL=C grep -aq 'iBoot-' "$DEC"; then
    echo "decryption produced no iBoot version string; wrong KBAG or still encrypted" >&2
    exit 1
fi

echo "applying iBootpatch2 -R"
bin/iBootpatch2 -R -i "$DEC" -o "$PATCHED"

if ! LC_ALL=C grep -aq 'iBoot-' "$PATCHED"; then
    echo "patched output lost the iBoot version string" >&2
    exit 1
fi

echo "wrapping as IM4P type ibot"
bin/img4 -i "$PATCHED" -o "$OUTPUT" -A -T ibot

# Verify the wrapped payload is byte-identical to the patched raw image.
python3 - "$OUTPUT" "$PATCHED" <<'PY'
import sys
from pathlib import Path
im4p = Path(sys.argv[1]).read_bytes()
raw = Path(sys.argv[2]).read_bytes()
i = im4p.find(b"\x04\x83")
if i < 0 or len(im4p) < i + 5:
    raise SystemExit("output is not an IM4P with a long-form OCTET STRING")
n = int.from_bytes(im4p[i + 2:i + 5], "big")
payload = im4p[i + 5:i + 5 + n]
if payload != raw:
    raise SystemExit("wrapped payload does not match patched iBoot")
print(f"ok: {sys.argv[1]} ({len(im4p)} bytes, payload {len(payload)} bytes)")
PY
