# iPhone 6s 上 iOS 16：把 SE 1 的路线改到 N71

## 一句话结论

`pwnerblu/iphonese-ios16` 的路线**可以套到 iPhone 6s**：它本质上是"保留本机 15.8.8 引导链 + 用 iPhone 8 的 16.x 系统卷 + 跑 iPad 5 的 16.x 内核 + 把 15.8.8 的设备驱动移植进去"。6s 与 SE 同为 A9、同一 15.8.8 构建，显示/触摸/充电/音频这一组缺的驱动完全一致；6s 另多出四个 N71 基带 kext，这版不移植，后面单列。

我已经把这个设备抽象和 6s 专用的触摸移植代码写进仓库，并在**真实固件**上把内核阶段跑通了。构建前剩下的硬前提只有一个：**你自己 6s 的 iBoot KBAG 密钥**（无法代取、无法伪造）。

## 已经改好的东西

仓库：`iphone6s-ios16-src`，分支 `n71-port`，补丁 `iphone6s-ios16-n71.patch`（可直接 `git am` 到上游 `a250c99`）。

1. `build-ipsw.sh` 支持 `DEVICE=6s`：
   - 组件名切换为 6s 的真实文件名：`kernelcache.release.n71`、`iBoot.n71/n71m`、`sep-firmware.n71/n71m`、rootfs `098-68805-067.dmg`、ramdisk `098-68700-067.dmg`；
   - 机型循环改为 `N71/N71m`，rootfs 扫描规则改为 `.*n71.*`；
   - 6s 屏幕与 iPhone 8 基础系统同为 375×667@2x，跳过 SE 的壁纸分辨率改写；
   - iBoot 改为按数组处理 n71/n71m，并从环境变量读取 KBAG；只强制要求 n71 一把，n71m 可选；
   - 脚本已设可执行位，`git am` 后可直接 `./build-ipsw.sh`；如果你的 git 没保留 mode，先 `chmod +x`；
   - 音频增加 `AUDIO=auto|on|off`，SEP 增加 `SEP_SOURCE=j72|j71`。
2. 新增 `patchsrc/mthax-n71.c`：把 iPad 内核里的触摸人格替换成 **6s 真实的 N71 双人格**（`C1F5B,1` / `C1F5B,2`），数据由 `tools/gen_touch_profile.py` 从 6s 内核提取。
3. 新增两个可复现的验证工具：`tools/verify_kernel_kexts.py`、`tools/gen_touch_profile.py`。
4. `docs/PORT_6S.md`：英文工程 runbook（证据表、前置条件、风险）。

## 在真实固件上验证过的事实

6s 15.8.8（19H422）内核与 SE 15.8.8 内核：

| 项目 | 6s `kernelcache.release.n71` | SE `kernelcache.release.iphone8b` |
| --- | --- | --- |
| 解压后大小 | 42,827,776 字节 | 42,237,952 字节 |
| Mach-O UUID | `0a1a3423-7496-33f1-9b16-d72db760dcb3` | 同一个 UUID |
| `AppleChestnutDisplayPMU` | 有，`0x7fb` | 有，同尺寸 |
| `ApplePinotLCD` | 有，`0x6ca` | 有，同尺寸 |
| `AppleSN2400Charger` | 有，`0x10c5` | 有，同尺寸 |
| `AppleCS42L71Audio` | 有，`0x2a3b` | 有，同尺寸 |
| `AppleCS35L19Amp` | 有，`0x940` | 有，同尺寸 |
| PMU | `AppleD2255PMU` | 同 |
| 触摸 | `AppleMultitouchSPIN71` | `AppleMultitouchSPIN69` |

iPad 5 16.1 内核（`kernelcache.release.ipad6f`，44,531,712 字节）里**没有**上面三个显示/充电 kext，也没有 CS42L71/CS35L19，PMU 是 `AppleD2365PMU`。所以 `kextport` 是"新增"驱动而不是替换，`pmuhax` 把 PMU 匹配改成 `pmu,d2255`。

6s 设备树 `DeviceTree.n71ap` 里同时存在 `pmu,d2255`、`multi-touch,n71`、`multi-touch,n71,2`，没有 `pmu,d2365`——与上面两个补丁的目标一致。

内核阶段实跑结果（不是推测）：

- `pmuhax` 处理 iPad 内核：成功，输出 `IONameMatch: pmu,d2255`。
- `kextport` 用 **6s 内核做 donor**：成功，三个 kext 全部完成重定位并写入，输出内核 44,531,712 字节。
- `audioport` 用 6s 内核做 donor：被拒绝（`Donor kernel does not match the profiled SE 15.8.8 kernel`），这是预期的，profile 只绑 SE。
- `mthax-n71`：成功，替换后内核里 `multi-touch,n71` 出现 2 次、`C1,J72` 消失。

## 本轮自检发现并修掉的问题

1. `patchsrc/mthax-n71.c` 头部还写着旧的 `mthax` 用法和 `-Werror` 编译命令，实际源码是 `mthax-n71 <input> <output>`，已改正。
2. KBAG 校验原来写 `96–128` 位十六进制，但 `img4 -k` 实际要 48 字节（96 位）；已收紧为**只接受 96 位**，避免拿到错误长度后到解密阶段才炸。
3. `AUDIO=on` 但目录里没有 SE 15.8.8 IPSW 时，原来要到音频阶段才失败；已提前到参数检查阶段直接报错。
4. `AUDIO` 传非法值（比如 `AUDIO=ON`）原来会被当成 `off` 静默继续；已加枚举校验。
5. `build-ipsw.sh` 原来没有可执行位，README 却写 `./build-ipsw.sh`；已设 755，并在补丁里保留 mode。
6. 原来强迫同时提供 `N71_IBOOT_KBAG` 和 `N71M_IBOOT_KBAG`，但这条构建只替换 n71 内核；已改为**只强制 n71**，n71m 可选，不填时保持原样。
7. `SEP_SOURCE` 传非法值原来不会报错；已加 `j72|j71` 校验。
8. 英文文档里"6s 与 SE 缺的驱动集合完全一致"不准确——6s 多出四个 N71 基带 kext；已改成"显示/触摸/充电/音频一致，基带另算"，并明确写"这版蜂窝基本不可用"。
9. 实测 iPhone 8 16.1 系统卷里没有 N71 相机/jetsam 资源，真正来源是 6s 15.8.8 系统卷的 `.*n71.*` 扫描；已在文档里写清，避免有人把这条扫描删掉。6s 卷里的 `N71`/`N71m` 相机配置、两个 jetsam plist、BCM4350 Wi-Fi 固件都已核对存在。

## 怎么用

```bash
DEVICE=6s \
N71_IBOOT_KBAG=<你自己的 n71 iBoot 密钥，96 位十六进制> \
./build-ipsw.sh
```

可选：

```bash
AUDIO=off        # 完全跳过音频移植，也不需要 SE 的 15.8.8 IPSW
AUDIO=on         # 强制用 SE 15.8.8 内核做音频 donor
SEP_SOURCE=j71   # 改用 iPad 5 的 j71t/j71s SEP（默认 j72，SE 项目验证过的组合）
```

需要放在脚本目录的固件：6s 15.8.8、iPhone 8 16.x、iPad 5 16.x；只有 `AUDIO=on` 才需要 SE 15.8.8。

## 构建机是 macOS 12 也可以

可以。脚本只依赖 `hdiutil`、`asr`、`plutil` 和 Xcode Command Line Tools 自带的 `python3`，这些在 Monterey 都齐：

- `python3` 需要 ≥ 3.9（CLT 自带的就是 3.9，`audioport.py` 已按 3.9 语法验证）；脚本启动时会检查，低于 3.9 直接报错。
- 已去掉 `plutil -expect` 依赖（部分旧版本不认这个参数），改用普通 `-extract` + 退出码判断。
- 下载的工具（img4/ldid/trustcache/Kernel64Patcher）都是 x86_64 Mach-O，Intel 黑苹果可直接跑；Apple Silicon 走 Rosetta 或对应 arm64 版本。
- 脚本启动时会检查 `sw_vers`，低于 12 只警告不阻断。

macOS 12 上唯一要自己确认的是黑苹果的 USB 稳定性和 APFS 挂载正常——构建过程要反复 `hdiutil attach/detach` 大镜像。

## 还缺什么 / 不要误解

1. **iBoot KBAG 密钥是硬阻塞，但只需要 n71 一把。** 这条构建只替换 n71 内核，目标是 4.7 英寸 6s；`iBoot.n71` 是加密的，`iBootpatch2 -R` 必须先解密。密钥与设备和构建绑定，只能从你自己的 6s（15.8.8 + checkm8 解密流程）导出。`N71M_IBOOT_KBAG` 可选，不填时 n71m 的 iBoot 保持原样（6s Plus 不是这条构建的目标）。脚本没拿到 n71 密钥会直接退出，不会生成一个刷了必砖的包。
2. **没有整机验证。** 内核阶段全部在真实固件上跑通，但 tether restore（iBoot 补丁、SEP 握手）没有真机验证，下一个失败点会在这里。
3. **音频是"借用"的。** 6s 内核里的 CS42L71/CS35L19 与 SE 同尺寸同驱动，但地址不同；现有 profile 只认 SE 内核。`AUDIO=auto` 会在检测到 SE 15.8.8 时用 SE 内核做 donor（同一套驱动代码），否则跳过。这条路径在 6s 上未验证，可能无声或路由不对。
4. **SEP 仍是猜。** 默认沿用 SE 项目的 iPad 6 `j72t/j72s`（在 SE 上验证过 SEP/Touch ID 可用）；6s 上可先试 `j72`，不行再 `SEP_SOURCE=j71`（iPad 5，A9 原生）。
5. **基带这版基本不可用（不是"未验证"）。** iPad 16.1 内核里只有 `AppleBasebandN61`，SE 正好能用；6s 需要的是 `AppleBasebandN71` + `AppleBasebandPCI` + `AppleBasebandPCIMAVControl` + `AppleBasebandPCIMAVPDP`，这四个 kext 在 iPad 内核里都不存在，`kextport` 也只移植三个显示/充电 kext。所以这版 6s 预计无蜂窝信号，要等 N71 基带栈单独移植。
6. **相机和 jetsam 配置来自 6s 自己的 15.8.8 系统卷。** 实测 iPhone 8 16.1 系统卷里只有 `D20/D201` 的相机目录和 jetsam plist，没有 N71；脚本靠 `find -iregex '.*n71.*'` 把 6s 15.8.8 rootfs 里的 `CMCapture.framework/N71`、`N71m` 和 `com.apple.jetsamproperties.N71*.plist` 扫进 16.x。所以这条扫描不能删，也不能改成别的字符串。已在 6s 15.8.8 系统卷里核对：`N71`、`N71m` 两个目录都含 `AVCaptureSession.plist` + `CameraSetup.plist`，两个 `com.apple.jetsamproperties.N71*.plist` 都在，BCM4350 的 Wi-Fi 固件 `C-4350__s-C5` 也在。
7. **16.6 也验证过触摸路径。** iPad 16.6 内核仍有 `AppleMultitouchSPIC1F15`、`AppleD2365PMU`，`mthax-n71` 在 16.6 内核上实跑通过，不是只对 16.1 有效。
8. 触摸只装了人格元数据，外部 mtprops/固件文件仍需另行提供（`mthax` 原本就会提示）。
9. 这类移植的通病照旧：不能设密码、不能 OTA、每次开机要电脑 tether。

## 补丁怎么打

```bash
git clone https://github.com/pwnerblu/iphonese-ios16
cd iphonese-ios16
git am /path/to/iphone6s-ios16-n71.patch
chmod +x build-ipsw.sh   # 补丁已带 755，这行只是兜底
```

已在干净的上游 `a250c99` 上验证 `git am` 成功、`mthax-n71.c` 可编译、可在真实内核上运行。
