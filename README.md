# iphone6s-ios16

iPhone 6s（N71 / N71m）iOS 16 实机移植与源码记录仓库，基于
[pwnerblu/iphonese-ios16](https://github.com/pwnerblu/iphonese-ios16) 扩展。

> **仅源码仓库。** 不包含 Apple IPSW、恢复镜像、构建产物、SHSH、激活文件
> 等设备绑定材料。IPSW 请自行从 Apple CDN 下载。

**状态：已在 iPhone 6s（N71AP，三星 A9）实机验证，运行 iOS 16.7.16。**

本次上机验证走的是 **yigitzra1n + hybrid 系统镜像** 路线，属于 tethered
启动。

## 实机截图

<p align="center">
  <img src="docs/images/about-top.webp" width="45%" alt="iPhone 6s 关于本机（上）" />
  <img src="docs/images/about-bottom.webp" width="45%" alt="iPhone 6s 关于本机（下）" />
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
| 锁屏密码 | 无（不要设置密码；Touch ID 不可用） |
| 激活状态 | 已激活 |
| 唯一标识 | ECID / UDID / 序列号未公开 |

## 实测功能状态

| 功能 | 状态 | 说明 |
| --- | --- | --- |
| 蜂窝数据 | **可用** | 实测能走流量上网 |
| 电话呼叫 | **不可用** | 有数据，但打不了电话 |
| 扬声器 / 音频播放 | **可用** | 实测有声音 |
| 录音（语音备忘录） | **可用** | 实测可以录音 |
| 麦克风（通话 / 语音输入 / Siri） | **不可用** | 只有录音 App 能录；通话送话、语音输入、Siri 都不工作 |
| 语音输入 / Siri | **不可用** | 无法语音输入，也无法用 Siri 唤醒或对话 |
| Wi-Fi | 可用 | 开机后可联网 |
| 蓝牙 | **可用** | 实测可以连接蓝牙设备 |
| 相机拍照 | **可用** | 实测可以拍照 |
| 录像 | **不可用** | 只能拍照，不能录像 |
| 指南针 | **可用** | 实测可以正常使用 |
| Apple ID 登录 | **可用** | 实测可以登录 Apple ID |
| App Store | **可用** | 实测可以登录并使用 App Store |
| 触摸 | 可用 | 可正常进入桌面操作 |
| Touch ID | 不可用 | 6s 移植的已知限制 |

这台 6s 目前的定位是：**能上网、能外放、能拍照（不能录像）、能录音、
能连蓝牙、能用指南针，能登录 Apple ID 和 App Store 的 iOS 16 实验机；
但打不了电话，语音输入和 Siri 用不了，Touch ID 不可用。**

除上表明确标为“可用”的项目外，其余功能一律按**不可用/未验证**处理，
不要默认它们能工作。

## 成功路线

### yigitzra1n v3.0.2（本次实机验证）

完整中文步骤见 **[docs/BOOT_6S.md](docs/BOOT_6S.md)**，包括从 stock
iOS 15.8.8 安装到 16.7.16、DFU、hybrid 镜像、pteblock 备份、tethered
启动、排错和降级。镜像本身怎么拼、驱动怎么重链接，见
**[docs/BUILD_IMAGE.md](docs/BUILD_IMAGE.md)**。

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

## 仓库合并

GitHub 账号下只有 `iphone6s-ios16` 这一个远端仓库；本地围绕 6s / 6SP 的
多个工程目录，已经按“文档、补丁、脚本、关键源码”合并进本仓库，没有把
近 600MB 的构建产物和第三方二进制重复上传。

- 合并清单与取舍：[archive/REPOS.md](archive/REPOS.md)
- 归档目录说明：[archive/README.md](archive/README.md)

## 文档

- **中文完整指南**：[docs/BOOT_6S.md](docs/BOOT_6S.md)
- **镜像与驱动制作**：[docs/BUILD_IMAGE.md](docs/BUILD_IMAGE.md)
- **英文简版**：[docs/BOOT_6S.en.md](docs/BOOT_6S.en.md)
- **多仓库归档说明**：[archive/README.md](archive/README.md)

## 仓库内容

```text
build-ipsw.sh                 6s / SE 构建脚本
docs/BOOT_6S.md               中文完整安装与启动指南
docs/BUILD_IMAGE.md           刷机镜像与驱动制作步骤
docs/BOOT_6S.en.md            英文简版
docs/images/                  两张 iPhone 6s 实机截图
archive/6s-docs/              6s 移植记录、审计、内核验证
archive/6s-patches/           6s 历史补丁
archive/6s-deploy/            6s macOS 部署脚本
archive/6sp/                  6SP N66mAP 文档、补丁、脚本和源码说明
archive/yigitzra1n/           成功路线所用工具文本源码
archive/plusra1n/             plusra1n 说明与移植笔记
obsoletepatch/                旧补丁
patchsrc/                     内核/设备树/音频/触摸等补丁与 6 个 .json.gz profile
tools/                        构建、校验、DeviceTree 与 profile 工具
```

## 已知限制

- **必须 tethered**：关机/断电/崩溃后不能自己启动，必须接电脑。
- **电话不可用**：蜂窝数据可用，但打不了电话。
- **录像不可用**：相机只能拍照，不能录像。
- **麦克风只在录音时可用**：语音备忘录能录；通话送话、语音输入、Siri
  都用不了。
- **不要设置锁屏密码**：保持无密码；Touch ID 也不可用，设密码只会增加
  卡住/进不去桌面的风险。
- **Touch ID 不可用**：SEP 仍是 15.8.8，指纹识别不可用。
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
