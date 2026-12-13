# iPhone 6s iOS 16.1 文件审计与刷机方案

- 生成时间：2026-12-12
- 审计环境：Linux 云主机 `vm`
- 目标设备：iPhone8,1（N71/N71m），iOS 16.1 / 20B82
- 重要限制：iMac 当前不在可执行环境列表，Mac 侧的 IPSW、turdus、shcblock 和构建产物本轮**无法重新读取或计算哈希**；相关结论来自此前在 Mac 上的实测记录，已逐条标注“此前实测”。

## 0. 结论

1. **VM 侧源码、补丁、部署包本身是通的**：补丁能干净应用到上游 `a250c99`，`bash -n` 和 Python 编译通过，部署 zip/tar 完整，仓库 tar 的 HEAD 与 VM 仓库一致。
2. **Mac 侧最终 IPSW 此前通过了结构与关键内容检查**：`unzip -t`、`turdus_merula --ipsw-info`、iBoot 版本/大小、内核字符串、rootfs 16.1 标识、SEP 哈希都验过；但本轮无法复核，不能把“此前通过”当成“现在仍然通过”。
3. **真正卡住的是刷机链路，不是文件下载**：多次 restore 都在 KPF 打出 `Booting` 后约 8 秒掉回 Recovery，报 `Device failed to enter restore mode`。系统卷尚未写入成功，iOS 16.1 没有启动。
4. **最可疑的是 6s 内核补丁链**，顺序为 `pmuhax → kextport → mthax-n71 → Kernel64Patcher`。这四步里前三步是 6s 专用、从未在真机验证过；第四步是通用 AMFI 补丁，也可能与 16.1 不匹配。其次是 iBoot 补丁、SEP 组合和 `RestoreTrustCache` 不匹配。
5. **不建议继续盲目重刷**。下一步应该做“控制变量 + 内核阶梯”：先用不含任何 6s 内核补丁的 V0 包确认引导链，再逐级加补丁，第一处失败就是根因。这样比反复试 j71/j72、换线、换端口更有信息量。

## 1. 审计范围

### 1.1 本轮实际能读到的

- VM 仓库：`<VM_WORKDIR>/iphone6s-ios16-src`
- 交付补丁：`iphone6s-ios16-n71.patch`
- 中文说明：`iPhone6s-iOS16-N71移植说明.md`
- 内核验证记录：`n71-kernel-verification.txt`
- 免密码部署包：`ios16-6s-macos-deploy/`、`ios16-6s-macos-deploy.zip`
- 早期审计/说明：`n71-port-audit.txt`、`PORT_N71.md`、`iPhone6s-iOS16-移植改动说明.md`

### 1.2 本轮读不到的

- Mac 工作目录：`<MAC_WORKDIR>`
- Mac 仓库和 `finish-build.sh`
- 三个 IPSW、`work/` 构建产物、turdus 日志、shcblock
- 设备当前 USB 状态

因此，下面的“Mac 侧”结论都写成“此前实测”，不是本轮复核。

配套脚本：`audit-6s-ipsw.sh`（macOS，只读）。它不会 pwn、不会 restore、不会挂载或修改设备，只读取仓库、IPSW、turdus、shcblock 和日志，输出一份 Markdown 审计报告。等 iMac 重新连上后先跑它，再决定是否做 V0。

## 2. 逐项审计

### A. 源码、补丁、部署包（VM 侧，本轮可复核）

| 编号 | 检查项 | 结果 | 证据 / 影响 |
|---|---|---|---|
| A1 | 仓库分支与 HEAD | 通过 | `n71-port`，HEAD `c90ad32`，工作区干净 |
| A2 | 提交范围 | 通过 | 基于上游 `a250c99`，3 个 commit，6 个文件，930 insertions / 35 deletions |
| A3 | 交付补丁可应用性 | 通过 | `git am` 到干净 `a250c99` 后 HEAD `7a928f0`，树与 `n71-port` 完全一致 |
| A4 | 补丁完整性 | 通过 | `iphone6s-ios16-n71.patch` 67,679 字节，SHA256 `0d0456b5…12d5a` |
| A5 | `build-ipsw.sh` 语法 | 通过 | `bash -n` 无报错 |
| A6 | Python 工具语法 | 通过 | `verify_kernel_kexts.py`、`gen_touch_profile.py` 均通过 `py_compile` |
| A7 | `mthax-n71.c` 编译 | 通过但有警告 | Mac clang 构建通过并在真实内核上运行；Linux gcc `-Wall -Wextra` 有 11 个 `-Wmisleading-indentation`，属代码风格，不是功能错误 |
| A8 | 部署 zip 完整性 | 通过 | `unzip -t`：No errors；1,163,606 字节，SHA256 `b9e36a54…f27a5` |
| A9 | 部署 tar 完整性 | 通过 | `tar tzf` 正常；`repo.tar.gz` 1,131,951 字节；解出的 `build-ipsw.sh` 哈希与 VM 仓库一致；HEAD `c90ad32` |
| A10 | 部署包与仓库一致性 | 通过 | zip 内补丁哈希与仓库补丁一致；tar 内仓库 HEAD 一致 |
| A11 | 文档与脚本一致性 | **不一致** | 文档仍说“N71 KBAG 必须自己导出、是硬阻塞”，但 Mac 实际构建已内置公开 N71/N71m 19H422 密钥；文档默认 SEP j72，实际最终用 j71；文档默认 AUDIO auto，实际用 off |
| A12 | 构建可复现性 | **不合格** | 关键差异见第 3.2 节：`finish-build.sh` 未入库、公开密钥未入库、默认值不一致、`work` 被删除 |
| A13 | `mthax-n71.c` 逻辑 | 未发现确定性 bug | 解析器有边界检查、ID/IDREF 校验、容量检查；但代码密集，建议只在有真实内核样本时改，不要盲改 |
| A14 | `verify_kernel_kexts.py` | 可用，缺少边界检查 | `kext_code()` 按 `_PrelinkExecutableLoadAddr/Size` 切片，没有检查 offset/size 是否越界；异常内核会得到空/短哈希，不会报错 |

### B. Mac 构建产物（此前实测，本轮无法复核）

| 编号 | 检查项 | 结果 | 证据 / 影响 |
|---|---|---|---|
| B1 | 原始最终 IPSW 大小 | 通过（此前） | `iPhone_4.7_64bit_16.1_20B82_Restore.ipsw` 5,733,268,107 字节（5.34 GiB） |
| B2 | 原始最终 IPSW SHA256 | 通过（此前） | `5b9f3b382de56f17e27b5b3d9df12712c5d388e942a87ba2517c9811ac82af5f` |
| B3 | IPSW ZIP 结构 | 通过（此前） | 48 个条目，`unzip -t` 通过 |
| B4 | turdus 识别 | 通过（此前） | `Product Version: 16.1 Build: 20B82`，`Supported Product Types: iPhone8,1`，n71ap/n71map 两组 identity |
| B5 | iBoot N71 | 通过（此前） | 451,567 字节；解密后 451,536；`iBoot-7459.140.15`；首字节 `00 00 00 90` |
| B6 | iBoot N71m | 通过（此前） | 446,415 字节；解密后 446,384；`iBoot-7459.140.15` |
| B7 | 内核 raw | 通过（此前） | 44,531,712 字节；含 `pmu,d2255`、`C1F5B`、`C1,N71`、`AppleChestnutDisplayPMU`、`ApplePinotLCD`、`AppleSN2400Charger`；`AppleCS42L71Audio` 不存在（AUDIO=off），`AppleBasebandN71` 不存在 |
| B8 | rootfs 版本 | 通过（此前） | `SystemVersion.plist` 为 16.1/20B82；`usr/libexec/backboardd` 1,146,800 字节；`H6ISPServices.framework`、`AGXMetalA9.bundle` 存在；Cryptex OS/App 约 1,455/850 个文件 |
| B9 | SEP（原始 IPSW） | 通过（此前） | 原始 IPSW 用 j72；`sep-firmware.n71` 哈希与 iPad 5 16.1 的 `sep-firmware.j72t` 完全一致 |
| B10 | SEP（j71 版） | 通过（此前） | `j71_Restore.ipsw` 用 j71t/j71s；`--ipsw-info` 正常；但 **SHA256 未记录** |
| B11 | stock iBoot 测试版 | 已生成，未完成测试 | `j71_stockiboot.ipsw` 5.3 GiB，SHA256 `f054764f…e4e5d`；只替换了 n71/n71m iBoot 为 stock 15.8.8 |
| B12 | RestoreTrustCache | **高风险** | 仍是 stock 6s 的 5,173 字节；iPad 5 16.1 的对应文件是 5,525 字节。恢复 ramdisk 已换成 iPad 16.1，但信任缓存没跟着换 |
| B13 | Restore.plist / BuildNumber | **高风险** | `Restore.plist` 仍是 stock 15.8.8；`BuildManifest` 各 identity 的 `Info.BuildNumber` 仍是 19H422；顶层 ProductVersion/Build 已被改成 16.1/20B82 |
| B14 | 构建痕迹 | **缺失** | `build-ipsw.sh` 末尾 `rm -rf work`，`kernel.diff`、`trustcache.raw`、`ramdisk.raw` 等调试产物全被删除；现在无法做“失败内核 vs 成功内核”的逐字节对比 |

### C. 刷机日志（此前实测）

| 编号 | 检查项 | 结果 | 说明 |
|---|---|---|---|
| C1 | 进入 pwned DFU | 通过 | `turdusra1n -D`，日志 `Detected pwned DFU mode device`，serial 含 `PWND:[yolo]` |
| C2 | 抓 shcblock | 通过 | 288 字节；j71 版重新抓取后保存为 `block/<ECID>-iPhone8,1-16.1-restore-shcblock2.bin` 和 `block/shcblock-j71-fresh.bin` |
| C3 | j72 + 旧 shcblock | 失败 | iBEC/Pongo/SEPROM/KPF `Booting` 后掉回 Recovery；`Device failed to enter restore mode` |
| C4 | j71 + 旧 shcblock | 失败 | 同上 |
| C5 | j71 + 新 shcblock | 失败 | 两阶段：先抓 j71 shcblock，再 Erase restore；仍在 `Booting` 后掉回 Recovery |
| C6 | Update 变体 | 失败 | `--variant 'Customer Upgrade Install (IPSW)'` 同样失败，排除“只是 ramdisk 变体选错” |
| C7 | stock iBoot 测试 | 未完成 | 设备掉 USB；重进 DFU 后 `turdusra1n -D` 首次 `STAGE_SETUP failed`，重试成功 pwn，但 restore 未继续 |
| C8 | 失败后的 recovery 环境 | 已读取 | `boot-args=rd=md0 nand-enable-reformat=1 -progress`；`boot-command=fsboot`；`bootmode=fsboot`；`panic-log` 为空 |
| C9 | SEP 报错 | 未出现 USB transfer error | turdus 只在 USB 传输错误时打 `maybe SEPROM pwn fail?`；本次没有，说明 SEPROM 阶段至少没有报 USB 失败，但不能证明 SEP 完全正确 |

## 3. 关键问题

### 3.1 P0：restore 在 KPF `Booting` 后立即掉回 Recovery

现象很明确：

- turdus 已经发送 `RestoreRamDisk`、`RestoreKernelCache`、`RestoreSEP`；
- PongoOS/KPF 打出 `Booting`；
- 约 8 秒后设备以 Recovery 模式重新枚举；
- turdus 报 `Device failed to enter restore mode. Device reconnected in Recovery mode, most likely image personalization failed.`；
- `panic-log` 为空；`--enable-serial` 没有拿到内核串口日志。

这个时间点太早，不像 `restored_external` 跑到一半失败，更像**内核刚跳进去就 panic / 复位**，或者 iBoot 根本没把恢复 ramdisk 当作启动目标。系统卷已经被 erase 流程清掉，所以失败后只能回 Recovery。

按可疑度排序：

1. **6s 内核补丁链**：`pmuhax` 的 hook 地址、`kextport` 的段布局、`mthax-n71` 的 prelink XML 重写、`Kernel64Patcher -e -h` 的 AMFI 补丁，任何一处不匹配都可能早期 panic。验证记录自己写着 “Hardware testing pending / Hardware validation pending”。
2. **iBoot 补丁**：`iBootpatch2 -R` 在 N71 15.8.8 上打印成功，但它是按 pattern 找位置的；N71 与 SE 的 iBoot 构建不同，可能补到了“看起来对、实际不对”的位置。
3. **SEP 组合**：j72/j71 都失败，说明“SEP 是唯一根因”的可能性下降；但 SEPROM exploit 假成功、shcblock 与镜像/会话不匹配仍可能。
4. **RestoreTrustCache 不匹配**：恢复 ramdisk 换成 iPad 16.1，信任缓存仍是 6s stock；如果 `restored_external` 被 AMFI 杀掉，也会复位。上游 SE 也这样且能工作，所以不能直接判定，但值得做一个 V0c 控制包。
5. **Restore.plist / BuildNumber 仍旧**：`restored_external` 可能在更晚阶段读它；与“8 秒复位”时间点不完全吻合，但属于低成本可排除项。

### 3.2 P1：构建不可复现，实际构建和仓库脚本不是一回事

这是文件审计里最确定的问题。Mac 上真正跑通的构建，和仓库里的 `build-ipsw.sh` 有这些差异：

| 差异 | 仓库脚本 | Mac 实际构建 | 影响 |
|---|---|---|---|
| iBoot 密钥 | 6s profile 强制要求 `N71_IBOOT_KBAG` 环境变量 | 公开 N71/N71m 19H422 密钥已内置（`finish-build.sh`） | 新用户按 README 会被“硬阻塞”吓住；实际不需要自己导出 |
| SEP 默认 | `SEP_SOURCE=j72` | 最终用 `j71` | 默认构建出的 IPSW 和实测 IPSW 不是同一个 |
| 音频默认 | `AUDIO=auto` | `AUDIO=off` | 如果目录里刚好有 SE 15.8.8 IPSW，会自动打开未验证的音频移植 |
| 版本选择 | `read -p` 交互 | `IOS_VERSION=16.1` 非交互 | 远程/无人值守构建会卡在提示 |
| rootfs 复制 | `sudo rsync -a rootfs16base/ rootfs16` | `ditto` + `tmp3clean` | 之前的 `rsync` 被中断，`rootfs16` 只复制了一部分，直接导致 `backboardd` 找不到 |
| 解包 | `unzip` 不带 `-o` | `unzip -o` / 干净目录 | 旧 `tmp3` 被截断成 1.9GB，就是覆盖提示/中断造成的 |
| 构建痕迹 | 末尾 `rm -rf work` | 也删除，但曾保留过部分 | 失败后无法对比内核 diff、trustcache、ramdisk |
| 收尾脚本 | 无 | `finish-build.sh` 未入库 | 别人无法复现同一个 SHA |

结论：**当前仓库能“打出包”，但不能保证打出和 Mac 上同一个包**。在定位刷机根因之前，先不要把构建脚本大改；但下一轮正式重建前，应该把上面这些差异收敛掉。

### 3.3 P1：RestoreTrustCache 与恢复 ramdisk 的来源不一致

- 自定义 IPSW 的 Erase identity 使用 `098-68700-067.dmg`，102,760,481 字节，内容来自 iPad 5 16.1 的 APFS 恢复 ramdisk，并 patch 了 `restored_external`。
- `RestoreTrustCache` 仍是 stock 6s 15.8.8 的 5,173 字节。
- iPad 5 16.1 的对应 trustcache 是 5,525 字节。

如果 `restored_external` 的 ad-hoc CDHash 不在信任缓存里，AMFI 可能在它启动时直接杀掉，表现就是“内核起来了，但恢复程序没跑起来，设备复位”。上游 SE 项目没有替换这个文件且能工作，所以它不是“必然根因”；但 6s 的 ramdisk/SEP 组合不同，值得用一个 V0c 包单独排除。

> 上游 SE README 把 SEP、Touch ID 列入 “What works”，可作为“同路线在 SE 上能过 SEP/恢复”的参考：<https://github.com/pwnerblu/iphonese-ios16>。这不代表 6s 也能过，只说明 trustcache 不必然是根因。

### 3.4 P2：文档与交付物已经过时

`iPhone6s-iOS16-N71移植说明.md`、`README.md`、`README-部署.md` 仍在说：

- “N71 KBAG 是硬阻塞，只能从自己的 6s 导出”；
- “SEP 默认 j72，失败再试 j71”；
- “保留本机 15.8.8 的恢复 ramdisk”。

这三条与 Mac 实际构建不一致：

- 公开 19H422 密钥已经能解密 n71/n71m iBoot；
- 最终镜像是 j71；
- 恢复 ramdisk 实际已换成 iPad 5 16.1 的 APFS ramdisk，只保留了 iBSS/iBEC/iBoot/DeviceTree 这条 15.8.8 引导链。

这不是刷机失败的直接原因，但会误导下一次构建。

### 3.5 P2：`mthax-n71.c` 的 11 个 gcc 警告

警告都是 `-Wmisleading-indentation`，来自密集的单行 `if`/`for`。Mac 用 clang 构建通过，并且已经在真实 16.1/16.6 内核上跑出预期结果（`multi-touch,n71` 出现 2 次、`C1,J72` 消失），所以**不是当前刷机失败的证据**。在根因未定位前，不建议为了“消警告”重写这个解析器；等内核阶梯定位到 `mthax` 再改。

## 4. 剩余工作与方案

### 4.1 总览

| 阶段 | 工作 | 预计时间 | 成功判据 |
|---|---|---|---|
| 0 | 重新连上 iMac，跑审计脚本，确认设备/USB/电量 | 10 分钟 | 能读到 Mac 文件和设备 USB 模式 |
| 1 | 做 V0/V0b 控制包，确认引导链 | 30–60 分钟 | 日志出现 `Entered restore mode`，设备不再 8 秒复位 |
| 2 | 做 V1–V4 内核阶梯，定位第一处失败 | 60–90 分钟 | 找到具体是哪一步补丁导致复位 |
| 3 | 修复根因，重建最终 IPSW，校验 SHA | 30–60 分钟 | `unzip -t`、`--ipsw-info`、内核字符串、SEP/trustcache 全部通过 |
| 4 | Erase restore，抓 post-restore shcblock/pteblock，tether boot | 20–40 分钟 | iOS 16.1 出现锁屏；触摸/显示可用 |

单次 restore 大约 8–15 分钟（5.3GB IPSW + baseband 下载 + KPF）。如果只换内核、不重建 rootfs，每轮可以压到 10 分钟左右；如果每次都全量重建，时间会翻倍。

### 4.2 方案 A（首选）：控制变量 + 内核阶梯

核心思想：**不要一上来就用最终内核**。先用“去掉 6s 内核补丁”的包确认 iBoot/SEP/ramdisk/USB 这条链是通的，再逐级加补丁。

如果时间紧，先做**三点 bisect**，不要一上来就跑五轮：

| 变体 | 内核内容 | 目的 | 判读 |
|---|---|---|---|
| V0 | iPad 5 16.1 **stock 内核**，不加 pmuhax/kextport/mthax/Kernel64Patcher | 确认引导链、SEP、ramdisk、iBoot 是否能把设备带进 restore mode | V0 失败 → 问题在引导链，不在 6s 内核补丁，转方案 C |
| V1 | **完整上游 SE 补丁链**：pmuhax + kextport（用 6s donor 的显示/充电 kext）+ **SE 的 `mthax`** + Kernel64Patcher | 这是“最接近已在 SE 上验证过的内核”，只把 donor 换成 6s | V0 过、V1 失败 → 问题在 6s donor 的 kextport（或 pmuhax/Kernel64Patcher 与 6s 的组合），进入下面的细粒度拆分 |
| V2 | V1 把 `mthax` 换成 **`mthax-n71`**，即当前最终内核 | 单独验证 N71 触摸 prelink 重写 | V1 过、V2 失败 → 根因就是 `mthax-n71` |

三点 bisect 的结论很直接：

- **V0 失败**：6s 内核补丁不是主因；先查 iBoot/SEP/ramdisk/USB/trustcache。
- **V0 过、V1 失败**：6s donor 的 `kextport` 或上游链在 N71 上不兼容；把 V1 拆成 pmuhax → kextport → Kernel64Patcher 三段。
- **V1 过、V2 失败**：`mthax-n71` 是根因；检查 prelink XML 的 ID/IDREF、容量、外部 mtprops/firmware。
- **V2 过**：当前最终内核不是问题，转去查 `RestoreTrustCache`/`Restore.plist`/正式 Erase 流程。

如果三点 bisect 还不足，再用下面的细粒度阶梯：

| 变体 | 内核内容 | 目的 | 预期 |
|---|---|---|---|
| V0 | iPad 5 16.1 **stock 内核**，不加 pmuhax/kextport/mthax/Kernel64Patcher | 确认引导链、SEP、ramdisk、iBoot 是否能把设备带进 restore mode | 可能黑屏/无触摸，但 USB 应停在 restore；如果仍在 `Booting` 后复位，问题不在 6s 补丁 |
| V0b | **stock 6s 15.8.8 内核** + stock 15.8.8 恢复 ramdisk，iBoot/SEP 不变 | 区分“iPad 内核/ramdisk 不匹配”与“iBoot/SEP 不匹配” | 如果 V0b 能进 restore，V0 失败说明 iPad 内核/ramdisk 组合有问题 |
| V0c | V0 + iPad 5 16.1 的 `RestoreTrustCache` | 排除信任缓存杀 `restored_external` | 如果 V0c 通过、V0 失败，根因就是 trustcache |
| V0d | V0 + `Restore.plist`/BuildNumber 改成 16.1/20B82 | 排除恢复程序读旧版本信息 | 低成本，可放在 V0 之后 |
| V1 | V0 + `pmuhax` | 单独验证 PMU hook | 第一处失败就是 pmuhax |
| V2 | V1 + `kextport`（三个 kext 一起） | 验证段布局/重定位 | 失败则再把三个 kext 拆开 |
| V3 | V2 + `mthax-n71` | 验证 prelink XML 重写 | 失败则检查 ID/IDREF、容量、外部 mtprops |
| V4 | V3 + `Kernel64Patcher -e -h` | 当前最终内核 | 如果只有 V4 失败，考虑去掉它，改用完整 trustcache + `KPlooshFinder` 备选 |

执行顺序：

1. 先做 V0，用 `--variant 'Customer Upgrade Install (IPSW)'`（Update，非破坏）跑。只要设备能稳定停在 restore、日志不再报 `Device failed to enter restore mode`，就算 V0 通过；不要求它真的刷完。
2. V0 不通过，做 V0b；V0b 也不通过，说明问题在 iBoot/SEP/USB，不在 6s 内核补丁，转入方案 C。
3. V0 通过，按 V1→V2→V3→V4 逐级加；**第一处失败就是根因**，不要继续往上叠。
4. 找到最小可用变体后，再用 Erase 变体正式刷；刷完抓 post-restore shcblock/pteblock，`turdusra1n -TP` tether boot。

### 4.3 方案 B（并行）：构建收敛

在等设备/等 Mac 的时候，把 3.2 的差异收敛掉，保证下一次构建和实测包一致：

- 6s profile 内置公开 N71/N71m 19H422 密钥，`N71_IBOOT_KBAG` 只作为覆盖项；
- 6s 默认 `SEP_SOURCE=j71`，`AUDIO=off`；
- 支持 `IOS_VERSION=16.1` 非交互选择；
- `unzip -o`，rootfs 复制改 `ditto` 并检查 `usr/libexec/backboardd`、`bin`、`sbin`、`private`、`System/Library/CoreServices` 是否存在；
- `KEEP_WORK=1` 保留 `kernel.patch4`、`kernel.diff`、`trustcache.raw`、`ramdisk.raw`；
- 构建末尾自动 `unzip -t`、算 SHA256、调用 `turdus_merula --ipsw-info`（如果存在）；
- 把 `finish-build.sh` 的差异并回主脚本，或至少入库并注明用途；
- 更新三份文档的 KBAG/SEP/ramdisk 表述。

这些改动不影响当前设备，但能让“下一次重建”有可比性。

### 4.4 方案 C（兜底）：如果 V0/V0b 都失败

说明问题不在 6s 内核补丁，而在引导链。按这个顺序排查：

1. **SEP**：用 j71 原生 SEP；每次换 IPSW 后重新 `--get-shcblock`，抓完彻底断电/重插，再进 DFU；不要在 j71 镜像上复用 j72 的 shcblock。
2. **iBoot**：对比 N71 和 SE 的 `iBootpatch2 -R` 输出；如果 N71 的 patch 命中位置/输出与 SE 不一致，考虑换 `iBootpatch2` 版本或改 patch 策略。
3. **USB/供电**：直插 Mac 机身 USB 口，不用 hub；换一根能传数据的线；关掉 Mac 睡眠；4GB 内存的 iMac 在 restore 时不要开其他大程序。
4. **串口/panic**：`--enable-serial` 没有输出，说明这条线拿不到内核日志；如果条件允许，用 DCSD/串口线，或者在 iBoot 里加 `debug=0x144 keepsyms=1` 后重试，至少确认是不是 panic。
5. **换主机**：如果 Mac 的 USB 栈/供电可疑，用另一台 Mac 或 Linux + turdus 试同一 IPSW，排除主机因素。

### 4.5 成功/失败判据

**控制包成功：**

- turdus 日志出现 `Entered restore mode`，或设备保持 restore 模式不再 8 秒复位；
- 不再出现 `Device failed to enter restore mode`；
- 不要求屏幕有显示（V0 是 iPad 内核，可能黑屏），以 USB/日志为准。

**正式刷机成功：**

- `restored_external` 跑完，设备自动重启；
- 重新进 DFU 后能抓 post-restore shcblock/pteblock；
- `turdusra1n -TP` 后出现 iOS 16.1 锁屏；
- 触摸、显示、充电至少一项可用；基带预计不可用（未移植 N71 基带栈）。

**失败判据：**

- 仍在 KPF `Booting` 后约 8 秒回 Recovery；
- `panic-log` 为空、无串口输出；
- 设备 USB 消失/重新枚举。

## 5. 建议的代码修复（按优先级）

| 优先级 | 文件 | 修复 | 风险 |
|---|---|---|---|
| P1 | `build-ipsw.sh` | 6s 内置公开密钥，环境变量改为覆盖 | 低；密钥只对 19H422 有效，需注释 |
| P1 | `build-ipsw.sh` | 6s 默认 `SEP_SOURCE=j71`、`AUDIO=off` | 低；与实测包一致 |
| P1 | `build-ipsw.sh` | `IOS_VERSION` 非交互选择 | 低 |
| P1 | `build-ipsw.sh` | rootfs 复制改 `ditto` + 关键目录校验 | 中；需在 macOS 上验证 `ditto` 返回码 |
| P1 | `build-ipsw.sh` | `unzip -o`；`KEEP_WORK=1` | 低 |
| P2 | `build-ipsw.sh` | 构建末尾自动校验 IPSW/SHA/`--ipsw-info` | 低 |
| P2 | `README.md`、`docs/PORT_6S.md`、中文说明、部署 README | 更新 KBAG/SEP/ramdisk 表述 | 低 |
| P2 | `finish-build.sh` | 入库或并回主脚本 | 中；需要和主脚本去重 |
| P3 | `patchsrc/mthax-n71.c` | 消 11 个缩进警告 | 低；但根因未定位前不建议动 |
| P3 | `tools/verify_kernel_kexts.py` | 加 offset/size 边界检查 | 低 |

## 6. 现在到底还剩什么

按“离 iOS 16.1 锁屏还有多远”算：

1. **还没证明引导链能进 restore mode**。这是第一道门；V0/V0b 就是为它设计的。
2. **还没定位 6s 内核补丁链的哪一步导致复位**。这是第二道门；V1–V4 阶梯。
3. **还没完成一次 Erase restore**。这是第三道门；前两道过了才做。
4. **还没抓 post-restore shcblock/pteblock，也没 tether boot**。这是第四道门；restore 成功后才有意义。
5. **还没验证触摸/显示/充电/基带**。这是第五道门；即使开机，6s 这版也预计无蜂窝。

所以“刷机还剩什么工作”不是“再点一次开始”，而是：**先做控制包，再定位内核补丁，再正式刷，再 tether boot**。在根因未定位前重复 restore，只会重复同一个 8 秒复位。

## 7. 附录：关键哈希与路径

### 7.1 VM 侧

- 仓库：`<VM_WORKDIR>/iphone6s-ios16-src`
- HEAD：`c90ad32`（`n71-port`）
- 补丁：`iphone6s-ios16-n71.patch`，67,679 字节，SHA256 `0d0456b567c048abbf1c23fdc5fc0d5120f80a0f1dcd10b0b296092e98412d5a`
- 中文说明：`iPhone6s-iOS16-N71移植说明.md`，SHA256 `814d63c0c578942d58694141d2900da22396b724fd0b7289df816b88e23df41a`
- 内核验证记录：`n71-kernel-verification.txt`，SHA256 `fc9b3efdf9fe85c351f4a8b8dfabef84dc071dd6d932e0250f822734ff68e5c5`
- 部署 zip：`ios16-6s-macos-deploy.zip`，1,163,606 字节，SHA256 `b9e36a545fbf5df36ea7664a1a8b0c9872376be8d693b1081100bbf493df27a5`

### 7.2 Mac 侧（此前实测）

- 原始 IPSW：`iPhone_4.7_64bit_16.1_20B82_Restore.ipsw`，5,733,268,107 字节，SHA256 `5b9f3b382de56f17e27b5b3d9df12712c5d388e942a87ba2517c9811ac82af5f`
- j71 IPSW：`iPhone_4.7_64bit_16.1_20B82_j71_Restore.ipsw`，约 5.3 GiB；SHA256 未记录
- stock iBoot 测试版：`iPhone_4.7_64bit_16.1_20B82_j71_stockiboot.ipsw`，5.3 GiB，SHA256 `f054764fa129a5f44aff26515a34edb7ba38bf5a05e6acebce2a8e0db7ae4e5d`
- turdus：`<MAC_WORKDIR>/turdus/app`
- 新 shcblock：`block/<ECID>-iPhone8,1-16.1-restore-shcblock2.bin`（288 字节）、`block/shcblock-j71-fresh.bin`
- 构建日志：`/tmp/ask-build.log`
- restore 日志：`/tmp/turdus-final-j71.log`、`/tmp/turdus-two-stage.log`、`turdus/app/restore_*.log`

### 7.3 设备模式

- 正常：USB `0x12a8` / 4776
- Recovery：`0x1281` / 4737
- DFU：`0x1227` / 4647
- PongoOS：`0x4141` / 16705

## 8. 声明

这份报告是“文件审计 + 刷机方案”，不是“已经刷成功”的结论。6s 的 iOS 16.1 移植目前仍是 bring-up 阶段；在 V0 控制包证明引导链之前，任何“再刷一次就好了”的判断都不成立。当前最诚实的进度是：**文件层面基本通过，刷机链路未通过，根因待用 V0–V4 隔离。**
