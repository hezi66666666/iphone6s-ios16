# iPhone 6s (N71) port on the iPhone SE 1 toolchain

This branch turns `pwnerblu/iphonese-ios16` into a two-device builder:

```bash
./build-ipsw.sh              # iPhone SE 1 (N69), unchanged behaviour
DEVICE=6s ./build-ipsw.sh    # iPhone 6s (N71, 4.7-inch)
```

The 6s path is a **bring-up scaffold**. It reuses the SE project's method and
all of its reviewed kernel machinery, but it has not been run on real hardware.
The N71 iBoot KBAG key for 19H422 is public and is baked into the 6s profile, so
the builder can emit a restorable IPSW without a device key export.

## Why the SE route transfers to the 6s

The SE project does not port iOS 16 to A9. It keeps the device's own 15.8.8
boot chain (iBSS/iBEC/iBoot/DeviceTree/restore ramdisk), builds the system
volume from an iPhone 8 16.x rootfs, and boots an **iPad 5 16.x kernel** whose
missing A9 device drivers are transplanted from the device's 15.8.8 kernel.
The 6s is the same SoC family and the same 15.8.8 build train, and its 15.8.8
kernel carries the same display/touch/charger/audio drivers, so the same
construction applies. It additionally carries four N71 baseband kexts that the
iPad kernel does not have; this branch does not port them.

## Verified against real firmware

Everything below was read out of the shipping IPSWs, not assumed.

| Fact | Value |
| --- | --- |
| 6s 15.8.8 kernel `kernelcache.release.n71` | 42,827,776 bytes raw, UUID `0a1a3423-7496-33f1-9b16-d72db760dcb3` |
| SE 15.8.8 kernel `kernelcache.release.iphone8b` | 42,237,952 bytes raw, same UUID `0a1a3423-…` |
| iPad 5 16.1 kernel `kernelcache.release.ipad6f` | 44,531,712 bytes raw, UUID `a1e9e19e-2dde-3ce9-82ee-82b0441be00b` |

Kexts present in the 6s 15.8.8 kernel (sizes match the SE copies exactly):

| Kext | Size | 6s | SE | iPad 16.1 |
| --- | --- | --- | --- | --- |
| `AppleChestnutDisplayPMU` | `0x7fb` | yes | yes | **absent** |
| `ApplePinotLCD` | `0x6ca` | yes | yes | **absent** |
| `AppleSN2400Charger` | `0x10c5` | yes | yes | **absent** |
| `AppleCS42L71Audio` | `0x2a3b` | yes | yes | **absent** |
| `AppleCS35L19Amp` | `0x940` | yes | yes | **absent** |
| `AppleD2255PMU` | `0x1de8` | yes | yes | `AppleD2365PMU` instead |

Device tree `DeviceTree.n71ap` contains `pmu,d2255`, `multi-touch,n71` and
`multi-touch,n71,2`, and no `pmu,d2365`. That lines up with two things the
pipeline does: `pmuhax` rewrites the iPad kernel's PMU match to `pmu,d2255`,
and the touch personality installed by `mthax-n71` matches `multi-touch,n71`.

The iPhone 8 16.1 rootfs itself contains only `D20`/`D201` camera and jetsam
configurations; no `N69`/`N71` assets. The device-specific `N71`/`N71m` camera
and jetsam files therefore come from the stock 6s 15.8.8 rootfs through the
`find -iregex '.*n71.*'` sweep, which is why that sweep must stay in place.
Checked in the 6s rootfs: `CMCapture.framework/N71` and `N71m` each contain
`AVCaptureSession.plist` + `CameraSetup.plist`, both
`com.apple.jetsamproperties.N71*.plist` exist, and the BCM4350 firmware is at
`/usr/share/firmware/wifi/C-4350__s-C5`.

The 6s touch metadata (two personalities, `C1F5B,1` / `C1F5B,2`, `fll-mval`
`0x17d3`, `touch-size-id` 2) was extracted from `AppleMultitouchSPIN71` in the
6s kernel with `tools/gen_touch_profile.py` and embedded in
`patchsrc/mthax-n71.c`.

## Pipeline mapping

| Stage | SE build | 6s build | State |
| --- | --- | --- | --- |
| `pmuhax` | iPad D2365 → d2255 | same | runs on real kernels; prints `IONameMatch: pmu,d2255` |
| `kextport` | SE donor | **6s donor** | ran on the real 6s kernel; placed all three kexts |
| `audioport` | SE donor | SE 15.8.8 donor or skipped | SE profile rejects the 6s donor by hash (verified); see below |
| touch | `mthax` | **`mthax-n71`** | ran on the real kernel; `multi-touch,n71` present after, `C1,J72` gone |
| `Kernel64Patcher`, `kerneldiff2`, `img4` | unchanged | unchanged | macOS-only steps |
| iBoot | n69/n69u, bundled keys | n71/n71m, public 19H422 keys | n71 and n71m decrypt + patch + wrap verified |
| SEP | iPad 6 `j72t/j72s` | same by default, `SEP_SOURCE=j71` optional | unverified on 6s |

### Why audio is treated specially

`patchsrc/audioport.py` ships ABI profiles generated from the SE 15.8.8 kernel
and refuses any other donor by SHA-256:

```
RuntimeError: Donor kernel does not match the profiled SE 15.8.8 kernel
```

The 6s and SE kernels contain the same audio kexts at identical sizes, but at
different load addresses, so the profile cannot simply be pointed at the 6s
kernel. The 6s build therefore has three modes:

* `AUDIO=auto` (default): use the SE 15.8.8 kernel as the donor if
  `iPhone_4.0_64bit_15.8.8_19H422_Restore.ipsw` is present, otherwise skip
  audio and warn.
* `AUDIO=on`: force the SE donor path.
* `AUDIO=off`: skip the audio transplant entirely.

The SE donor carries the same `AppleCS42L71Audio` / `AppleCS35L19Amp` driver
code from the same build; the engine rebinds it to the iPad target kernel. This
is the best available option until someone generates an N71-bound profile, and
it is unverified on 6s hardware.

## Prerequisites

* macOS 12 Monterey or newer (12 is sufficient: `hdiutil`, `asr`, `plutil` and the CLT `python3` 3.9 are all present), or a Hackintosh.
* ~50 GB free, `python3` (stdlib only for the builder's helpers).
* IPSWs in the repo directory:
  * `iPhone_4.7_15.8.8_19H422_Restore.ipsw` (6s stock base)
  * `iPhone_4.7_P3_16.x_*_Restore.ipsw` (iPhone 8 system donor)
  * `iPad_64bit_TouchID_ASTC_16.x_*_Restore.ipsw` (iPad 5 kernel/cryptex donor)
  * `iPhone_4.0_64bit_15.8.8_19H422_Restore.ipsw` only when `AUDIO=on`
* **N71 iBoot KBAG key.** The 19H422 key is public and already baked into the
  `DEVICE=6s` profile; no export is needed. Override it only for another build:

  ```bash
  export N71_IBOOT_KBAG=<96 hex chars>
  # N71M_IBOOT_KBAG is optional; without it the 6s Plus iBoot stays stock
  # and is not used by the 4.7-inch 6s target.
  ```

  `tools/patch-iboot.sh` runs the same decrypt -> `iBootpatch2 -R` -> IM4P
  wrap path on a single iBoot, which is useful for checking a key or a new
  build.

## Build

```bash
chmod +x build-ipsw.sh   # the patch ships mode 755; this is only a fallback
DEVICE=6s ./build-ipsw.sh
```

Optional switches:

```bash
AUDIO=off            # skip audio entirely (no SE IPSW needed)
AUDIO=on             # force audio via the SE 15.8.8 donor
SEP_SOURCE=j71       # use iPad 5 j71t/j71s SEP instead of j72
```

Output: `iPhone_4.7_64bit_16.x_<build>_Restore.ipsw`, restored with turdus
merula (https://sep.lol) like the SE image.

## Verification helpers

```bash
tools/verify_kernel_kexts.py kernel-n71.raw \
    --bundle com.apple.driver.AppleChestnutDisplayPMU \
    --bundle com.apple.driver.ApplePinotLCD \
    --bundle com.apple.driver.AppleSN2400Charger

tools/gen_touch_profile.py kernel-n71.raw \
    com.apple.driver.AppleMultitouchSPIN71
```

Both read `__PRELINK_INFO` directly, no macOS tooling needed.

Cross-version check: the iPad 16.6 kernel still carries
`AppleMultitouchSPIC1F15` and `AppleD2365PMU` and still lacks the three
display/charger kexts; `mthax-n71` applied cleanly to it as well, so the touch
stage is not tied to 16.1.

## Known risks

* No end-to-end hardware validation. The next failure point is the tether
  restore itself (iBoot patch, SEP handshake), not the kernel edits.
* Audio, if enabled, is SE donor code on 6s hardware routing.
* Baseband: the iPad 16.1 kernel carries `AppleBasebandN61`, which is what the
  SE build relies on. The 6s instead needs `AppleBasebandN71`,
  `AppleBasebandPCI`, `AppleBasebandPCIMAVControl` and
  `AppleBasebandPCIMAVPDP`; none of them exist in the iPad kernel and
  `kextport` only copies the three display/charger kexts. Cellular is therefore
  expected to be non-functional in this scaffold until the N71 baseband stack
  is ported separately.
* SEP: `j72` is inherited from the SE build as the proven option; `j71` is the
  A9-native alternative to try if `j72` fails.
* Touch needs external mtprops/firmware files, exactly as `mthax` already warns;
  the personality alone does not supply them.
* The usual caveats of this class of port apply: no passcode, no OTA, no
  iCloud-grade SEP services, DFU tether required for every boot.
