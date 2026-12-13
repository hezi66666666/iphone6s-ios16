# 本地仓库合并清单

GitHub 账号 `hezi66666666` 下目前只有 **1 个远端仓库**：
[`iphone6s-ios16`](https://github.com/hezi66666666/iphone6s-ios16)。
所以“合并所有仓库”实际做的是：把本地围绕 iPhone 6s / 6SP 的多个工程目录，
按**文档、补丁、脚本、关键源码**合并进这一个仓库，而不是把每个仓库的
构建产物和第三方二进制全部塞进来。

| 本地目录 | 体积 | 内容 | 处理方式 |
| --- | ---: | --- | --- |
| `release/iphone6s-ios16` | 约 4.5MB | 6s 主仓库 | **本仓库本体** |
| `iphone6s-ios16-src` | 2.0MB | 6s 早期源码树 | 文档并入 `archive/6s-docs/`，源码保留在上游 |
| `ios16-6s-macos-deploy` | 约 2MB | macOS 部署脚本 | 并入 `archive/6s-deploy/` |
| `6SP_N66mAP_交付` | 56KB | 6SP 交付包 | 并入 `archive/6sp/` |
| `6sp-iOS-16` | 117MB | 6SP 构建树 | 只合并 README/脚本/文档到 `archive/6sp/source-notes/` |
| `6sp-iOS-16-n66map` | 129MB | 6SP N66mAP 构建树 | 只合并 README/脚本/文档到 `archive/6sp/source-notes/` |
| `yigitzra1n-v2` | 14MB | 本次成功路线使用的引导工具 | 合并文本源码到 `archive/yigitzra1n/`，不含 5.9MB 主机二进制 |
| `plusra1n` | 208MB | 另一条引导工具链 | 只合并 README/移植笔记/许可证到 `archive/plusra1n/` |
| `SevenUP-src` | 118MB | 上游 7UP 源码 | 不合并，保持上游引用 |
| `idevicerestore-fork` | 2.1MB | 恢复工具分支 | 不合并，保持上游引用 |
| `iphonese-src` | 1.5MB | iPhone SE 上游源码 | 不合并，保持上游引用 |

## 为什么不全量复制

- GitHub 单仓库建议控制在 1GB 以内，单文件不超过 100MB；上面几个构建树
  加起来接近 600MB，而且大部分是 IPSW、编译产物和 `.git` 历史。
- `plusra1n`、`SevenUP-src`、`idevicerestore-fork`、`iphonese-src` 属于
  第三方/上游项目，各自有许可证；直接复制完整树不利于后续同步上游。
- 真正需要复现 6s 安装的读者，用 `docs/BOOT_6S.md` + `archive/yigitzra1n/`
  的脚本就够了；6SP 只需要 `archive/6sp/` 的补丁和说明。

## 合并后的目录

```text
README.md                 总入口
docs/BOOT_6S.md           6s 中文完整步骤
docs/BOOT_6S.en.md        英文简版
docs/images/              两张实机截图
archive/6s-docs/          6s 移植记录、审计、内核验证
archive/6s-patches/       6s 历史补丁
archive/6s-deploy/        6s macOS 部署脚本
archive/6sp/              6SP 交付包与两个源码树的文本资料
archive/yigitzra1n/       成功路线所用工具的文本源码
archive/plusra1n/         plusra1n 说明与移植笔记
```
