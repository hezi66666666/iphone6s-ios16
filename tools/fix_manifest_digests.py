#!/usr/bin/env python3
"""Recompute BuildManifest component digests from the actual IPSW payload.

Why this exists
---------------
The finish-build.sh assembles a custom IPSW by replacing components in a stock
15.8.8 staging tree, but it never refreshes BuildManifest.plist.  turdus in
tethered mode skips check_firmware_components(), so the stale digests are sent
to TSS anyway; the resulting ticket does not describe the files the device is
asked to boot.  This tool fixes the manifest, using the same digest semantics
that Apple uses:

  * most components: SHA1 over the whole file
  * RestoreKernelCache: SHA1 of the IM4P re-wrapped with tag "rkrn"
  * RestoreSEP:        SHA1 of the IM4P re-wrapped with tag "rsep"
  * RestoreDeviceTree: SHA1 of the IM4P re-wrapped with tag "rdtr"
  * RestoreLogo:       SHA1 of the IM4P re-wrapped with tag "rlgo"

It never edits the input IPSW; it writes a new BuildManifest.plist which the
caller can install with `zip -d` + `zip -0`.
"""

import argparse
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import zipfile


TAG_KEYS = {
    "RestoreKernelCache": "rkrn",
    "RestoreSEP": "rsep",
    "RestoreDeviceTree": "rdtr",
    "RestoreLogo": "rlgo",
}


def sha1_stream(zf, name):
    h = hashlib.sha1()
    with zf.open(name) as f:
        while True:
            chunk = f.read(8 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def extract(zf, name, dest):
    with zf.open(name) as f, open(dest, "wb") as o:
        shutil.copyfileobj(f, o, 8 << 20)


def tag_sha1(zf, name, tag, img4, workdir):
    src = os.path.join(workdir, "in.im4p")
    out = os.path.join(workdir, "out.im4p")
    extract(zf, name, src)
    subprocess.run(
        [img4, "-i", src, "-o", out, "-T", tag],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    h = hashlib.sha1()
    with open(out, "rb") as f:
        while True:
            chunk = f.read(8 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ipsw", required=True)
    ap.add_argument("--manifest-out", required=True)
    ap.add_argument("--img4", default="./bin/img4")
    ap.add_argument("--report", default="")
    args = ap.parse_args()

    zf = zipfile.ZipFile(args.ipsw)
    bm = plistlib.loads(zf.read("BuildManifest.plist"))
    names = set(zf.namelist())

    # Build a work list of every distinct (key, path) with a 20-byte SHA1 digest.
    entries = {}
    for bi in bm.get("BuildIdentities", []):
        for key, entry in bi.get("Manifest", {}).items():
            if not isinstance(entry, dict):
                continue
            digest = entry.get("Digest")
            path = entry.get("Info", {}).get("Path")
            if not isinstance(digest, (bytes, bytearray)) or len(digest) != 20:
                continue
            if not path or path not in names:
                continue
            entries.setdefault((key, path), set()).add(digest.hex())

    changes = []
    errors = []
    workdir = tempfile.mkdtemp(prefix="manifest-digest-")
    try:
        for (key, path), old_digests in sorted(entries.items()):
            tag = TAG_KEYS.get(key)
            if tag:
                expected = tag_sha1(zf, path, tag, args.img4, workdir)
            else:
                expected = sha1_stream(zf, path)

            if old_digests == {expected}:
                continue

            # Only replace stale values, and only where the manifest actually
            # names this exact path.
            for bi in bm.get("BuildIdentities", []):
                entry = bi.get("Manifest", {}).get(key)
                if not isinstance(entry, dict):
                    continue
                if entry.get("Info", {}).get("Path") != path:
                    continue
                digest = entry.get("Digest")
                if not isinstance(digest, (bytes, bytearray)) or len(digest) != 20:
                    continue
                if digest.hex() == expected:
                    continue
                changes.append(
                    {
                        "key": key,
                        "path": path,
                        "old": digest.hex(),
                        "new": expected,
                        "tag": tag or "plain",
                    }
                )
                entry["Digest"] = bytes.fromhex(expected)

        with open(args.manifest_out, "wb") as f:
            plistlib.dump(bm, f, fmt=plistlib.FMT_BINARY, sort_keys=False)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    print(json.dumps({"changes": changes, "errors": errors}, indent=2))
    if args.report:
        with open(args.report, "w") as f:
            json.dump({"changes": changes, "errors": errors}, f, indent=2)
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
