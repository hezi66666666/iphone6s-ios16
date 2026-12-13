#!/usr/bin/env python3
"""List kexts inside a raw (decompressed) XNU kernelcache and hash their code.

Used to answer the porting question: does a given stock kernel actually carry
the drivers a transplant needs?  Feed it the Mach-O you get after
`img4 -i kernelcache.release.XXX -o kernel.raw` (or pyimg4's decompressed
payload).  It parses __PRELINK_INFO, so no macOS-only tooling is required.

Examples:
    tools/verify_kernel_kexts.py kernel-n71.raw \
        --bundle AppleChestnutDisplayPMU --bundle ApplePinotLCD \
        --bundle AppleSN2400Charger --bundle AppleCS42L71Audio

    tools/verify_kernel_kexts.py kernel-n71.raw --grep MultitouchSPI
"""
import argparse
import hashlib
import struct
import sys
import xml.etree.ElementTree as ET


def _load_plist_root(path):
    data = open(path, "rb").read()
    if data[:4] not in (b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe"):
        raise SystemExit("expected a thin little-endian Mach-O kernel")
    ncmds = struct.unpack_from("<I", data, 16)[0]
    off, section = 32, None
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", data, off)
        if cmd == 0x19:  # LC_SEGMENT_64
            name = data[off + 8:off + 24].rstrip(b"\0")
            fileoff, filesize = struct.unpack_from("<QQ", data, off + 40)
            if name == b"__PRELINK_INFO":
                section = (fileoff, filesize)
        off += size
    if not section:
        raise SystemExit("no __PRELINK_INFO segment")
    xml = data[section[0]:section[0] + section[1]].split(b"\0", 1)[0]
    return data, ET.fromstring(xml.decode("utf-8", "replace"))


def _converter(root):
    ids = {}
    for elem in root.iter():
        if elem.get("ID"):
            ids[elem.get("ID")] = elem

    def deref(elem):
        ref = elem.get("IDREF") if elem is not None else None
        return ids.get(ref) if ref else elem

    def conv(elem):
        elem = deref(elem)
        if elem is None:
            return None
        tag = elem.tag
        if tag == "dict":
            kids = list(elem)
            out = {}
            for i in range(0, len(kids) - 1, 2):
                out[kids[i].text] = conv(kids[i + 1])
            return out
        if tag == "array":
            return [conv(c) for c in elem]
        if tag in ("string", "key"):
            return elem.text or ""
        if tag == "integer":
            text = elem.text or "0"
            return int(text, 16) if text.lower().startswith("0x") else int(text)
        if tag == "true":
            return True
        if tag == "false":
            return False
        if tag == "data":
            return ("data", elem.text or "")
        return None

    return conv


def prelink_entries(path):
    _, root = _load_plist_root(path)
    conv = _converter(root)
    kids = list(root)
    for i in range(0, len(kids) - 1, 2):
        if kids[i].text == "_PrelinkInfoDictionary":
            return conv(kids[i + 1])
    raise SystemExit("no _PrelinkInfoDictionary")


def text_range(path):
    data = open(path, "rb").read()
    ncmds = struct.unpack_from("<I", data, 16)[0]
    off = 32
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", data, off)
        if cmd == 0x19:
            name = data[off + 8:off + 24].rstrip(b"\0")
            if name == b"__TEXT":
                vmaddr, _, fileoff, _ = struct.unpack_from("<QQQQ", data, off + 24)
                return data, vmaddr, fileoff
        off += size
    raise SystemExit("no __TEXT segment")


def kext_code(path, entry):
    data, vmaddr, fileoff = text_range(path)
    start = entry["_PrelinkExecutableLoadAddr"]
    size = entry["_PrelinkExecutableSize"]
    offset = fileoff + (start - vmaddr)
    return data[offset:offset + size]


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("kernel")
    ap.add_argument("--bundle", action="append", default=[],
                    help="exact CFBundleIdentifier to report (repeatable)")
    ap.add_argument("--grep", default=None,
                    help="substring filter on CFBundleIdentifier")
    args = ap.parse_args(argv[1:])

    entries = prelink_entries(args.kernel)
    wanted = set(args.bundle)
    found = 0
    for entry in entries:
        bid = entry.get("CFBundleIdentifier", "")
        if wanted and bid not in wanted:
            continue
        if args.grep and args.grep.lower() not in bid.lower():
            continue
        found += 1
        if "_PrelinkExecutableLoadAddr" in entry:
            code = kext_code(args.kernel, entry)
            digest = hashlib.sha256(code).hexdigest()[:16]
        else:
            digest = "(metadata only)"
        print("%-46s load=0x%x size=0x%x sha256=%s" % (
            bid,
            entry.get("_PrelinkExecutableLoadAddr", 0),
            entry.get("_PrelinkExecutableSize", 0),
            digest,
        ))
    missing = wanted - {e.get("CFBundleIdentifier", "") for e in entries}
    for bid in sorted(missing):
        print("%-46s MISSING" % bid)
        found += 1
    if not found:
        print("no matching kext found", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
