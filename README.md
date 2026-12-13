# iphone6s-ios16

iPhone 6s（N71 / N71m）iOS 16 构建与实机移植仓库，基于
[pwnerblu/iphonese-ios16](https://github.com/pwnerblu/iphonese-ios16) 扩展。

> **仅源码仓库。** 不包含 Apple IPSW、恢复镜像、构建产物、SHSH、激活文件
> 等设备绑定材料。IPSW 请自行从 Apple CDN 下载。

**状态：已在 iPhone 6s（N71AP，三星 A9）实机验证，运行 iOS 16.7.16。**

本次上机验证走的是 **yigitzra1n + hybrid 系统镜像** 路线，属于 tethered
启动；不是本仓库 `DEVICE=6s` 构建器直接产出的 IPSW。构建器本身仍是源码级
bring-up，尚未完成端到端 restore。

## 实机截图

<p align="center">
  <img src="https://aka.doubaocdn.com/s/T3Fz2X5bIp" width="45%" alt="iPhone 6s 关于本机（上）" />
  <img src="https://aka.doubaocdn.com/s/4tVgquXGYF" width="45%" alt="iPhone 6s 关于本机（下）" />
</p>

左：关于本机（上）；右：关于本机（下）。截图里的 IMEI / ICCID / MEID /
序列号已经打码。

## 设备信息

| 项目 | 值 |
| --- | --- |
| 机型 | `iPhone8,1`（iPhone 6s，4.7 英寸） |
| 主板 | `N71AP` |
| SoC | Apple A9（三星代工） |
| CPID | `0x8000` |
| BDID | `0x04` |
| 系统 | iOS `16.7.16`（`20H392`） |
| Bootrom | checkm8，tethered |
| SEP | 15.8.8 `n71` 固件 |
| 锁屏密码 | 无 |
| 激活状态 | 已激活 |
| 唯一标识 | ECID / UDID / 序列号未公开 |

## 实测功能状态

| 功能 | 状态 | 说明 |
| --- | --- | --- |
| 蜂窝数据 | **可用** | 实测能走流量上网 |
| 电话呼叫 | **不可用** | 有数据，但打不了电话 |
| 扬声器 / 音频播放 | **可用** | 实测有声音 |
| 麦克风 | **不可用** | 录音、送话、语音输入没有输入 |
| Wi-Fi | 可用 | 开机后可联网 |
| 触摸 | 可用 | 可正常进入桌面操作 |
| Touch ID | 不可用 | 6s 移植的已知限制 |
| 蓝牙 / 相机 | 未单独记录 | 本次没有逐项复测 |

这台 6s 目前的定位是：**能上网、能外放、能操作的 iOS 16 实验机，
但不能当电话用，也不能当录音/语音输入设备用。**

## 两条路线

### 路线 A：yigitzra1n（本次实机验证）

完整中文步骤见 **[docs/BOOT_6S.md](docs/BOOT_6S.md)**，包括从 stock
iOS 15.8.8 安装到 16.7.16、DFU、hybrid 镜像、pteblock 备份、tethered
启动、排错和降级。

核心命令：

```bash
# 1. 环境检查
./yigitzra1n.sh doctor

# 2. 构建 hybrid 镜像
./yigitzra1n.sh prepare

# 3. 安装到 iPhone 6s（会清空数据，手机需在 15.8.8）
./yigitzra1n.sh install

# 4. 每次冷启动：先手动进 DFU，再执行
./yigitzra1n.sh boot
```

要点：

- 手机必须是 4.7 英寸 iPhone 6s（`iPhone8,1` / `N71AP`），不是 6s Plus。
- 安装前必须是 stock iOS 15.8.8。
- `install` 会清空数据，先备份。
- 必须关闭“查找我的 iPhone”，否则装完可能卡激活锁。
- 每次关机/断电/崩溃重启，都要接电脑重新引导。
- pteblock 生成后执行 `./yigitzra1n.sh export-block` 备份，丢了会很麻烦。

### 路线 B：本仓库 `DEVICE=6s` 构建器（源码级，未完成整机 restore）

本仓库的 `build-ipsw.sh` 是从 iPhone SE 1 构建器扩展出来的 6s 源码级移植，
产出可恢复的 IPSW。它和路线 A **不是同一个东西**。

```bash
chmod +x build-ipsw.sh
DEVICE=6s ./build-ipsw.sh
```

可选开关：

```bash
AUDIO=off        # 跳过音频移植
AUDIO=on         # 强制使用 SE 15.8.8 donor 做音频
SEP_SOURCE=j71   # 使用 iPad 5 的 j71 SEP
```

构建前提：

- macOS 12 Monterey 或更新，至少 50GB 空闲；
- `python3` 3.9+；
- IPSW 放在仓库根目录：
  - `iPhone_4.7_15.8.8_19H422_Restore.ipsw`（6s stock 基底）
  - `iPhone_4.7_P3_16.x_*_Restore.ipsw`（iPhone 8 系统卷）
  - `iPad_64bit_TouchID_ASTC_16.x_*_Restore.ipsw`（iPad 5 内核）
  - `iPhone_4.0_64bit_15.8.8_19H422_Restore.ipsw`（仅 `AUDIO=on` 时需要）

输出 `iPhone_4.7_64bit_16.x_<build>_Restore.ipsw`，用 turdus merula
（`https://sep.lol`）做 tether restore。

注意：这条构建器路线目前**没有**在 6s 实机上完成端到端验证；已经上机验证的
是路线 A。构建器已知限制包括蜂窝通话不可用、音频/麦克风移植未完成等。

## 文档

- **中文完整指南**：[docs/BOOT_6S.md](docs/BOOT_6S.md)
- **英文简版**：[docs/BOOT_6S.en.md](docs/BOOT_6S.en.md)
- **6s 移植技术说明**：[docs/PORT_6S.md](docs/PORT_6S.md)

## 仓库内容

```text
build-ipsw.sh                 6s / SE 构建脚本
docs/BOOT_6S.md               中文完整安装与启动指南
docs/BOOT_6S.en.md            英文简版
docs/PORT_6S.md               6s 移植技术说明与证据表
obsoletepatch/                旧补丁
patchsrc/                     内核/设备树/音频/触摸等补丁与 6 个 .json.gz profile
tools/                        构建、校验、DeviceTree 与 profile 工具
```

## 已知限制

- **必须 tethered**：关机/断电/崩溃后不能自己启动，必须接电脑。
- **电话不可用**：蜂窝数据可用，但打不了电话。
- **麦克风不可用**：音频播放正常，但麦克风没有输入。
- **Touch ID 不可用**：SEP 仍是 15.8.8。
- **不要 OTA 更新**：会破坏 hybrid 布局。
- **不要“抹掉所有内容和设置”**：会破坏分区/激活状态。
- **不要直接 DFU 恢复**：除非就是要回 stock 15.8.8，并且先执行 `uninstall`。
- **6s Plus 不适用**：`N66mAP` 是另一块板，不要混用 N71 文件。
- **不是日常主力机**：研究/实验用途，重要数据先备份。

## 上游与许可

本仓库基于 [pwnerblu/iphonese-ios16](https://github.com/pwnerblu/iphonese-ios16)。
上游没有提供 `LICENSE` 文件，因此本 fork 不对上游代码重新授权。N71/N71m
设备 profile、触摸移植、macOS 12 兼容修改和 6s 文档仅用于研究与测试，
不提供任何保证。
