# iPhone 6s (N71AP) — iOS 16.7.16 tethered boot runbook

This document records the **validated** tethered boot path for one iPhone 6s.
It is separate from the SE-derived IPSW builder in this repository: the builder
is a bring-up scaffold, while the chain below is the one that actually reached
SpringBoard on hardware.

## Device profile

| Item | Value |
| --- | --- |
| Model | `iPhone8,1` (iPhone 6s, 4.7-inch) |
| Board | `N71AP` |
| SoC | Apple A9 (Samsung) |
| CPID | `0x8000` |
| BDID | `0x04` |
| Installed OS | iOS 16.7.16 (`20H392`) |
| Bootrom | checkm8, tethered |
| SEP | 15.8.8 `n71` firmware (no signed 16.x SEP for this board) |
| Passcode | none |
| Activation | activated before the experiment |
| Unique IDs | **ECID / UDID / serial intentionally omitted** |

The exact ECID, UDID and serial number are device-unique and are not published.
Commands below use `<ECID>` and `<PTEBLOCK>` placeholders; generate them for
your own phone.

## What is required

- A macOS host with a working USB connection (macOS 12 Monterey was used).
- A yigitzra1n 3.0.2 tree with the `pongo_boot.py` fixes.
- The device's own 15.8.8 `n71` boot chain and its pteblock file.
- A hybrid iOS 16.7.16 system image built from:
  - iPad6,11 iOS 16.7.16 for the iPad kernel;
  - iPhone 8 (4.7-inch) iOS 16.7.16 for the system volume;
  - the 6s 15.8.8 rootfs for N71 device resources.
- The 6s must be **activated and free of Activation Lock**. This process is not
  an activation bypass and cannot remove Find My / Activation Lock.

## Step 1 — Enter DFU

1. Connect the phone directly to the Mac (no hub), then power it off.
2. Hold **Power** for 3 seconds.
3. Keep holding Power, add **Home** and hold both for 10 seconds.
4. Release **Power**, keep holding **Home** for 5 seconds.
5. Confirm DFU mode. The device should enumerate with USB PID `0x1227`; the
   screen stays black.

If the phone boots to the Apple logo or the recovery screen, start over.

## Step 2 — Pwn the bootrom and enter PongoOS

From the yigitzra1n tree:

```bash
cd <YIGITZRA1N_DIR>/build/engine

DYLD_LIBRARY_PATH=../../tools/host_bin/macos-universal \
  ./bin/engine_helper -T -X -P <PTEBLOCK>
```

`<PTEBLOCK>` is the device-specific pteblock, for example a file named after
your ECID and `iPhone8,1-15.8.8-restore-pteblock2.bin`. Do not reuse another
phone's pteblock.

Success is indicated by the USB PID changing from `0x1227` (DFU) to `0x4141`
(PongoOS). The phone still shows a black screen.

If `engine_helper` reports `pipe stalled` or `rv=9`, disconnect, re-enter DFU,
and retry once or twice. This was observed intermittently and was not fatal.

## Step 3 — Boot the hybrid kernel

From the yigitzra1n root:

```bash
cd <YIGITZRA1N_DIR>

YIGITZRA1N_USE_IRECOVERY=0 \
YIGITZRA1N_IPSW_DIR="$PWD/build/hybrid_ipsw" \
  .venv/bin/python scripts/pongo_boot.py \
    --already-pongo --post-sep --force --verbose \
    --ecid <ECID> \
    --boot-args "rd=disk0s1s1 wdt=-1 wlan.dk=0 v3.internal=1 wlan.factory=1 skipFWValidation=1 -v"
```

Notes:

- `--already-pongo` is required because Step 2 already entered PongoOS.
- Do not add `--ramdisk` for a normal boot; that is only for the SSH ramdisk
  maintenance path.
- `rd=disk0s1s1` points the kernel at the installed system volume.
- `wdt=-1` disables the watchdog; `skipFWValidation=1` is required for the
  mixed SEP/kernel combination.
- The first boot can take several minutes. Keep the cable connected.

## Step 4 — Verify

The device should reach the iOS 16.7.16 lock screen and SpringBoard should run.
The Wi-Fi network name may show the yigitzra1n ramdisk SSID during maintenance
boots; that is not the normal system state.

Useful checks from the host:

```bash
# DFU / recovery / normal-mode USB product IDs
system_profiler SPUSBDataType | grep -A 8 -i "Apple Mobile Device"
```

Normal boot ends at USB PID `0x12a8`. If the phone stays in recovery mode,
repeat Steps 1–3; do not erase or update the device.

## Every reboot

This is a **tethered** boot. After power-off, battery drain, panic or reboot,
the phone cannot start iOS by itself. Repeat Steps 1–3 from the Mac. For daily
use, prefer locking the screen over shutting down.

## Known limitations

- SEP remains 15.8.8. Touch ID, Apple Pay, passcode-protected Data and other
  SEP-backed services are not expected to work reliably.
- Do not use OTA updates, Erase All Content and Settings, DFU restore, or
  Finder restore. They will destroy the hybrid layout and may trigger
  Activation Lock.
- Cellular data works in this build, but phone calls do not.
- Audio playback works, but the microphone does not.
- This is a research proof of concept, not a daily driver. Keep a backup and do
  not use it on a device you depend on.

## Relationship to this repository

The `iphone6s-ios16` builder in this repository is a source-level 6s port of
the iPhone SE 1 iOS 16 builder. Its kernel stages are verified against real
firmware, but its full restore has not been validated on hardware. The runbook
above uses a different chain (yigitzra1n + a hybrid system image) and is the
path that was actually tested on an N71AP phone.

The 6s Plus (`N66mAP`, TSMC A9) is a separate board and is not covered by this
runbook. Do not apply N71 boot files to an N66mAP device.
