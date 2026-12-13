#!/usr/bin/env python3
"""Extract an IOKitPersonalities dict from a stock kernel's __PRELINK_INFO.

This is how patchsrc/mthax-n71.c got its profile: the iPhone 6s 15.8.8
kernelcache.release.n71 carries the only authoritative copy of the N71
touch configuration, and the iPad 16.1 target kernel has to be rewritten
to advertise it.

Usage:
    tools/gen_touch_profile.py kernel-n71.raw com.apple.driver.AppleMultitouchSPIN71

Output is a single-line <dict>...</dict> XML fragment suitable for embedding
in the mthax-n71 profile string.  ID/IDREF references are resolved in place so
the fragment is self-contained.
"""
import struct
import sys
import xml.etree.ElementTree as ET


def load_xml(path, section=b"__PRELINK_INFO"):
    data = open(path, "rb").read()
    ncmds = struct.unpack_from("<I", data, 16)[0]
    off, found = 32, None
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", data, off)
        if cmd == 0x19:
            name = data[off + 8:off + 24].rstrip(b"\0")
            if name == section:
                fileoff, filesize = struct.unpack_from("<QQ", data, off + 40)
                found = (fileoff, filesize)
        off += size
    if not found:
        raise SystemExit("no %s segment" % section.decode())
    return data[found[0]:found[0] + found[1]].split(b"\0", 1)[0].decode()


def converter(root):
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


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def emit(value, out):
    if isinstance(value, dict):
        out.append("<dict>")
        for key, val in value.items():
            out.append("<key>%s</key>" % esc(key))
            emit(val, out)
        out.append("</dict>")
    elif isinstance(value, list):
        out.append("<array>")
        for item in value:
            emit(item, out)
        out.append("</array>")
    elif isinstance(value, bool):
        out.append("<true/>" if value else "<false/>")
    elif isinstance(value, int):
        out.append('<integer size="64">0x%x</integer>' % value)
    elif isinstance(value, tuple) and value and value[0] == "data":
        out.append("<data>%s</data>" % value[1].strip())
    else:
        out.append("<string>%s</string>" % esc(str(value)))


def main(argv):
    if len(argv) != 3:
        raise SystemExit(__doc__.strip().splitlines()[0] + "\nusage: gen_touch_profile.py <kernel.raw> <bundle-id>")
    kernel, bundle = argv[1], argv[2]
    root = ET.fromstring(load_xml(kernel))
    conv = converter(root)
    kids = list(root)
    entries = None
    for i in range(0, len(kids) - 1, 2):
        if kids[i].text == "_PrelinkInfoDictionary":
            entries = conv(kids[i + 1])
    for entry in entries or []:
        if entry.get("CFBundleIdentifier") == bundle:
            out = []
            emit(entry.get("IOKitPersonalities", {}), out)
            print("".join(out))
            return 0
    raise SystemExit("bundle not found: " + bundle)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
