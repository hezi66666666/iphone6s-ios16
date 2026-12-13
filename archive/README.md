# 归档目录说明

这个目录把之前分散在多个本地仓库/目录里的 iPhone 6s 与 6SP 资料集中到
同一个仓库，方便查找。这里只放**文档、补丁、脚本和小体积资料**，不重复
放入第三方完整源码、构建产物和 IPSW。

完整的“哪个目录合并到了哪里”见：[`REPOS.md`](REPOS.md)。

## 6s-docs

iPhone 6s N71/N71m 相关的移植记录、审计、内核验证和实验方案：

- `iPhone6s-iOS16-N71移植说明.md`
- `iPhone6s-iOS16.1-文件审计与刷机方案.md`
- `iPhone6s-iOS16-移植改动说明.md`
- `PORT_N71.md`
- `V3-内核隔离实验方案.md`
- `n71-kernel-verification.txt`
- `n71-port-audit.txt`

实际可复现的完整安装/启动步骤不在这里，而是：
[`docs/BOOT_6S.md`](../docs/BOOT_6S.md)。

## 6s-patches

- `iphone6s-ios16-n71.patch`
- `SevenUP-n71-port-scaffold.patch`

这些是历史补丁，供研究/对照使用；实际安装以 `docs/BOOT_6S.md` 的
yigitzra1n 路线为准。

## 6sp

iPhone 6s Plus（N66mAP，台积电 A9）的独立资料：

- `N66mAP_使用说明.md`
- `6sp-iOS-16-n66map.patch`
- `下载_6SP_iOS16_固件.command`
- `检查_6SP_板型.command`
- `文件说明.txt`
- `source-notes/`：两个 6SP 源码树的 README、脚本、文档和许可证

注意：6SP 是另一块主板（N66mAP），**不要**把本文的 N71AP pteblock、
DeviceTree、iBoot 或 SEP 文件用在 6SP 上。

## 6s-deploy

`ios16-6s-macos-deploy` 里的部署脚本和说明，适合在 macOS 上快速准备
yigitzra1n 环境。

## yigitzra1n

本次实机跑通的引导工具文本源码（`yigitzra1n.sh`、`scripts/`、`src/`、
`config/`、`entitlements/`）。不包含 5.9MB 的 `tools/host_bin` 二进制；
需要完整工具链时请用上游发布包。

## plusra1n

另一条引导工具链的 README、移植笔记、变更记录和许可证。只保留文本，
不包含体积很大的 `diagnostics/` 日志。

## 没有放进来的内容

以下目录体积较大或属于第三方项目，没有直接复制进本仓库：

- `6sp-iOS-16`、`6sp-iOS-16-n66map` 的完整构建树（约 117–129MB）
- `plusra1n` 的完整树与 `diagnostics/` 日志（整目录约 208MB）
- `SevenUP-src`（约 118MB）
- `yigitzra1n-v2` 的主机二进制 `tools/host_bin`（约 5.9MB）
- `idevicerestore-fork`、`iphonese-src` 等上游源码

需要这些完整源码时，请直接使用各自的上游仓库；本仓库保留的是与 6s
实机路线直接相关的文档、补丁和步骤。
