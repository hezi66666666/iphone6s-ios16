#!/usr/bin/env python3
"""把 plusra1n base 补丁应用到 iPad 5 16.1 内核（ipad6f raw Mach-O）。

用法:
  apply_base_patches.py <in.raw> <out.raw> [--stage D,I]
  apply_base_patches.py <in.raw> --probe

地址来源: plusra1n/profiles/targets/n66ap-20B82/base-sites.json (参考 A10 iPad7,5
16.1 -> 目标 A9 iPad5 16.1 ipad6f 的 VA 映射) + kernel_base.py 的 old/new 字节。
"""
import struct
import sys

MAGIC_MACHO = bytes.fromhex('cffaedfe')
MAGIC_FAT = bytes.fromhex('cafebabe')

# 目标内核 = iPad5 16.1 ipad6f (xnu-8792.42.7 RELEASE_ARM64_S8000)
PATCHES = {
    'D': [
        (0xfffffff006c5a8a8, '200300b5', '19000014', 'AppleARMWatchdogTimer: 无 PMU 也继续走 watchdog/USB 路径'),
        (0xfffffff006c5c268, '40050034', '36000014', 'AppleARMWatchdogTimer: 跳过 PMU 未绑定时报错分支'),
        (0xfffffff0060ed1c0, '200100b4', '1f2003d5', 'AppleEmbeddedUSB: 无 PMU 直接 return 成功'),
    ],
    'I': [
        (0xfffffff005ba99b4, '54feff97', '000080d2', 'AppleFirmwareUpdateKext: 跳过 img4 校验 (= Kernel64Patcher -f)'),
    ],
}


def segments(data, base):
    assert data[base:base + 4] == MAGIC_MACHO, '不是 Mach-O'
    ncmds = struct.unpack_from('<I', data, base + 16)[0]
    off = base + 32
    segs = []
    for _ in range(ncmds):
        cmd, size = struct.unpack_from('<II', data, off)
        if cmd == 25:
            name = data[off + 8:off + 24].split(b'\0')[0].decode()
            va, vs, fo, fs = struct.unpack_from('<QQQQ', data, off + 24)
            segs.append(dict(name=name, addr=va, vmsize=vs, offset=fo, size=fs))
        off += size
    return segs


def va2off(segs, va):
    for s in segs:
        if s['addr'] <= va < s['addr'] + s['vmsize']:
            return s['offset'] + va - s['addr'], s['name']
    raise ValueError('VA %#x 不在任何段' % va)


def find_unique(data, base, pattern):
    hits = []
    start = 0
    while True:
        i = data.find(pattern, start)
        if i < 0:
            break
        hits.append(i)
        start = i + 1
    return hits


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    src = sys.argv[1]
    data = bytearray(open(src, 'rb').read())
    base = struct.unpack_from('>I', data, 16)[0] if data[:4] == MAGIC_FAT else 0
    segs = segments(data, base)

    if sys.argv[2] == '--probe':
        print('Mach-O base=%#x，%d 段: %s' % (base, len(segs), ', '.join(
            '%s@%#x' % (s['name'], s['addr']) for s in segs)))
        for st, items in PATCHES.items():
            for va, old, new, why in items:
                try:
                    off, seg = va2off(segs, va)
                except ValueError as e:
                    print('[%s] %#x -> %s' % (st, va, e))
                    continue
                cur = bytes(data[off:off + len(old) // 2]).hex()
                print('[%s] %#x (文件 %#x, %s): 现字节 %s | 期望 %s | %s' % (
                    st, va, off, seg, cur, old, 'OK' if cur == old else '不匹配'))
        return

    dst = sys.argv[2]
    stages = sys.argv[4].split(',') if len(sys.argv) > 4 and sys.argv[3] == '--stage' else list(PATCHES)
    print('Mach-O base=%#x，%d 段' % (base, len(segs)))
    applied = 0
    for st in stages:
        for va, old, new, why in PATCHES[st]:
            pat = bytes.fromhex(old)
            newb = bytes.fromhex(new)
            try:
                off, seg = va2off(segs, va)
                ok = bytes(data[off:off + len(pat)]) == pat
            except ValueError:
                off, seg, ok = None, None, False
            if not ok:
                hits = find_unique(data, base, pat)
                if len(hits) == 1:
                    off = hits[0]
                    print('  注意: %#x 漂移，按字节唯一定位到文件偏移 %#x' % (va, off))
                else:
                    raise SystemExit('错误: %#x 处字节不符，且全文匹配 %d 次，需人工核对' % (va, len(hits)))
            data[off:off + len(pat)] = newb
            print('[%s] 文件 %#x (%s): %s -> %s  # %s' % (st, off, seg or '?', old, new, why))
            applied += 1
    with open(dst, 'wb') as f:
        f.write(data)
    print('完成：%d 处补丁 -> %s' % (applied, dst))


if __name__ == '__main__':
    main()
