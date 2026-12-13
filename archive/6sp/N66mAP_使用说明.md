# 6SP（N66mAP / TSMC）iOS 16.7.16 准备包

## 一句话结论

现成的 `6sp-iOS-16` 只支持 **N66AP（三星 A9）**，你这台是 **N66mAP（台积电 A9，CPID 0x8003）**，原版会直接拒绝。云主机上已把工程改成可选 `n66map-20H392` 目标，并跑过 23 项单元测试、目标加载和 `doctor` 检查；但 plusra1n 上游明确标注这个目标 **“尚未在 TSMC 真机跑过”**，所以它是研究型首测包，不是保证能开机的成品。

## 这台 6SP 的事实

- 型号：iPhone8,2，硬件型号 **N66mAP**
- 当前系统：iOS **15.8.3 (19H386)**
- 已激活，但 **有锁屏密码**（这会影响后面的 stock RamDisk 采集）
- 目标：iOS **16.7.16 (20H392)**，tethered（每次重启要电脑辅助进 DFU）

## 这个补丁做了什么

1. 新增 `N66_BOARD` 开关和 `n66map.sh`：自动把目标切到 `n66map-20H392`，CPID 用 `0x8003`，DFU 校验 `MODEL=n66map`。
2. 15.8.8 固件解包按 `n66map` 这个 DeviceClass 取系统卷，不再写死 `n66ap`。
3. N66mAP 只要求 **3 份 IPSW**（15.8.8、iPad 16.7.16、iPhone 8 16.7.16）；不再强制下载 8 Plus 那份 6.16GB。
4. 启动 bundle 校验接受 `real_model=n66map`、`cpid=0x8003`；内核哈希未固定（研究目标），会打印警告后接受 bundle 自己记录的值。
5. N66mAP 首次构建 **跳过** 射频补丁、5.5 寸壁纸/图标、Phone app 这三块（它们还是 N66AP 文案和资源，没做 TSMC 适配）。

## 没有做什么

- 没有在真机上验证过任何一步；云主机是 Linux，跑不了 `hdiutil`、APFS、`codesign`、DFU。
- 没有验证 `kernel-build --through NT7` 在 N66mAP 上能否通过。plusra1n 的 `kernel-stages.json` 备注写着 NT 阶段“尚未实现/未知”，但 STATUS 又写“Supported in-tree、未在 TSMC 真机跑过”，两边口径不一致；这是首测最可能卡住的地方。
- 没有做 5.5 寸资源、Phone app、基带/信号；即使开机，界面可能按 iPad 资源布局，且无蜂窝信号。
- 没有解决激活。6s 那次最后是手动激活文件方案；6SP 当前有密码，提取激活记录仍然要先越狱/解锁（这条任务还停着）。

## Mac 前置条件

- macOS 10.15+（Intel）或 11+（Apple Silicon），已装 Command Line Tools
- `idevice_id`、`ideviceinfo`（`brew install libimobiledevice`）
- 至少 **45 GiB** 空闲 APFS 空间（3 份 IPSW 约 17GB，加上构建产物）
- USB-A 转 Lightning 线；不要用直连 USB-C 转 Lightning
- 手机先恢复/升级到 **15.8.8 (19H422)**、激活、**不要设锁屏密码**，并且接受数据会被抹掉

> 这一条很关键：你现在的 15.8.3 + 锁屏密码不满足 6sp 流程的 stock RamDisk 条件。要么先备份、升级 15.8.8 并抹掉密码，要么这套流程无法开始。

## 操作步骤

### 1. 在 Mac 上下载 3 份官方 IPSW

把 `下载_6SP_iOS16_固件.command` 放到 Mac 上双击，或：

```sh
chmod +x 下载_6SP_iOS16_固件.command
./下载_6SP_iOS16_固件.command ~/Doubao/ios16-6sp/inputs/ipsw
```

脚本会断点续传并校验 SHA-1。三份文件：

- `iPhone_5.5_15.8.8_19H422_Restore.ipsw`
- `iPad_64bit_TouchID_ASTC_16.7.16_20H392_Restore.ipsw`
- `iPhone_4.7_P3_16.7.16_20H392_Restore.ipsw`

### 2. 取工程并打补丁

```sh
cd ~/Doubao
git clone https://github.com/Peterdobby/6sp-iOS-16.git
cd 6sp-iOS-16
git apply /path/to/6sp-iOS-16-n66map.patch
chmod +x n66map.sh
```

### 3. 先做无设备检查

```sh
./n66map.sh doctor
```

应看到 `RESEARCH TARGET n66map-20H392`。如果这里就报 target 不存在，说明补丁没打上。

### 4. 准备固件

```sh
./n66map.sh prepare --firmware-dir ~/Doubao/ios16-6sp/inputs/ipsw
```

会校验 3 份 IPSW、解出 15.8.8 的 `n66map` 系统卷，并在 `../n66map-cli-work` 建工作区。第一次会 `pip install pyimg4==0.8.9`。

### 5. 采集本机 SEP / ticket（需要 DFU）

手机进 DFU：电源键 3 秒 → 按住 Home 10 秒 → 松开电源、继续按 Home 5 秒。然后：

```sh
./n66map.sh capture
```

这一步会构建 stock 15.8.8 SSH RamDisk、引导、采集。若手机有密码或不是 15.8.8，会在这里失败。

### 6. 构建 iOS 16

```sh
./n66map.sh build
```

最可能卡住的就是这里（`kernel-build --through NT7`）。如果失败，把终端最后 40 行和 `n66map-cli-work/` 下的日志留下。

### 7. 安装并首次引导

```sh
./n66map.sh install
./n66map.sh boot
```

`install` 会写 `disk1s8` 并装 Cryptex/Preboot/补丁；`boot` 需要再次进 DFU。

## 失败/回滚

- 任何阶段失败都可以重跑同一条命令，工作区会续跑。
- 要彻底回 stock：Mac 上用 Finder/Apple Configurator 恢复 **15.8.8** IPSW（仍签名），或进 DFU 用 `idevicerestore`。会清空数据。
- 不要用 iOS 15 的 stock 系统去引导已经迁移过的 iOS 16 Data 卷（6sp 文档明确警告）。

## 云主机上已经验证的部分

- 23 项单元测试全部通过（含新增的 N66mAP 常量、bundle 校验用例）。
- `plusra1n --target n66map-20H392 doctor` 能识别研究目标，自动拉取并校验 `0x8003.shsh`（TSMC 的 bootstrap ticket）。
- 补丁能在干净的 upstream `9eb68e7` 上 `git apply --check` 通过。
- `0x8003` 的 SHSH 存在，说明 TSMC 的 DFU 引导链资源是齐的。

## 建议

先不要把这台 6SP 当唯一测试机。最稳妥的顺序是：

1. 备份当前 15.8.3 的数据；
2. 升级到 15.8.8、抹掉密码，确认能正常激活；
3. 再跑 `capture`，看 stock RamDisk 能不能起来；
4. `capture` 过了再谈 `build`。

如果 `build` 卡在 NT 阶段，就不是补丁能解决的，需要等 plusra1n 的 N66mAP 内核移植推进；到时我可以按报错继续改。
