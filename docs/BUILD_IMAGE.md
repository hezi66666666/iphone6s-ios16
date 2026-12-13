# iPhone 6s（N71AP）刷机镜像与驱动制作步骤

本文是 [`docs/BOOT_6S.md`](BOOT_6S.md) 的配套文档，只讲两件事：

1. `build/hybrid_ipsw/` 里的刷机镜像怎么一步步做出来；
2. 内核里的显示、触摸、PMU、音频、基带、相机等驱动怎么补进去。

只适用于 **iPhone 6s 4.7 英寸 / `iPhone8,1` / `N71AP`（三星 A9）**。
iPhone 6s Plus（`N66mAP`）和 iPhone SE 第一代不要套用本文的 pteblock、
DeviceTree、iBoot 或 SEP 文件。

> **重要：这是 tethered 研究方案，不是日常主力机。**
> 手机完全关机、断电、崩溃重启后，必须接电脑重新引导。制作镜像会占用
> 30–50GB 磁盘，`install` 会清空手机数据，先备份。

---

## 0. 最终产物

`./yigitzra1n.sh prepare` 成功后，`build/` 里应该有这些东西：

| 产物 | 作用 |
| --- | --- |
| `build/kernelcache.release.n71.im4p` | 给 6s 用的 16.7.16 内核，已重链接/补丁 |
| `build/DeviceTree.n71ap.im4p` | N71AP 正常启动用 DeviceTree |
| `build/DeviceTree.n71ap_ramdisk.im4p` | 恢复/SSH ramdisk 用 DeviceTree |
| `build/098-68700-067.dmg` | Real-SEP 恢复 ramdisk |
| `build/098-68700-067.dmg.trustcache` | 恢复 ramdisk 的 trustcache |
| `build/ssh_ramdisk.im4p` | 维护用 SSH ramdisk |
| `build/hybrid_ipsw/098-68805-067.dmg` | hybrid iOS 16.7.16 系统卷 |
| `build/hybrid_ipsw/` | 可交给 `install` 刷入的 hybrid IPSW 目录 |
| `build/engine/block/<ECID>-...pteblock2.bin` | 本机专用 pteblock，冷启动必需 |

`build/hybrid_ipsw/` 不是 Apple 原版 IPSW，而是把三套 Apple 固件拆开后重新
拼出来的研究镜像。它不能拿去给别的 6s 用，也不要用 OTA 更新。

---

## 1. 三套源 IPSW

`prepare` 会优先复用 `ipsw/` 目录里已经下载好的文件；没有就按
`config/firmware_urls.env` 里的 Apple CDN 地址下载。

| 来源 | 版本 | 在镜像里的用途 |
| --- | --- | --- |
| iPhone 6s 4.7" | iOS **15.8.8**（`19H422`） | N71AP 的 iBoot/SEP/DeviceTree 基底、硬件固件、Thermal、相机 ISP、音频 tuning、AOP |
| iPad 5（`iPad6,11`） | iOS **16.7.16**（`20H392`） | iPad 内核 `kernelcache.release.ipad6f`、恢复 ramdisk、系统 Cryptex |
| iPhone 8 4.7" | iOS **16.7.16**（`20H392`） | iPhone UI 层、应用、Carrier Bundle、键盘、壁纸、铃声等 |

对应的文件名通配符：

```text
*iPhone_4.7*15.8.8*19H422*.ipsw
*iPad_64bit_TouchID_ASTC*16.7.16*20H392*.ipsw
*iPhone_4.7_P3*16.7.16*20H392*.ipsw
```

不要用 16.1/16.2 的文件冒充 16.7.16。本文只对上面这套版本组合负责。
手动下载的话，把三个 `.ipsw` 放进：

```bash
cd <YIGITZRA1N_DIR>
mkdir -p ipsw
# 把三个 ipsw 放进去，然后：
./yigitzra1n.sh prepare
```

---

## 2. 一键制作：`prepare`

```bash
cd <YIGITZRA1N_DIR>
./yigitzra1n.sh doctor
./yigitzra1n.sh prepare
```

`prepare` 内部是 7 步：

1. 检查 macOS/Linux 环境、命令行工具、Python venv、30GB 磁盘；
2. 下载/校验三套 IPSW 和开源工具；
3. 编译 host helper、PongoOS `hw_init`/bootlogo 模块和 iOS 侧二进制；
4. 准备本地 restore/boot engine，解出 PongoOS 模块；
5. 构建 `kernelcache.release.n71.im4p` 和 `DeviceTree.n71ap.im4p`；
6. 构建 Real-SEP 恢复 ramdisk 和维护 SSH ramdisk；
7. 组装 hybrid iOS 16.7.16 RootFS，生成 `build/hybrid_ipsw/`。

macOS 上第 7 步会要求一次 `sudo` 来挂载/转换 DMG；Linux 上
`linux_build_rootfs.py` 在用户态构建 APFS RootFS，不要求 sudo。

> 仓库根目录的 `build-ipsw.sh` 是历史构建器路线，**不是**本文这套已经
> 上机验证的镜像流程。实际安装以 `yigitzra1n.sh prepare` 为准。

---

## 3. 内核与驱动制作

### 3.1 取哪两个内核

`03_build_kernel.py` 只取两个文件：

- `kernelcache.release.ipad6f`：来自 iPad 5 的 **16.7.16** IPSW，作为
  16.7.16 内核主体；
- `kernelcache.release.n71`：来自 6s 的 **15.8.8** IPSW，作为 N71 原生
  驱动/符号的来源。

脚本会校验 16.7.16 内核尾部的 **49152 字节 KPP extra**；长度不对就直接
报错，不会继续打包。

### 3.2 九步处理

`archive/yigitzra1n/scripts/03_build_kernel.py` 的顺序是固定的：

| 步骤 | 做什么 | 目的 |
| --- | --- | --- |
| 1/9 | 解出 16.7.16 `ipad6f` 内核和 15.8.8 `n71` 内核 | 准备源文件 |
| 2/9 | 打硬件 base patch，补 `AppleMultitouchSPIC1F15` personality | 让 16.7.16 内核认识 N71 触摸 |
| 3/9 | `relink_cs35l19.py`：把 15.8.8 的 `AppleCS35L19Amp` 重链接到 16.7.16 | 扬声器/功放/Taptic |
| 4/9 | `relink_cs42l71.py`：把 15.8.8 的 `AppleCS42L71Audio` 重链接到 16.7.16 | 音频/麦克风 |
| 5/9 | `relink_baseband_mav13.py`：移植原生 20H392 Mav13 PCIe 基带 kexts（N71 + PCI + MAVControl + MAVPDP + D2255 GPIO） | 蜂窝数据 |
| 6/9 | `relink_d2255.py`：把 15.8.8 的 `AppleD2255PMU` 重链接到 16.7.16 | PMU、RTC、正常关机 |
| 7/9 | 打 `AppleARMPMU` Site1/2/3/4（`num-docks==0` guard）和 AOP v6 补丁 | 避免 PMU 空指针/看门狗复位 |
| 8/9 | `Kernel64Patcher -e -h` | SSV seal、iOS 16 root-hash 绕过 |
| 9/9 | 可选静态 APFS livefs/root-hash 补丁；默认保留动态 SSV hook | 让系统卷可读写/可启动 |

最后重新压成 LZSS IM4P，并把原来的 49152 字节 KPP extra 原样带回，做
round-trip 校验。

### 3.3 驱动矩阵

| 驱动/功能 | 主要处理 | 当前结果 |
| --- | --- | --- |
| 显示 | `04_build_dtree.py` 设置 750×1334 timing、`target-type=J71s`、MIPI 兼容性 | 可用 |
| 触摸 | DeviceTree `multi-touch,n71,2` + 内核 `AppleMultitouchSPIC1F15` personality | 可用 |
| PMU/RTC/关机 | `relink_d2255.py` + AppleARMPMU/AOP 补丁 + DT `no-pmu` | 可启动、可正常关机 |
| 扬声器/功放 | `relink_cs35l19.py` | 可用 |
| 音频/麦克风 | `relink_cs42l71.py` | 语音备忘录可录音；通话送话、语音输入、Siri 不可用 |
| 基带/蜂窝 | `relink_baseband_mav13.py`，Mav13 PCIe kexts | 蜂窝数据可用；电话呼叫不可用 |
| 相机拍照 | 15.8.8 `CMCapture.framework/N71` + `AVCaptureSession.plist` 补丁 + ISP 固件 | 拍照可用；录像不可用 |
| Wi-Fi/蓝牙 | 使用镜像内原生驱动，不做额外重链接 | 可用 |
| 指南针 | 使用 iPhone 8 UI/传感器资源 + 原生驱动 | 可用 |
| SEP/Touch ID | 保持 15.8.8 真 SEP；不伪造 SEP | Touch ID 不可用；**不要设置锁屏密码** |
| Apple ID/App Store | 保留 stock `mobileactivationd`/`securityd`，走正常激活 | 可登录 |

这张表就是实机结果的边界：**能上网、能外放、能拍照（不能录像）、能录音、
能连蓝牙、能用指南针、能登录 Apple ID/App Store；不能打电话、不能录像、
语音输入/Siri 不可用、Touch ID 不可用。**

### 3.4 手动只跑内核构建

如果 `prepare` 已经下载好 IPSW，只想重做内核：

```bash
cd <YIGITZRA1N_DIR>

.venv/bin/python scripts/03_build_kernel.py \
  --ipsw-1588  <6s-15.8.8-19H422.ipsw> \
  --ipsw-ipad5 <iPad5-16.7.16-20H392.ipsw> \
  --out build/kernelcache.release.n71.im4p
```

默认不加 `--skip-ssv`，保留动态 APFS SSV hook；只有确实需要静态跳过
SSV 时才加这个参数。构建日志里出现 `Kernel patch mismatch` 就说明 IPSW
版本或内核文件不对，不要继续刷。

---

## 4. DeviceTree：驱动能不能认到硬件

`04_build_dtree.py` 以 6s 15.8.8 的 `DeviceTree.n71ap.im4p` 为骨架，把
iPad 5 16.7.16 的 `DeviceTree.j71sap.im4p` 里缺的属性补进来，然后做这些
关键修改：

- `target-type` 改成 `J71s`，`target-sub-type` 改成 `N71AP`；
- `pmu` 节点 `compatible` 改成 `pmu,d2255`；
- `usb-complex` 和 `wdt` 加 `no-pmu`，避免 USB/看门狗等 PMU 服务；
- `disp0` 写死 750×1334 的 `display-timing-info`；
- `mipi-dsim` 标记为 `mipi-dsim-1,disabled`；
- 触摸节点改成 `multi-touch,n71,2`，并设置 `Placement=1`；
- 清理 `display-pmu`、`tigris`、`charger`、`sacm`、`dock` 等死 phandle；
- 重写 NVRAM bank（`0x2000` × 2）；
- 正常启动的 DT：`sepfw-load-at-boot=0`、`protected-data-access=0`；
- ramdisk 的 DT：`sepfw-load-at-boot=1`、`protected-data-access=1`。

手动重建 N71AP DeviceTree：

```bash
.venv/bin/python scripts/04_build_dtree.py \
  --ipsw-1588  <6s-15.8.8-19H422.ipsw> \
  --ipsw-ipad5 <iPad5-16.7.16-20H392.ipsw> \
  --board n71ap \
  --out build/DeviceTree.n71ap.im4p \
  --out-ramdisk build/DeviceTree.n71ap_ramdisk.im4p
```

`n71map`（台积电 A9）用同一脚本加 `--board n71map`，但本文的实机结果是
N71AP，不要把两块板的 DT 混用。

---

## 5. Hybrid RootFS 与可刷镜像

`06_build_rootfs.sh` 负责把三套固件拼成 `build/hybrid_ipsw/`，核心步骤：

1. 从 15.8.8 复制 `Firmware/`、`Restore.plist`，生成修补后的
   `BuildManifest.plist`；
2. 放入 Real-SEP 恢复 ramdisk、trustcache、SEP 固件；
3. 以 iPad 5 16.7.16 的 RootFS 为基础，转成 8.5GB 可写 sparseimage，
   合并 SystemOS/AppOS Cryptex；
4. 从 6s 15.8.8 复制 N71 硬件固件、ThermalMonitor、CMCapture/ISP、
   Audio Tunings、AOP、jetsam 配置；
5. 从 iPhone 8 16.7.16 合并 iPhone UI 层、应用、Carrier Bundle、键盘、
   壁纸、铃声、VoiceTrigger 资源；
6. 安装 daemon/dylib、签名 Procursus OpenSSH、补丁 launchd；
7. 卸载、压缩成 UDZO DMG，跑 `asr imagescan`，生成最终
   `098-68805-067.dmg`。

macOS 上手动重跑 RootFS：

```bash
cd <YIGITZRA1N_DIR>
IPSW_DIR="$PWD/ipsw" bash scripts/06_build_rootfs.sh
```

Linux 上同一脚本会调用 `scripts/linux_build_rootfs.py`，不需要 sudo；
但本文的实机验证是在 macOS 12 上完成的，Linux 只作为备用环境。

---

## 6. RamDisk 与 pteblock

`05_build_ramdisk.py` 生成两个 ramdisk：

- **Real-SEP 恢复 ramdisk**：`098-68700-067.dmg` + trustcache，给
  `install` 的恢复阶段用；
- **维护 SSH ramdisk**：`ssh_ramdisk.im4p`，需要时用
  `./yigitzra1n.sh ssh-ramdisk` 进入，`root@127.0.0.1 -p 2222`，密码
  `alpine`。

pteblock 不是 `prepare` 阶段生成的，而是在 `install` 的 STEP 3/3 里从
本机抓取并保存：

```bash
./yigitzra1n.sh install
# 按提示完成 3 段 DFU：抓 SHC block -> 刷 hybrid -> 保存 pteblock
```

装完后立刻备份：

```bash
./yigitzra1n.sh export-block
```

pteblock 和 ECID 绑定，**不要公开、不要给别的手机用**。丢了以后这台
6s 的冷启动会很麻烦。

---

## 7. 刷机与每次冷启动

### 7.1 首次安装

前提：

- 手机是 **stock iOS 15.8.8**，已激活；
- 已关闭“查找我的 iPhone”；
- **不要设置锁屏密码**；
- 数据已备份，`install` 会清空手机。

```bash
cd <YIGITZRA1N_DIR>
./yigitzra1n.sh doctor
./yigitzra1n.sh prepare
./yigitzra1n.sh install
```

`install` 会走 3 段 DFU：

1. 抓本机 SHC block；
2. 写入 hybrid iOS 16.7.16、Real-SEP 和基带；
3. 保存本机 pteblock。

安装完成后按回车直接启动 iOS 16，走正常激活流程。

### 7.2 每次关机/断电/崩溃后

```bash
# 先手动让手机进 DFU，然后：
./yigitzra1n.sh boot
```

需要看内核日志：

```bash
./yigitzra1n.sh boot --verbose
```

需要 sealed SSV 快照：

```bash
./yigitzra1n.sh boot --sealed-ssv
```

### 7.3 回 stock 15.8.8

```bash
./yigitzra1n.sh uninstall
```

不要在 iOS 16 还装着的时候直接用 Finder/iTunes 恢复 15.8.8，否则大概率
`Error 9`；先 `uninstall` 重置 APFS 容器。

---

## 8. 构建后怎么验证

```bash
# 1. 看文件是否齐全
ls -lh build/kernelcache.release.n71.im4p \
       build/DeviceTree.n71ap.im4p \
       build/DeviceTree.n71ap_ramdisk.im4p \
       build/098-68700-067.dmg \
       build/ssh_ramdisk.im4p \
       build/hybrid_ipsw/098-68805-067.dmg

# 2. 看 hybrid 目录
ls -lh build/hybrid_ipsw/ | head

# 3. 看设备 USB 状态
system_profiler SPUSBDataType | grep -A 8 -i "Apple Mobile Device"
```

正常启动最后会到 USB PID `0x12a8`；DFU 是 `0x1227`，PongoOS 是 `0x4141`。
如果一直停在苹果 logo，先看 `--verbose` 日志，确认 `hybrid_ipsw` 没被
清空，再重新进 DFU 引导；不要用“抹掉所有内容”或 DFU 恢复来修。

---

## 9. 常见构建错误

| 现象 | 常见原因 | 处理 |
| --- | --- | --- |
| `Kernel patch mismatch` | IPSW 版本不对，或拿错 `kernelcache` | 换回 15.8.8 `19H422` / 16.7.16 `20H392` |
| `Expected 49152-byte KPP extra` | 16.7.16 内核不是 `ipad6f` | 检查 iPad 5 IPSW |
| `prepare` 卡在挂载 DMG | macOS 没给 sudo，或磁盘不足 | 留 30–50GB，按提示授权一次 |
| `asr imagescan` 失败 | RootFS 没卸载干净/空间不足 | 重新跑 `prepare`，不要手工改 `build/hybrid_ipsw` |
| 刷完卡 Recovery | pteblock/DT/内核不是同一台机器 | 重新 `install`，不要混用别的 6s 文件 |
| 开机卡苹果 logo | 内核/SEP/启动参数不匹配 | `boot --verbose` 看日志，确认 hybrid 完整 |
| 电话打不了 | 当前 Mav13 基带栈只打通了数据，没有打通通话 | 这是已知限制，不要指望重刷能修 |
| 录像不可用 | 相机链路只打通拍照 | 这是已知限制，只能拍照 |

---

## 10. 边界

- 这是 **tethered** 方案，不是日常主力机；重要数据先备份。
- 不要 OTA 更新，不要“抹掉所有内容和设置”，不要直接 DFU 恢复。
- 不要设置锁屏密码；Touch ID 不可用。
- 除明确标为“可用”的功能外，其余一律按**不可用/未验证**处理。
- 6s Plus（`N66mAP`）和 iPhone SE 第一代不要套用本文的 N71AP 文件。
