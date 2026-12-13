# iPhone 6s（N71AP）iOS 16.7.16 完整安装与 tethered 启动指南

本文只针对 **iPhone 6s 4.7 英寸 / `iPhone8,1` / `N71AP`（三星 A9）**。
iPhone 6s Plus（`N66mAP`，台积电 A9）和 iPhone SE 第一代不适用，不要混用本文的
pteblock、DeviceTree、iBoot 或 SEP 文件。

本文记录的是 **已经在一台 N71AP 6s 上实际跑通** 的路线：从 stock iOS 15.8.8
安装到 iOS 16.7.16，再通过数据线 tethered 启动。另附本仓库 `DEVICE=6s`
构建器的用法，但那条路线目前只是源码级 bring-up，尚未完成整机验证。

> **重要：这是 tethered 移植，不是日常主力机方案。**
> 手机一旦完全关机、断电、崩溃重启，就必须重新接电脑引导。
> 安装过程会清空手机数据，操作前先备份。

---

## 1. 本次实测设备信息

| 项目 | 值 |
| --- | --- |
| 机型 | `iPhone8,1`（iPhone 6s，4.7 英寸） |
| 主板 | `N71AP` |
| SoC | Apple A9（三星代工） |
| CPID | `0x8000` |
| BDID | `0x04` |
| 系统 | iOS `16.7.16`（`20H392`） |
| Bootrom | checkm8，tethered |
| SEP | 15.8.8 `n71` 固件（该主板没有可签名的 16.x SEP） |
| 锁屏密码 | 无 |
| 激活状态 | 安装前已激活 |
| 唯一标识 | **ECID / UDID / 序列号不在公开文档中给出** |

命令里的 `<ECID>`、`<PTEBLOCK>` 都是占位符，必须换成本机自己的值。
ECID 可以用 `ideviceinfo -k UniqueChipID` 或 yigitzra1n 的安装日志确认；
pteblock 由安装流程生成，通常位于 `build/engine/block/`。

### 1.1 本次实测功能状态

| 功能 | 状态 | 说明 |
| --- | --- | --- |
| 蜂窝数据 | **可用** | 实测可以走流量上网 |
| 电话呼叫 | **不可用** | 能使用数据，但打不了电话；VoLTE / CS 回落 / 通话链路未打通 |
| 扬声器 / 音频播放 | **可用** | 实测有声音 |
| 麦克风 | **不可用** | 录音、通话送话、语音输入没有输入 |
| Wi-Fi | 可用 | 开机后可联网 |
| 触摸 | 可用 | 可以正常进入桌面操作 |
| Touch ID | 不可用 | 6s 移植的已知限制 |
| 蓝牙 / 相机 | 未单独记录 | 本次没有逐项复测，不要默认全部正常 |

所以这台 6s 目前的定位是：**能上网、能外放、能操作的 iOS 16 实验机，
但不能当电话用，也不能当录音/语音输入设备用。**

---

## 2. 先确认你的机器能不能用本文

### 2.1 必须是 4.7 英寸 iPhone 6s

在手机上查看：

`设置 → 通用 → 关于本机 → 型号名称`

应该是 `iPhone 6s`，不是 `iPhone 6s Plus`。连接电脑后也可以查：

```bash
ideviceinfo -k ProductType
# 应输出 iPhone8,1
```

`iPhone8,1` 是 4.7 英寸 6s；`iPhone8,2` 是 6s Plus，**不要**刷本文的
N71AP 文件。

### 2.2 安装前必须是 stock iOS 15.8.8

yigitzra1n 的安装流程要求手机先回到 **iOS 15.8.8**。如果现在不是
15.8.8，先用 Finder/iTunes 恢复 15.8.8，再执行本文的安装。

### 2.3 能接受“每次冷启动都要接电脑”

这是 checkm8 + tethered 方案。手机不能独立冷启动。能接受再继续。

---

## 3. 准备清单

### 3.1 硬件

- iPhone 6s（`iPhone8,1` / `N71AP`），电量 50% 以上。
- **USB-A → Lightning 数据线**。尽量用原装或质量好的线。
- Mac 的 USB-A 口，或通过可靠的 USB-A 口直连；不要用劣质 Hub、
  不要用 USB-C → Lightning 转接头（A9 的 DFU 阶段很容易出问题）。
- Mac 至少 30–50GB 空闲磁盘（构建 hybrid 镜像和 IPSW 很占空间）。
- 稳定网络，`prepare` 需要下载 Apple IPSW。

### 3.2 电脑环境

本次实测使用 **macOS 12 Monterey**。macOS 12 及以上都可以，建议：

```bash
xcode-select --install
```

安装 Homebrew 依赖：

```bash
brew install libirecovery libimobiledevice libusbmuxd zstd
brew install hudochenkov/sshpass/sshpass
```

Linux x86_64 也能跑 yigitzra1n，但本文以 macOS 为主；Linux 需要
`usbmuxd` 和对应的 udev 规则，具体看 yigitzra1n 仓库 README。

### 3.3 软件

- yigitzra1n v3.0.2（或 v3.0 系列最新版）：
  `https://github.com/yigitocak0-sys/yigitzra1n`
- 可选：`idevicerestore`，用于最后恢复 stock 15.8.8。
- 可选：`irecovery`，用于查看 DFU/PongoOS 状态。

### 3.4 文件

yigitzra1n 的 `prepare` 会自动下载或复用以下三类 IPSW：

1. iPhone 6s 的 **15.8.8** IPSW（stock 基底，N71AP 的 iBoot/SEP/DeviceTree 来源）。
2. iPhone 8（4.7 英寸）的 **16.7.16** IPSW（系统卷来源）。
3. iPad6,11 的 **16.7.16** IPSW（iPad 内核来源）。

如果你已经手动下载，放在 yigitzra1n 的 `ipsw/` 目录即可，`prepare` 会优先复用。
不要用 16.1/16.2 的文件冒充 16.7.16；本文只对 16.7.16 的这套组合负责。

---

## 4. 备份、激活锁和“查找我的 iPhone”

### 4.1 先备份

`install` 会清空手机数据。先导出：

- 照片、视频、通讯录、备忘录；
- 微信/QQ 等聊天记录（用各自 App 的迁移功能）；
- 重要文件、双重认证令牌、银行 App 的绑定信息。

注意：iOS 16 的整机备份不能直接恢复到降级后的 15.8.8。降级前要把资料
单独导出，不要只留一个高版本 iCloud 备份。

### 4.2 关闭“查找我的 iPhone”

安装完成后需要用 Apple ID 正常激活。如果“查找我的 iPhone”还开着，
抹机后可能直接卡在激活锁。

操作路径：

`设置 → 顶部 Apple ID → 查找 → 查找我的 iPhone → 关闭`

关闭时需要输入 Apple ID 密码。确认：

- 知道自己 Apple ID 的密码；
- 设备没有登录别人的 Apple ID；
- 没有公司/学校的 MDM 描述文件。

### 4.3 “查找我的 iPhone”关不掉怎么办

先按顺序排查，不要直接上“激活锁绕过”工具：

1. **屏幕使用时间限制**
   `设置 → 屏幕使用时间 → 内容和隐私访问限制 → 账户更改`
   如果被设为“不允许”，先改成“允许”，再回去关“查找我的 iPhone”。
2. **MDM / 描述文件**
   `设置 → 通用 → VPN 与设备管理`，看有没有公司/学校的描述文件。
   有的话需要管理员移除，自己删不干净。
3. **登录了别人的 Apple ID**
   先退出 iCloud，确认没有“此 iPhone 属于某某”的提示。
4. **忘记 Apple ID 密码**
   走 Apple 官方账户恢复：`iforgot.apple.com`。不要相信“几十块钱
   永久解激活”的广告。
5. **设备是二手/别人给的**
   必须让原持有人登录 iCloud 把设备移除；否则装完必卡激活锁。

**关不掉就不要执行 `install`。** 这个流程不是激活绕过，装完只会更麻烦。

---

## 5. 路线 A：yigitzra1n v3.0.2（本次实测跑通）

这是本文的主路线。它会把 hybrid iOS 16.7.16 写入 NAND，并在每次冷启动时
通过 USB 重新引导。

### 5.1 取得 yigitzra1n

```bash
git clone https://github.com/yigitocak0-sys/yigitzra1n.git
cd yigitzra1n
xattr -dr com.apple.quarantine .
```

如果你下载的是 release zip，解压后同样执行 `xattr -dr com.apple.quarantine .`，
否则 macOS 可能阻止其中的二进制。

检查环境：

```bash
./yigitzra1n.sh doctor
```

`doctor` 会检查依赖、USB 工具、磁盘空间和构建产物。缺什么先补什么，
不要带着红色错误继续。

### 5.2 构建 hybrid 镜像

```bash
./yigitzra1n.sh prepare
```

它会：

- 下载/复用 3 个 Apple IPSW；
- 编译宿主工具；
- 解包 6s 15.8.8 的 iBoot、DeviceTree、SEP；
- 用 iPad6,11 16.7.16 的内核 + iPhone 8 16.7.16 的系统卷 + 6s 15.8.8 的
  N71 设备资源，组装 hybrid 系统；
- 生成 `build/hybrid_ipsw/` 和内核相关产物。

macOS 上 `prepare` 可能会要求一次 `sudo` 来挂载/转换 DMG；这是正常的。
Linux 上则在用户态构建 APFS，不需要 `sudo`。

构建完成后重点确认：

```bash
ls -lh build/hybrid_ipsw/098-68805-067.dmg
ls -lh build/kernelcache.release.n71.im4p
ls -lh build/engine/block/
```

`build/engine/block/` 里此时可能还没有 pteblock；pteblock 是 `install`
的 STEP 3/3 才生成的。

### 5.3 安装到手机（3 个 DFU 阶段）

先确认手机在 **iOS 15.8.8**，插上 USB-A 数据线，信任电脑，然后：

```bash
./yigitzra1n.sh install
```

工具会提示数据会被清空。确认后，它会带你走 3 个 DFU 阶段：

#### STEP 1/3：抓取设备专属 SHC block

按提示进入 DFU：

1. 关机。
2. 按住 **电源键** 3 秒。
3. 保持电源键，加入 **Home 键**，两键一起按 10 秒。
4. 松开 **电源键**，继续按住 **Home 键** 5 秒。
5. 屏幕保持全黑，电脑识别到 DFU（USB PID `0x1227`）。

工具会自动抓取 SHC block。如果卡在 `Checkmate?` 或
`Sending pongo image` 超过 5 秒，拔掉 Lightning 线 1 秒再插回，
通常就能继续。

#### STEP 2/3：写入 hybrid iOS 16.7.16、SEP 和基带

这一步会真正写 NAND。**不要拔线、不要让电脑睡眠、不要合盖。**

- 进度条可能停在同一行很久，这是正常的；
- 如果工具明确报错，先看错误码，不要反复点重试；
- 写入完成后手机会自动重启到下一步。

#### STEP 3/3：保存 pteblock

这一步会生成设备专属的 pteblock，后续每次 tethered 启动都要用。
看到成功后：

```bash
./yigitzra1n.sh export-block
```

把导出的 `.bin` 文件备份到电脑和云盘各一份。**丢了 pteblock，后续启动会
非常麻烦。**

#### 安装完成后的第一次启动

工具会问：

`Boot into iOS 16.7.16 now?`

按回车。第一次启动可能要几分钟，保持数据线连接。看到 iOS 16 的欢迎界面后，
按正常流程设置语言、Wi-Fi、Apple ID，并完成官方激活。

### 5.4 首次开机后的检查

进入桌面后逐项确认：

- `设置 → 通用 → 关于本机`：系统版本应为 `16.7.16`；
- Wi-Fi 能联网；
- 扬声器有声音；
- 触摸正常；
- 蜂窝数据能走流量；
- 电话呼叫：本次实测打不了电话，这是已知限制；
- 麦克风：本次实测没有输入，录音/语音输入不可用；
- Touch ID：不可用。

建议装好后立刻再执行一次：

```bash
./yigitzra1n.sh export-block
```

并把 pteblock 文件名、ECID 后几位记在备忘录里（不要公开到网上）。

### 5.5 日常 tethered 启动

手机只要**完全关机/断电/崩溃重启**，就必须接电脑：

1. 按第 5.3 节的按键时序进入 DFU；
2. 执行：

```bash
./yigitzra1n.sh boot
```

常用变体：

```bash
./yigitzra1n.sh boot --verbose     # 显示内核 verbose 日志，排错用
./yigitzra1n.sh boot --sealed-ssv  # 只读 sealed SSV 快照启动
```

第一次启动慢是正常的。启动过程中不要拔线。进入锁屏/桌面后才可以断开。

### 5.6 可选：安装后的补丁和 App

yigitzra1n v3 提供：

```bash
./yigitzra1n.sh patch        # 更新 PMU/DeviceTree/Thermal/Sileo 等补丁
./yigitzra1n.sh install-app  # 安装/更新设备内的 yigitzra1n.app
```

如果你只是想把系统跑起来，可以先不做；要做之前先确认手机已经正常进入
桌面，并且 USB SSH 可用。

---

## 6. 手动启动路径（`yigitzra1n.sh boot` 失败时用）

`./yigitzra1n.sh boot` 本质上就是调用 `engine_helper` + `pongo_boot.py`。
如果自动脚本失败，可以手动执行同样的两步。

### 6.1 先进入 DFU

按第 5.3 节的时序进入 DFU，确认电脑看到 `0x1227`：

```bash
system_profiler SPUSBDataType | grep -A 8 -i "Apple Mobile Device"
```

### 6.2 第一步：pwn bootrom，进 PongoOS

```bash
cd <YIGITZRA1N_DIR>/build/engine

DYLD_LIBRARY_PATH=../../tools/host_bin/macos-universal \
  ./bin/engine_helper -T -X -P <PTEBLOCK>
```

`<PTEBLOCK>` 用 `build/engine/block/` 里本机 ECID 对应的
`*pteblock*.bin`。不要拿另一台手机的 pteblock 来试。

成功标志：USB PID 从 `0x1227` 变成 `0x4141`（PongoOS），手机仍然黑屏。

如果报 `pipe stalled` 或 `rv=9`：

- 拔线，重新进 DFU；
- 换一个 USB 口/数据线；
- 再执行一次；本次实测偶尔出现，重试一两次可过。

### 6.3 第二步：加载 hybrid 内核

```bash
cd <YIGITZRA1N_DIR>

YIGITZRA1N_USE_IRECOVERY=0 \
YIGITZRA1N_IPSW_DIR="$PWD/build/hybrid_ipsw" \
  .venv/bin/python scripts/pongo_boot.py \
    --already-pongo --post-sep --force --verbose \
    --ecid <ECID> \
    --boot-args "rd=disk0s1s1 wdt=-1 wlan.dk=0 v3.internal=1 wlan.factory=1 skipFWValidation=1 -v"
```

参数说明：

| 参数 | 作用 |
| --- | --- |
| `--already-pongo` | 表示已经由 `engine_helper` 进了 PongoOS，不要再 pwn 一次 |
| `--post-sep` | SEP 已经由 `engine_helper -T -X` 加载，使用内置 xargs，不重复加载 |
| `--force` | 跳过部分一致性检查，按当前设备继续 |
| `--verbose` | 输出详细日志，排错时保留 |
| `--ecid <ECID>` | 设备 ECID，十进制 |
| `rd=disk0s1s1` | 指定已安装的系统卷 |
| `wdt=-1` | 关闭看门狗，避免启动中途重启 |
| `skipFWValidation=1` | 混合 SEP/内核组合必须跳过固件校验 |
| `-v` | 内核 verbose 日志 |

### 6.4 第三步：确认进入系统

正常启动完成后，USB PID 会变成 `0x12a8`，手机显示 iOS 16.7.16 锁屏。
如果一直停在苹果 logo：

- 用 `--verbose` 看最后一条日志；
- 确认 `<ECID>` 和 `<PTEBLOCK>` 是同一台机器的；
- 确认 `build/hybrid_ipsw/` 没有被清空；
- 重新进 DFU，再执行 6.2–6.3。

不要用“抹掉所有内容”或 DFU 恢复来“修”启动问题，那会把 hybrid 布局破坏掉。

---

## 7. 进入 DFU 的标准手法与 USB 状态

### 7.1 按键时序

1. 关机，接 USB-A 数据线。
2. 按住 **电源键** 3 秒。
3. 保持电源键，加入 **Home 键**，两键一起按 10 秒。
4. 松开 **电源键**，继续按住 **Home 键** 5 秒。
5. 屏幕全黑，电脑识别为 DFU。

如果出现苹果 logo 或恢复模式画面，说明时序不对，重新来。

### 7.2 USB PID 对照

| 模式 | PID | 说明 |
| --- | --- | --- |
| DFU | `0x1227` | 可以 pwn / 加载 pteblock |
| Recovery | `0x1281` | 恢复模式，不是 DFU |
| PongoOS | `0x4141` | `engine_helper` 成功后的状态 |
| 正常系统 | `0x12a8` | iOS 已启动 |

macOS 查看：

```bash
system_profiler SPUSBDataType | grep -A 8 -i "Apple Mobile Device"
```

Linux 查看：

```bash
lsusb | grep -i 05ac
```

如果 Linux 普通用户看不到 DFU/PongoOS，检查 yigitzra1n 的 udev 规则是否
安装（`/etc/udev/rules.d/99-yigitzra1n.rules`）。

---

## 8. 常见问题排查

| 现象 | 可能原因 | 处理 |
| --- | --- | --- |
| 电脑完全不识别 DFU | 线/口/时序不对 | 换 USB-A 口和线，严格按 3-10-5 秒；macOS 看 `system_profiler` |
| `Checkmate?` / `Sending pongo image` 卡住 | USB 握手卡住 | 拔线 1 秒再插回，重新进 DFU |
| `engine_helper` 报 `pipe stalled` / `rv=9` | DFU 状态不稳定 | 重新进 DFU，换线/口，重试 1–2 次 |
| `pongo_boot.py` 找不到 ECID/pteblock | 参数或路径不对 | `--ecid` 用十进制；pteblock 选本机 `build/engine/block/*pteblock*.bin` |
| 一直停苹果 logo | 内核/SEP/启动参数不匹配 | `--verbose` 看日志；确认 hybrid_ipsw 完整；重新 DFU 后再 boot |
| 启动后回到 Recovery | 系统卷或 pteblock 不对 | 不要抹机；重新进 DFU 走 6.2–6.3 |
| 装完卡激活锁 | “查找我的 iPhone”未关/登录了别人的 Apple ID | 用原 Apple ID 激活；没有密码就走官方账户恢复，不要用绕过工具 |
| “查找我的 iPhone”灰色不可点 | 屏幕使用时间/MDM/账户限制 | 检查 4.3 节；关不掉就不要 install |
| 恢复 15.8.8 报 Error 9 | APFS 容器还是 iOS 16 布局 | 先 `./yigitzra1n.sh uninstall`，再 Finder 恢复 |
| 有蜂窝数据但打不了电话 | 通话链路/VoLTE 未打通 | 当前已知限制，不能当电话用 |
| 扬声器有声音但麦克风没输入 | 麦克风移植未完成 | 当前已知限制；录音/语音输入不可用 |

---

## 9. 回到 stock iOS 15.8.8

如果不想继续用，或者要卖机/送修：

```bash
cd <YIGITZRA1N_DIR>
./yigitzra1n.sh uninstall
```

它会重置 APFS 容器并重启到 Recovery。然后：

1. 用 Finder（macOS Catalina 及以上）或 iTunes（旧 macOS/Windows）；
2. 按住 `Option` 点“恢复 iPhone”；
3. 选择 stock iPhone 6s 15.8.8 IPSW；
4. 等待恢复完成。

或者用命令行：

```bash
idevicerestore -e iPhone_4.7_15.8.8_19H422_Restore.ipsw
```

注意：

- 不要直接把 iOS 16 的备份恢复到 15.8.8；
- 恢复前确认“查找我的 iPhone”已关闭，否则可能卡激活锁；
- 如果 Error 9 反复出现，先确认 `uninstall` 是否成功重置了 APFS。

---

## 10. 路线 B：本仓库 `DEVICE=6s` 构建器（未上机验证）

本仓库的 `build-ipsw.sh` 是从 `pwnerblu/iphonese-ios16` 的 SE 构建器扩展出来的
6s 源码级移植，产出的是一个可恢复的 IPSW。它和上面的 yigitzra1n 路线
**不是同一个东西**：

- yigitzra1n 路线：本次实际跑通，本文第 5–9 节；
- 本仓库构建器：内核/设备树/驱动移植已验证到源码和真实固件层面，但完整
  restore 尚未在 6s 实机上验证。

### 10.1 构建前提

- macOS 12 Monterey 或更新；Hackintosh 也可以；
- 至少 50GB 空闲；
- `python3` 3.9+（macOS Command Line Tools 自带）；
- IPSW 放在仓库根目录：
  - `iPhone_4.7_15.8.8_19H422_Restore.ipsw`（6s stock 基底）
  - `iPhone_4.7_P3_16.x_*_Restore.ipsw`（iPhone 8 系统卷）
  - `iPad_64bit_TouchID_ASTC_16.x_*_Restore.ipsw`（iPad 5 内核）
  - `iPhone_4.0_64bit_15.8.8_19H422_Restore.ipsw`（仅在 `AUDIO=on` 时需要）

IPSW 的具体下载链接见仓库根目录 `README.md` 的 “IPSWs needed”。

### 10.2 构建命令

```bash
chmod +x build-ipsw.sh
DEVICE=6s ./build-ipsw.sh
```

可选开关：

```bash
AUDIO=off        # 跳过音频移植，不需要 SE 15.8.8 IPSW
AUDIO=on         # 强制使用 SE 15.8.8 donor 做音频
SEP_SOURCE=j71   # 使用 iPad 5 的 j71 SEP，而不是默认 j72
```

脚本会依次做：

1. 检查 macOS 和工具链；
2. 下载/准备 `img4`、`Kernel64Patcher`、`iBootpatch2` 等；
3. 解包 6s 15.8.8、iPhone 8 16.x、iPad 16.x 的 IPSW；
4. 构建 12GB 左右的 APFS 系统卷；
5. 移植显示/触摸/充电/音频相关 kext；
6. patch 内核、DeviceTree、iBoot；
7. 生成 `iPhone_4.7_64bit_16.x_<build>_Restore.ipsw`。

### 10.3 恢复

构建完成后，用 turdus merula（`https://sep.lol`）做 tether restore。
这条路线目前**没有**在 6s 实机上完成端到端验证，失败点通常在 iBoot patch
或 SEP 握手，不在内核编辑。

如果你要的是“已经验证能进桌面”的路线，用第 5 节的 yigitzra1n，不要用
这个构建器。

---

## 11. 已知限制（务必阅读）

- **必须 tethered**：关机/断电/崩溃后不能自己启动，必须接电脑。
- **电话不可用**：本次实测蜂窝数据可用，但打不了电话。
- **麦克风不可用**：本次实测音频播放正常，但麦克风没有输入。
- **Touch ID 不可用**：SEP 仍是 15.8.8，Touch ID 不在支持范围。
- **SEP 相关服务按实验性处理**：密码、Apple Pay、受保护数据等功能即使
  部分可用，也不要当作稳定能力。
- **不要 OTA 更新**：系统更新会破坏 hybrid 布局。
- **不要“抹掉所有内容和设置”**：会破坏分区/激活状态。
- **不要 DFU 恢复**：除非你就是要回 stock 15.8.8，并且先执行 `uninstall`。
- **6s Plus 不适用**：`N66mAP` 是另一块板，不要混用 N71 文件。
- **不是日常主力机**：这是研究/实验用途，重要数据先备份。

---

## 12. 速查命令

```bash
# 环境检查
./yigitzra1n.sh doctor

# 构建 hybrid 镜像（第一次必做）
./yigitzra1n.sh prepare

# 安装到 6s（会清空数据，手机需在 15.8.8）
./yigitzra1n.sh install

# 日常 tethered 启动（先手动进 DFU）
./yigitzra1n.sh boot
./yigitzra1n.sh boot --verbose
./yigitzra1n.sh boot --sealed-ssv

# 备份/恢复 pteblock
./yigitzra1n.sh export-block
./yigitzra1n.sh import-block <file.bin>

# 维护
./yigitzra1n.sh ssh-ramdisk
./yigitzra1n.sh panic-check
./yigitzra1n.sh uninstall

# 手动启动（自动脚本失败时）
cd <YIGITZRA1N_DIR>/build/engine
DYLD_LIBRARY_PATH=../../tools/host_bin/macos-universal \
  ./bin/engine_helper -T -X -P <PTEBLOCK>

cd <YIGITZRA1N_DIR>
YIGITZRA1N_USE_IRECOVERY=0 \
YIGITZRA1N_IPSW_DIR="$PWD/build/hybrid_ipsw" \
  .venv/bin/python scripts/pongo_boot.py \
    --already-pongo --post-sep --force --verbose \
    --ecid <ECID> \
    --boot-args "rd=disk0s1s1 wdt=-1 wlan.dk=0 v3.internal=1 wlan.factory=1 skipFWValidation=1 -v"
```

---

## 13. 参考与免责声明

- yigitzra1n：`https://github.com/yigitocak0-sys/yigitzra1n`
- turdus merula：`https://sep.lol`
- checkm8：`https://github.com/axi0mX/ipwndfu`
- 本仓库的技术移植说明：[`docs/PORT_6S.md`](PORT_6S.md)
- 英文简版：[`docs/BOOT_6S.en.md`](BOOT_6S.en.md)

本文是研究记录，不提供任何保证。刷机有变砖、丢数据、激活锁和硬件损坏
风险，请自行承担。ECID、UDID、序列号等设备唯一标识不在公开文档中给出；
需要时请在你自己的机器上生成，不要使用别人的 pteblock 或激活文件。
