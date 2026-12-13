#!/usr/bin/env python3
"""混合 DeviceTree 构建：15.8.8（本机）骨架 + 16.x iPad 属性嫁接。

移植自 yigitzra1n v3.0 scripts/04_build_dtree.py 的 build_dtree()。
用法:
  build_hybrid_dt.py --dt15 work/dt15.raw --dt16 work/dt16.raw \
      --out work/DT.n71ap.im4p --board n71ap [--ramdisk]
"""
import argparse
import struct
from pathlib import Path

import pyimg4


class Node:
    def __init__(self):
        self.props = {}
        self.children = []

    @property
    def name(self):
        return self.props.get("name", (b"", 0))[0].split(b"\x00", 1)[0].decode("latin1", "replace")


def parse(data, off=0):
    n_props, n_children = struct.unpack_from("<II", data, off)
    off += 8
    node = Node()
    for _ in range(n_props):
        name = data[off:off + 32].split(b"\x00", 1)[0].decode("latin1", "replace")
        lf = struct.unpack_from("<I", data, off + 32)[0]
        length = lf & 0x7FFFFFFF
        off += 36
        node.props[name] = (data[off:off + length], lf & 0x80000000)
        off = (off + length + 3) & ~3
    for _ in range(n_children):
        child, off = parse(data, off)
        node.children.append(child)
    return node, off


def dump(node):
    out = bytearray(struct.pack("<II", len(node.props), len(node.children)))
    for name, (val, flags) in node.props.items():
        nb = name.encode("latin1")[:31]
        out += nb + b"\x00" * (32 - len(nb))
        out += struct.pack("<I", len(val) | flags)
        out += val + b"\x00" * ((4 - (len(val) & 3)) & 3)
    for c in node.children:
        out += dump(c)
    return bytes(out)


def pathmap(node, prefix="", out=None):
    if out is None:
        out = {}
    cur = "%s/%s" % (prefix, node.name) if prefix else "/" + node.name
    out[cur] = node
    for c in node.children:
        pathmap(c, cur, out)
    return out


def u32(v):
    return struct.pack("<I", v)


def chrp(sig, blocks16, name):
    hdr = bytearray(16)
    hdr[0] = sig
    struct.pack_into("<H", hdr, 2, blocks16)
    hdr[4:4 + len(name)] = name[:12]
    s = hdr[0] + sum(hdr[2:16])
    while s > 0xFF:
        s = (s >> 8) + (s & 0xFF)
    hdr[1] = s
    return bytes(hdr)


def nvram_blob(size=0x2000):
    buf = bytearray(size)
    buf[0:16] = chrp(0x5A, 2, b"nvram")
    struct.pack_into("<I", buf, 20, 1)
    buf[0x20:0x30] = chrp(0x70, 0x80, b"common")
    off = 0x20 + (0x80 << 4)
    buf[off:off + 16] = chrp(0x70, (size - off) >> 4, b"system")
    s1, s2 = 1, 0
    for b in buf[0x14:size]:
        s1 = (s1 + b) % 65521
        s2 = (s2 + s1) % 65521
    struct.pack_into("<I", buf, 0x10, ((s2 << 16) | s1) & 0xFFFFFFFF)
    return bytes(buf)


def build_dt(raw15, raw16, board="n71ap", ramdisk=False):
    root15, end15 = parse(raw15)
    assert end15 == len(raw15) and dump(root15) == raw15, "15.8.8 DT round-trip failed"
    root16, _ = parse(raw16)
    m15, m16 = pathmap(root15), pathmap(root16)

    pmu_path = "/device-tree/arm-io/i2c0/pmu"
    skip = {pmu_path, "/device-tree/arm-io/spi1/audio-codec", "/device-tree/arm-io/uart1"}

    for path, n15 in m15.items():
        if path not in m16 or path in skip:
            continue
        for k, v in m16[path].props.items():
            if k in n15.props or k.startswith("function-"):
                continue
            if path == "/device-tree/defaults" and k == "sep-size":
                continue
            if path == "/device-tree" and k == "target-sub-type":
                n15.props[k] = (b"N71AP\x00" if board == "n71ap" else b"N71mAP\x00", v[1])
            else:
                n15.props[k] = v

    root15.props["target-type"] = (b"J71s\x00" if board == "n71ap" else b"J71t\x00", 0)

    if "/device-tree/arm-io/apcie/pci-bridge2" in m15:
        m15["/device-tree/arm-io/apcie/pci-bridge2"].props["compatible"] = (b"apcie-bridge\x00", 0)

    if "/device-tree/baseband" in m15 and "/device-tree/arm-io/gpio" in m15:
        bb = m15["/device-tree/baseband"]
        gpio_ph = m15["/device-tree/arm-io/gpio"].props["AAPL,phandle"][0][:4]
        if "interrupt-parent" in bb.props and len(bb.props["interrupt-parent"][0]) == 8:
            bb.props["interrupt-parent"] = (gpio_ph, bb.props["interrupt-parent"][1])
        if "interrupts" in bb.props and len(bb.props["interrupts"][0]) == 12:
            bb.props["interrupts"] = (bb.props["interrupts"][0][:8], bb.props["interrupts"][1])

    m15["/device-tree/arm-io/disp0"].props["display-timing-info"] = (
        struct.pack("<8I", 750, 16, 16, 16, 1334, 16, 4, 16), 0)
    mipi = m15["/device-tree/arm-io/mipi-dsim"]
    mipi.props["compatible"] = (b"mipi-dsim-1,disabled\x00", mipi.props["compatible"][1])

    pmu = m15[pmu_path]
    pmu.props["compatible"] = (b"pmu,d2255\x00", pmu.props["compatible"][1])

    m15["/device-tree/arm-io/usb-complex"].props["no-pmu"] = (u32(1), 0)
    if "/device-tree/arm-io/wdt" in m15:
        m15["/device-tree/arm-io/wdt"].props["no-pmu"] = (u32(1), 0)

    ud = m15["/device-tree/arm-io/usb-complex/usb-device"]
    ud.props.pop("function-usb_500_100", None)
    ud.props.pop("function-dock_parent", None)
    ud.props["disable-charger-detect"] = (u32(1), 0)
    ud.props["ncm-interrupt-ep-disabled"] = (u32(1), 0)

    if "/device-tree/arm-io/i2c1/tristar" in m15 and "/device-tree/charger" in m15:
        ph = m15["/device-tree/charger"].props["AAPL,phandle"][0][:4]
        m15["/device-tree/arm-io/i2c1/tristar"].props["function-power_supply_change"] = (
            ph + b"Iump\x00\x00\x00\x00", 0)

    if "/device-tree/charger" in m15:
        chg = m15["/device-tree/charger"]
        chg.props["num-docks"] = (u32(0), 0)
        for p in ("function-dock_parent", "function-set_charger", "function-tristar_current"):
            chg.props.pop(p, None)

    dead = set()
    for dp in ("/device-tree/arm-io/i2c0/display-pmu", "/device-tree/arm-io/i2c1/tigris",
               "/device-tree/arm-io/i2c1/charger", "/device-tree/sacm", "/device-tree/dock",
               "/device-tree/arm-io/aop/iop-aop-nub/spherecontrol"):
        if dp in m15 and "AAPL,phandle" in m15[dp].props:
            dead.add(struct.unpack_from("<I", m15[dp].props["AAPL,phandle"][0])[0])
    for p, node in m15.items():
        if p == "/device-tree/arm-io/mipi-dsim/lcd":
            continue
        for k in list(node.props):
            if k.startswith("function-") and len(node.props[k][0]) >= 4:
                if struct.unpack_from("<I", node.props[k][0])[0] in dead:
                    node.props.pop(k)

    if "/device-tree/arm-io/spi3/mesa" in m15:
        m = m15["/device-tree/arm-io/spi3/mesa"]
        m.props.pop("function-mesa_pwr", None)
        m.props.pop("function-mesa_pwr1v8", None)

    if "/device-tree/arm-io/spi1/audio-codec" in m15:
        a = m15["/device-tree/arm-io/spi1/audio-codec"]
        a.props.pop("function-mbus_dock_parent", None)
        a.props.pop("function-digitalldo_pulldown", None)

    mt = m15["/device-tree/arm-io/spi2/multi-touch"]
    mt.props["compatible"] = (b"multi-touch,n71,2\x00multi-touch,j72\x00", mt.props["compatible"][1])
    mt.props["Placement"] = (u32(1), 0)

    chosen = m15["/device-tree/chosen"]
    chosen.props["nvram-bank-size"] = (u32(0x2000), 0)
    chosen.props["nvram-bank-count"] = (u32(2), 0)
    chosen.props["nvram-current-bank"] = (u32(0), 0)
    chosen.props["nvram-proxy-data"] = (nvram_blob(0x2000), 0)
    flag = 1 if ramdisk else 0
    chosen.props["sepfw-load-at-boot"] = (u32(flag), 0)
    chosen.props["protected-data-access"] = (u32(flag), 0)

    if "/device-tree/arm-io/sep" in m15 and not ramdisk:
        m15["/device-tree/arm-io/sep"].props.pop("sepfw-loaded", None)

    if "/device-tree/product" in m15:
        prod = m15["/device-tree/product"]
        prod.props.pop("boot-ios-diagnostics", None)
        for k in ("car-integration", "hearingaid-audio-equalization", "location-reminders",
                  "low-power-wallet-mode", "ui-reachability", "watch-companion"):
            prod.props.pop(k, None)

    if "/device-tree/defaults" in m15:
        if ramdisk:
            m15["/device-tree/defaults"].props.pop("no-effaceable-storage", None)
        else:
            m15["/device-tree/defaults"].props["no-effaceable-storage"] = (u32(1), 0)

    return dump(root15)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dt15", required=True)
    ap.add_argument("--dt16", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--board", choices=["n71map", "n71ap"], default="n71ap")
    ap.add_argument("--ramdisk", action="store_true")
    a = ap.parse_args()

    raw15 = Path(a.dt15).read_bytes()
    raw16 = Path(a.dt16).read_bytes()
    out_raw = build_dt(raw15, raw16, board=a.board, ramdisk=a.ramdisk)
    _, end = parse(out_raw)
    assert end == len(out_raw), "trailing bytes in output DT"

    im = pyimg4.IM4P(fourcc="dtre", payload=out_raw)
    im.payload.compress(pyimg4.Compression.LZFSE)
    data = im.output()
    Path(a.out).write_bytes(data)

    chk = pyimg4.IM4P(data)
    chk.payload.decompress()
    assert bytes(chk.payload.data) == out_raw, "LZFSE round-trip failed"
    print("OK %s  raw=%d  im4p=%d" % (a.out, len(out_raw), len(data)))


if __name__ == "__main__":
    main()
