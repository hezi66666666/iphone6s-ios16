# iphone6s-ios16

iPhone 6s (N71/N71m) iOS 16 builder, forked from
[pwnerblu/iphonese-ios16](https://github.com/pwnerblu/iphonese-ios16).

> **Source-only repository.** Apple IPSWs, restore images, build products,
> SHSH tickets, activation records and other device-bound material are not
> included. Download the IPSWs from Apple's CDN yourself.

iOS 16, on a 4-inch iPhone!

And no, this is not for iPhone 5S.

This creates a custom iOS 16 restore IPSW for iPhone SE 1st generation for tether upgrading unofficially.
The iPhone 6s (N71AP) target has been validated on hardware with the yigitzra1n
path; it is tethered and not a daily-driver release.

# iPhone 6s (N71) support

This fork also builds for the iPhone 6s with the same method:

```bash
DEVICE=6s ./build-ipsw.sh
```

Use the [iPhone 6s 15.8.8 IPSW](https://updates.cdn-apple.com/2025FallFCS/fullrestores/122-77510/5D4563BF-445C-4D8D-AF56-0BAC336265F3/iPhone_4.7_15.8.8_19H422_Restore.ipsw)
as the stock base. The N71 and N71m iBoot KBAG keys for 19H422 are public
firmware keys and are baked into the 6s profile, so no key export is needed.
Set `N71_IBOOT_KBAG` / `N71M_IBOOT_KBAG` only to override them for a different
build. Both 4.7-inch 6s board variants (N71 and N71m) are patched; this does not
add 6s Plus support. `AUDIO=off` skips the audio transplant, `SEP_SOURCE=j71`
switches to the iPad 5 SEP.

Cellular is not expected to work in this builder path: the iPad kernel has no
N71 baseband kexts and this port does not add them. The validated yigitzra1n
path (see `docs/BOOT_6S.md`) has working cellular data, but phone calls do not
work. Device-specific camera and jetsam files are copied from the stock 6s
rootfs by the `.*n71.*` sweep, not from the iPhone 8 rootfs.

The 6s path is a bring-up scaffold: kernel stages are verified against the real
15.8.8 / 16.1 kernels, but the full restore has not been validated on hardware.
See [docs/PORT_6S.md](docs/PORT_6S.md) for the evidence table and the exact
list of remaining risks.

## Validated 6s boot runbook

完整中文步骤（从 stock 15.8.8 安装到 iOS 16.7.16，包含 DFU、hybrid 镜像、
tethered 启动、排错和降级）见 **[docs/BOOT_6S.md](docs/BOOT_6S.md)**。
这条路线使用 yigitzra1n + hybrid 系统镜像，不是本仓库构建器产出的 IPSW。
文档中的 ECID / UDID / 序列号均已脱敏。

English summary: **[docs/BOOT_6S.en.md](docs/BOOT_6S.en.md)**。

实测状态（N71AP，iOS 16.7.16）：蜂窝数据可用但电话不可用；扬声器/音频
播放可用但麦克风不可用；Touch ID 不可用。

# Requirements

A Mac/Hackintosh on macOS 12 Monterey or newer. macOS 12 works (the builder only needs `hdiutil`, `asr`, `plutil`, and the Command Line Tools `python3` 3.9); macOS 14+ is upstream's recommendation.

At least 40-50GB of free space.

`python3` (used by the audio driver port, the one shipped with macOS / Xcode Command Line Tools is fine).

Common sense

# IPSWs needed

[iPhone SE 15.8.8 IPSW](https://updates.cdn-apple.com/2025FallFCS/fullrestores/122-77321/C113B49D-5014-4DEA-9C43-9AA3D772355B/iPhone_4.0_64bit_15.8.8_19H422_Restore.ipsw)

## iOS 16.1

[iPhone 8 16.1 IPSW](https://updates.cdn-apple.com/2022FallFCS/fullrestores/012-93302/55AD63F9-AC84-4990-8CD8-4025CE5454DE/iPhone_4.7_P3_16.1_20B82_Restore.ipsw)

[iPad 5 16.1 IPSW](https://updates.cdn-apple.com/2022FallFCS/fullrestores/012-93170/0E98AA01-052C-470B-9A14-7D610C1A97C6/iPad_64bit_TouchID_ASTC_16.1_20B82_Restore.ipsw)

## iOS 16.2

[iPhone 8 16.2 IPSW](https://updates.cdn-apple.com/2022FallFCS/fullrestores/032-13972/5EFD89AE-7C97-4708-95D4-3E24BEE08024/iPhone_4.7_P3_16.2_20C65_Restore.ipsw)

[iPad 5 16.2 IPSW](https://updates.cdn-apple.com/2022FallFCS/fullrestores/032-14002/C873A37F-C971-4460-94F2-33F2F7FDF39F/iPad_64bit_TouchID_ASTC_16.2_20C65_Restore.ipsw)

## iOS 16.3

[iPhone 8 16.3 IPSW](https://updates.cdn-apple.com/2023WinterFCS/fullrestores/032-36262/2C10DC57-1287-4AC5-888F-D4A3D3FE21F0/iPhone_4.7_P3_16.3_20D47_Restore.ipsw)

[iPad 5 16.3 IPSW](https://updates.cdn-apple.com/2023WinterFCS/fullrestores/032-35931/D81C1CE6-B15E-4DC7-8687-F44833F4731F/iPad_64bit_TouchID_ASTC_16.3_20D47_Restore.ipsw)

## iOS 16.4

[iPhone 8 16.4 IPSW](https://updates.cdn-apple.com/2023SpringFCS/fullrestores/032-67540/D9CF38D3-6AD5-48E2-9483-68E07376FF54/iPhone_4.7_P3_16.4_20E247_Restore.ipsw)

[iPad 5 16.4 IPSW](https://updates.cdn-apple.com/2023WinterSeed/fullrestores/032-66085/99FA6CBE-2B96-4A78-B677-9B11D4C0E09C/iPad_64bit_TouchID_ASTC_16.4_20E246_Restore.ipsw)

## iOS 16.5

[iPhone 8 16.5 IPSW](https://updates.cdn-apple.com/2023SpringFCS/fullrestores/032-85662/3AF4C04F-D804-4EC7-8289-7DBD52EB3B9E/iPhone_4.7_P3_16.5_20F66_Restore.ipsw)

[iPad 5 16.5 IPSW](https://updates.cdn-apple.com/2023SpringFCS/fullrestores/032-85178/78BCB6E3-2808-4BB6-A86C-2EFB9A4826F0/iPad_64bit_TouchID_ASTC_16.5_20F66_Restore.ipsw)

## iOS 16.6

[iPhone 8 16.6 IPSW](https://updates.cdn-apple.com/2023SummerFCS/fullrestores/042-17993/4DBF8FAB-FDDB-4055-8F2E-D1C9245F38C7/iPhone_4.7_P3_16.6_20G75_Restore.ipsw)

[iPad 5 16.6 IPSW](https://updates.cdn-apple.com/2023SummerFCS/fullrestores/042-17999/66C3164F-AFDE-493B-B51B-6F31DEB70297/iPad_64bit_TouchID_ASTC_16.6_20G75_Restore.ipsw)

Place these inside the downloaded repo.

# Usage

Assuming all IPSWs are present, here is the usage!

`chmod +x build-ipsw.sh`

`./build-ipsw.sh`

When it gets to this prompt:

```
Which iOS version would you like to make custom IPSW for?
1. iOS 16.1
2. iOS 16.2
3. iOS 16.3
4. iOS 16.4
5. iOS 16.5
6. iOS 16.6
Please input an option (1-6):
```

Input the option for the specific 16.x version you've downloaded.

# What works

> The list below is inherited from the iPhone SE 1 build. For the validated
> iPhone 6s path, use the tested status above: cellular data works but phone
> calls do not; speaker/audio playback works but the microphone does not;
> Touch ID does not work.

- Baseband (cellular functionality is NOT fully tested, as my SE 1 is carrier locked to AT&T)
- Camera (thanks to [awazustamin](https://github.com/awazustamin) for [the PR!](https://github.com/pwnerblu/iphonese-ios16/pull/4))
- Wallpaper (thanks to [awazustamin](https://github.com/awazustamin) for [the PR!](https://github.com/pwnerblu/iphonese-ios16/pull/2))
- Jailbreaking (must use palera1n, Dopamine does not work and causes a kernel panic when exploiting the kernel)
- Flashlight
- Bluetooth
- Device audio (speaker)
- Wi-Fi (TSMC units work fine, Samsung units have issues with Wi-Fi, see [this issue](https://github.com/pwnerblu/iphonese-ios16/issues/13) for details)
- Apple services
- SEP
- Touch ID

# What does not work

- Microphone
- Other things I have not tested. They may have issues.

This is an incomplete project, and still has issues. Do not try this on a main device. Proof Of Concept.

After `iPhone_4.0_64bit_16.1_20B82_Restore.ipsw` is created, tether restore this with [turdus merula](https://sep.lol).

# Upstream and licensing

This is a fork of [pwnerblu/iphonese-ios16](https://github.com/pwnerblu/iphonese-ios16).
The upstream repository does not ship a `LICENSE` file, so this fork does not
relicense upstream code. The N71/N71m device profile, touch transplant,
macOS 12 compatibility changes and 6s documentation are published for research
and testing; no warranty is provided.

