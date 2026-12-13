# Porting SevenUP to iPhone 6s (N71, A9) — engineering runbook

Status: **scaffold only**. `profiles/n71-20b82.json` makes the project able to
describe an N71 device, verify its inputs and audit the gaps. Every
device-changing command stays disabled until the blockers below are cleared, so
this profile cannot brick a phone by accident.

Read this before touching the source tree. It assumes you have already read the
D10 [README](../README.md), [KERNEL.md](KERNEL.md) and [INSTALL.md](INSTALL.md).

## 1. What is already verified

Facts below were checked on 2026-12-06 against `api.ipsw.me` and by reading each
IPSW `BuildManifest.plist` over HTTP range requests. They are not assumptions.

| Item | Result |
| --- | --- |
| iPhone 6s product type | `iPhone8,1`, CPID `0x8000`, SoC `s8000` (A9) |
| 6s board configs | `n71ap` (Samsung A9) and `n71map` (TSMC A9) — both in one IPSW |
| 6s last firmware | iOS 15.8.8 / `19H422`, still signed for restore at the time of writing |
| 6s bootstrap firmware | iOS 15.6 / `19G71`, `n71ap` identity present, `kernelcache.release.n71` |
| iOS 16.1 target donor | iPadOS 16.1 / `20B82` contains `j71sap` (iPad6,11, A9) |
| Target asset reuse | That iPad IPSW is the **same file** the D10 project already pins (`iPad_64bit_TouchID_ASTC_16.1_20B82_Restore.ipsw`, MD5 `88f84390…`) |
| iPad6,11 16.1 components | `kernelcache.release.ipad6f`, `DeviceTree.j71sap`, `Cryptex1,SystemOS`, `Cryptex1,AppOS` all present |

Practical consequence: the 5.4 GiB 16.1 iPad download is not duplicated. The A9
16.1 kernel, DeviceTree and rootfs all come out of a file the project already
uses; only the 6s 15.6/15.8.8 IPSWs are new downloads.

Reproduce the verification without downloading a full IPSW:

```sh
python3 tools/ipsw_manifest.py <ipsw-url> --device-class j71sap --list-components
python3 tools/ipsw_manifest.py <ipsw-url> --device-class n71map
```

The tool reads only the ZIP64 tail, central directory and `BuildManifest.plist`
over HTTP range requests and prints the manifest SHA256.

## 2. Why N71 is not a profile rename

D10 (iPhone 7) and N71 (iPhone 6s) differ in more than a model string.

| Subsystem | iPhone 7 / D10 (A10) | iPhone 6s / N71 (A9) | Porting impact |
| --- | --- | --- | --- |
| SoC | `t8010`, 2×Hurricane + 2×Zephyr | `s8000`, 2×Twister | Every kext ABI, class layout and relocation differs |
| GPU | PowerVR GT7600 Plus | PowerVR GT7600 | GPU kext + user-space driver pair must match A9 |
| Display | 1334×750, different PMU/backlight path | 1334×750, N71 panel timings, 3D Touch stack | SevenUP's `ChestnutDisplayPMU`/`CH2` stages do not transfer |
| Home button | Solid-state, Taptic Engine | Mechanical with 1st-gen Touch ID | SevenUP disables the button; 6s keeps a working mechanical button but loses 3D Touch |
| Battery/charger | SN2400 fuel gauge | Different gauge/charger topology | `BT1` battery transplant must be rebuilt, not retargeted |
| Baseband | MDM9645 / Intel XMM7360 variants | Qualcomm MDM9635M only | No iOS 16 firmware exists for MDM9635; cellular is a dead end |
| SEP | A10 SEP, 15.8.x | A9 SEP, 15.8.x | Same partial-SEP outcome, worse protocol gap |
| Bootrom | checkm8 | checkm8 | Same exploit path — this is the one thing that carries over |

`kernel-stages.json` is a chain of 28 SHA256 checkpoints produced from A10
bytes. None of those intermediate kernels exist on A9. The chain is not
"portable"; it is a worked example of the *method*.

## 3. Target architecture

The D10 model still applies, with different inputs:

```
iPhone6s 15.6 / 19G71 (bootstrap)     -> SSHRD-patched donor kernel + iBSS/iBEC/DTB
iPad6,11 16.1 / 20B82 (target)        -> A9 16.1 kernelcache, DeviceTree schema, rootfs, Cryptex
iPhone10,1 16.1 / 20B82 (donor)       -> iPhone-form resources for rootfs compatibility files
iPhone6s 15.8.8 / 19H422 (stock)      -> SEP IM4G, IM4M, stock hardware resources, APFS layout
live iPhone8,1                         -> ECID, AP ticket, N71AP/N71mAP DeviceTree choice
```

Role mapping is profile-driven:

```json
"roles": {"bootstrap": "iphone6s_bootstrap", "target": "ipad5_target", "donor": "iphone8_donor"}
```

`Project.role()` resolves these names; `Project.kernel_input()` keeps each
profile's intermediate kernels in a separate `work/kernel-inputs/<role>/`
directory so an A9 experiment can never reuse A10 bytes.

## 4. Work breakdown

Each item maps to code that exists today and must be forked, not edited in place,
because the D10 versions are hash-locked to shipped behaviour.

| # | Work item | D10 reference | What N71 needs |
| --- | --- | --- | --- |
| 1 | Base kernel patches | `kernel_base.py` | Same intent, new instruction offsets; derive from A9 kernel + A9 bootstrap diff |
| 2 | Display / backlight / PMU | `kernel_chestnut.py`, `kernel_ch2.py` | New panel timings, brightness table, N71 PMU node bindings |
| 3 | Power / charger / battery | `kernel_d2333.py`, `kernel_battery.py` | New gauge driver transplant; measure idle drain from zero |
| 4 | Generic kext transplant engine | `kernel_transplant.py` | Reusable as-is; the *inputs* and ABI plans are new |
| 5 | Audio codec / virtual MCA | `kernel_transplant.py` + `kernel_vmca.py` | A9 codec is CS35L26-class but the layout differs; new ABI JSON |
| 6 | AOP completion | `kernel_aop.py` | A9 AOP firmware differs; new slot map |
| 7 | Maggie (SEP request bridge) | `kernel_maggie.py` | New SEP command compatibility layer against 15.8.x SEPOS |
| 8 | AK1 / AK2 | `kernel_ak1.py`, `kernel_ak2.py` | Re-derive from A9 binaries |
| 9 | Microphone / codec switch | `kernel_microphone.py` | New ABI profiles (`microphone-abi`, `microphone-switch-abi`) |
| 10 | Panic renderer / MC2D | `kernel_panic.py`, `kernel_mc2.py` | Re-anchor to A9 symbols |
| 11 | UART / Homer | `kernel_uart*.py`, `kernel_homer_consumer.py` | New UART base and event consumer ABI |
| 12 | Home button records | `kernel_home_records.py` | N71 mechanical button semantics; likely simpler than D10 |
| 13 | Rootfs compatibility files | `profiles/rootfs-recipes.json` (667 files) | Recount from iPad6,11 + iPhone10,1 + 6s stock; expect a similar order of magnitude |
| 14 | DeviceTree | `profiles/stock-resources.json` | Hybrid DTB: 16.1 `j71sap` schema + N71 nodes |
| 15 | Bootstrap preset | `resources/sshrd/0x8010.shsh` | A9 `0x8000` AP ticket preset captured from the device |
| 16 | Install layout | `install.py` | Volume roles and APFS layout are 6s-specific; `hw.machine` check must accept `iPhone8,1` |

The scaffold already declares the ABI files that must exist before work item 2–10
can run (`required_abi_profiles` in the profile). `port-audit` prints them as
MISSING until they are produced.

## 5. Blockers, in order of severity

1. **ABI derivation (blocker).** Without A9 class layouts, no transplant stage can
   produce a bootable kernel. This is the bulk of the work.
2. **DeviceTree (blocker).** No Apple 16.x N71 DTB exists. A 15.8.8 DTB is too old
   for the 16.1 kernel's property expectations; a hybrid must be validated node by
   node, starting with `chosen`, `memory`, `arm-io`, display, PMU and PCIe.
3. **SEP (blocker, accepted limitation).** Only the 15.8.x A9 SEP can run. Expect
   no passcode, unreliable Touch ID unlock, no VPN local auth.
4. **Bootstrap ticket (blocker).** `0x8000.shsh` must come from the target device;
   it cannot be generated offline.
5. **Baseband (unsupported).** MDM9635M has no iOS 16 firmware. Treat the device as
   Wi-Fi-only and say so up front.
6. **Display/touch/camera/power (high).** Each is a subsystem port with its own
   acceptance test; expect weeks each.
7. **iPad UI on 4.7-inch panel (medium).** Device idiom, asset catalog and
   SpringBoard layout overrides.

## 6. Bring-up order (do not skip)

1. **Host-only:** `./run.sh --profile n71-20b82.json port-audit` → all inputs
   present, gaps understood.
2. **Bootstrap only:** build a 15.6 N71 SSHRD and reach a shell. This proves the
   checkm8 path, USB, and DTB/iBSS/iBEC pairing before any 16.1 byte is involved.
3. **Kernel handoff:** boot pwned iBoot with the 16.1 A9 kernelcache and the stock
   15.8.8 DTB, `rd=md0`, verbose. Success = kernel messages on screen or UART.
   Kernel panic is expected; capture the panic string.
4. **Hybrid DTB:** iterate until the kernel enumerates CPU, memory, PMU and PCIe.
5. **Ramdisk:** 16.1 SSHRD with N71 device tree. Mount `/mnt1` read-only, do not
   create volumes yet.
6. **Rootfs:** invert an iPad6,11 16.1 rootfs into a spare volume, install Cryptex,
   apply compatibility files. Boot with `rd=disk1s8`.
7. **SpringBoard:** fix idiom/scale, then enable AssistiveTouch as the fallback
   input path while 3D Touch and Touch ID are sorted out.
8. **Hardware matrix:** display, touch, audio, Wi-Fi/BT, camera stills, sensors,
   standby drain — record each as pass/fail per device, never per family.

Any step that fails must stop the run; SevenUP's failure rules apply unchanged
(no guessed Preboot hash, no mismatched build, no forced kernel hash bypass).

## 7. Acceptance criteria for a first public claim

- Reproducible from a fresh 15.8.8 restore on a second physical 6s, not the dev unit.
- Full verbose boot log archived, kernel hash chain locked, no manual patching.
- Documented per-unit results for: display, touch, Wi-Fi, BT, speaker, mic, camera
  preview, still capture, standby drain over 8 hours.
- Explicit statement that passcode, Touch ID unlock, VPN, cellular and camera video
  do not work.
- Recovery path verified: DFU restore back to 15.8.8 after a failed boot.

## 8. Effort estimate

| Phase | Optimistic | Realistic |
| --- | --- | --- |
| Inputs + ABI extraction tooling | 2 weeks | 4 weeks |
| Kernel bring-up to verbose boot | 3 weeks | 8 weeks |
| Ramdisk + rootfs to SpringBoard | 3 weeks | 10 weeks |
| Driver matrix to "usable spare phone" | 4 weeks | 12+ weeks |

Single experienced developer, full-time. The D10 project took its author from
November 2026 to a first boot with a same-SoC donor; N71 starts one generation
further away, on a device Apple never shipped iOS 16 for.

## 9. Honest recommendation

If the goal is "run iOS 16 on an old iPhone", buy a Global iPhone 7 and use the
D10 project as designed. If the goal is the research itself, N71 is a legitimate
but expensive target — and the first three months are ABI archaeology, not
flashing.

If the goal is "a nicer 6s", stay on 15.8.x with TrollStore/palera1n and skip this
entire document.
