# iPhone 6s（N71）iOS 16.1 移植：改动说明与剩余路径

日期：2026-12-06
对象：`Jinketomy-Masheldia/SevenUP`（BSD-3-Clause）

## 一句话结论

代码已经改成「能表达 6s、能验证 6s 的固件、能审计还差什么」，但**还不能刷**——6s 缺的不是配置，而是 A9 的 ABI 数据、N71 的 16.x DeviceTree 和 0x8000 引导票据，这三样必须在 Mac + 真机上从二进制里做出来。所有会动设备的命令都已硬闸门锁死，插上 6s 也不会误刷。

## 一、已经改好的东西

改动在一个独立分支 `n71-port-scaffold`，共 18 个文件、+960/-58 行；全量测试 **118 项通过**（原 112 项 + 新增 6 项）。

### 1. 多设备 profile 架构

原来 `Project` 写死加载 `profiles/d10-20b82.json`，现在支持：

```sh
./run.sh --profile n71-20b82.json port-audit
# 或 export SEVENUP_PROFILE=n71-20b82.json
```

- 角色映射：`bootstrap / target / donor` 三个逻辑角色由 profile 解析，D10 仍是 iphone7_bootstrap / ipad_target / iphone8_donor，行为完全不变
- 内核中间产物按角色分目录（`work/kernel-inputs/<role>/`），A9 的实验字节永远不会和 A10 的缓存混在一起
- 内核基准、阶段链、固件清单都可由 profile 指定独立文件

### 2. 新增 6s profile

`profiles/n71-20b82.json`：

| 字段 | 值 |
| --- | --- |
| 设备 | iPhone8,1，`n71ap`（三星 A9）/ `n71map`（台积电 A9）双变体 |
| CPID | `0x8000` |
| 起始系统 | iOS 15.8.8 / 19H422 |
| 引导用固件 | iOS 15.6 / 19G71（n71ap） |
| 目标系统 | iOS 16.1 / 20B82，资源来自 iPad6,11 / `j71sap` |
| 能力开关 | 设备查询、内核构建、安装介质、rootfs 补丁、设备写入 **全部关闭** |

`profiles/sources.n71.json` 里 4 个固件的 size/MD5/SHA1 全部来自 ipsw.me 的实查值，BuildManifest 的 SHA256 是我用 Range 请求实际读出来后算的。

### 3. 安全闸门

`kernel-build / install / build / boot / capture / device / ssh / prepare-install` 等在 N71 profile 下直接退出（返回码 2），提示去看审计报告。D10 不受影响。

### 4. 新命令 `port-audit`

不碰手机，输出：设备/目标/角色、能力开关、4 个固件是否就位及大小、0x8000 票据是否存在、6 个待产出的 ABI 文件、内核分析状态、按严重度排序的阻塞清单。当前返回码 3（未就绪）。

### 5. 固件识别工具 `tools/ipsw_manifest.py`

不需要下 5 GB 固件，只读 ZIP64 尾部 + 中央目录 + `BuildManifest.plist`，几百 KB 就能验证任意 IPSW 里有哪些 DeviceClass、组件路径和清单哈希。这次的三个关键结论就是用它验的。

### 6. 文档

- `docs/PORT_N71.md`：完整工程 runbook（硬件差异、16 项工作拆解、阻塞排序、8 步 bring-up 顺序、验收标准、工期）
- `README.md`：新增 Multi-device profiles 一节

## 二、这次实锤的事实

| 结论 | 证据 |
| --- | --- |
| 6s 最后系统是 15.8.8 / 19H422，固件里同时有 n71ap、n71map | 远程读 BuildManifest，products 只有 iPhone8,1 |
| 6s 的 15.6 / 19G71 存在，可作 SSHRD bootstrap | 同上，`kernelcache.release.n71` |
| **iPadOS 16.1 那个 5.4 GB 固件里带 iPad6,11（j71sap，A9）的完整身份** | DeviceClass 列表含 j71sap/j71tap，且有 Cryptex1 SystemOS/AppOS |
| **6s 的 target 固件不用另找**：它和 D10 项目已经钉死的是同一个文件 | 同一 MD5 `88f84390…`、同一 URL、同一大小 |
| iPad6,11 的 16.1 组件齐全 | `kernelcache.release.ipad6f`、`DeviceTree.j71sap`、两个 Cryptex 镜像 |

这条“同一个 iPad 固件”很关键：整个移植只多下载 6s 的 15.6（4.91 GiB）和 15.8.8（4.91 GiB），16.1 的 A9 内核与 rootfs 从现有文件里出。

## 三、为什么还不能刷：六个真阻塞

1. **A9/N71 的 ABI 数据不存在**。SevenUP 的 maggie/homer/microphone/d2333/virtualmca/battery 六套 ABI 是从 A10 驱动里逐字节标定的（类大小、vtable 槽位、重定位）。A9 上这些值全部不同，必须从 A9 二进制重新提取。这是工作量大头。
2. **没有 N71 的 iOS 16 DeviceTree**。苹果从没给 A9 iPhone 发过 16.x，15.8.8 的 DTB 又太老，必须做「16.1 j71sap 结构 + N71 节点」的混合 DTB，逐节点验（chosen/memory/arm-io/display/PMU/PCIe）。
3. **SEP 只能是 15.8.x 的 A9 SEP**。SEP 固件按板子个性化签名，不能借 iPad6,11 的。最好结果就是 SevenUP 那种「半 SEP」：不能设密码、Touch ID 解锁不可靠、VPN 配不上。
4. **0x8000.shsh 引导票据只能从真机抓**，离线造不出来。仓库里现在只有 A10 的 `0x8010.shsh`。
5. **蜂窝基本判死**。6s 是高通 MDM9635M，iOS 16 没有对应基带固件，16.x 的 PCIe/基带栈也配不上 15.x 固件。按 Wi-Fi 平板预期做。
6. **显示/触摸/相机/电源各是一个子系统工程**。iPad6,11 驱动的是 2048×1536 面板，N71 是 750×1334 + 3D Touch + 机械 Home 键；SevenUP 在 A10 上都没搞定 AVE 录像，6s 也别指望。

## 四、要继续做，按这个顺序

前置：一台 Global/国行均可的 iPhone 6s（N71AP 或 N71mAP）、一台 Apple Silicon Mac（macOS 26.x）、Lightning 数据线、可随时刷回 15.8.8 的心态。

1. 把三个 IPSW 放进 `inputs/ipsw/`：
   - `iPad_64bit_TouchID_ASTC_16.1_20B82_Restore.ipsw`（5.04 GiB，已有就不用重下）
   - `iPhone_4.7_P3_16.1_20B82_Restore.ipsw`（5.34 GiB，iPhone 8 donor）
   - `iPhone_4.7_15.6_19G71_Restore.ipsw`（4.91 GiB，bootstrap）
   - 可选：`iPhone_4.7_15.8.8_19H422_Restore.ipsw`（4.91 GiB，stock 资源）
2. 在 Mac 上跑：`./run.sh --profile n71-20b82.json port-audit` → `prepare` → `fetch-bootstrap`，确认四个输入全部 OK。
3. 抓 0x8000.shsh、SEP IM4G、IM4M、N71 的 DeviceTree、stock 硬件资源（对应 D10 的 capture 流程，代码需按 6s 的挂载点改）。
4. 先只做「15.6 SSHRD 能进 shell」：证明 checkm8、USB、iBSS/iBEC/DTB 配对没问题，一个 16.1 字节都别碰。
5. 再拿 16.1 A9 内核 + 15.8.8 DTB 做 `rd=md0` 引导，目标是看到内核日志（panic 也算成功），把 panic 字符串存档。
6. 混合 DTB 迭代到内核能枚举 CPU/内存/PMU/PCIe。
7. 之后才是 rootfs：iPad6,11 的 16.1 系统卷倒进备用卷、装 Cryptex、打兼容文件、`rd=disk1s8`。
8. 最后才是 SpringBoard 与驱动矩阵。

每一步的验收标准写在 `docs/PORT_N71.md` 第 6 节，任何一步失败都必须停，不允许跳哈希校验。

## 五、工期与判断

| 阶段 | 乐观 | 现实 |
| --- | --- | --- |
| 输入 + ABI 提取工具 | 2 周 | 4 周 |
| 内核 bring-up 到能 verbose 启动 | 3 周 | 8 周 |
| ramdisk + rootfs 到 SpringBoard | 3 周 | 10 周 |
| 驱动矩阵到「能当备用机」 | 4 周 | 12 周+ |

单人全职。SevenUP 作者用同代 SoC 的 donor 都做了几个月还没走完 release 认证；6s 跨了一代，且苹果从未给它发过 iOS 16。

**建议**：想「用 iOS 16」就买台 Global 版 iPhone 7 跑原项目；想「研究」就按上面顺序推进，前三个月是 ABI 考古不是刷机；只想让 6s 好用，留在 15.8.x + TrollStore/palera1n 更划算。

## 六、交付物

| 文件 | 说明 |
| --- | --- |
| `SevenUP-n71-port-scaffold.patch` | 18 文件补丁，`git am` 即可打到原仓库 |
| `SevenUP-src/`（分支 `n71-port-scaffold`） | 已改好的完整树，可直接拷到 Mac |
| `docs/PORT_N71.md` | 工程 runbook |
| `port-audit` 输出 | 当前缺口清单，退出码 3 |

打补丁：

```sh
git clone https://github.com/Jinketomy-Masheldia/SevenUP.git
cd SevenUP
git am /path/to/SevenUP-n71-port-scaffold.patch
./run.sh --profile n71-20b82.json port-audit
```
