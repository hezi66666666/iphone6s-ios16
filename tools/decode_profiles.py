#!/usr/bin/env python3
"""Reconstruct the gzip audio-profile blobs from their .b64 text mirrors.

GitHub's contents API is text-oriented; the binary .json.gz profiles are kept
as base64 text in the repository and expanded here before a build needs them.
"""

from pathlib import Path
import base64

ROOT = Path(__file__).resolve().parent.parent
for src in sorted((ROOT / "patchsrc").glob("*.json.gz.b64")):
    dst = src.with_suffix("")
    if dst.exists():
        continue
    dst.write_bytes(base64.b64decode(src.read_text(encoding="ascii").strip()))
    print(f"decoded {src.name} -> {dst.name}")
