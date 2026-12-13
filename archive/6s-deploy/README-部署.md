# iPhone 6s（N71）iOS 16 构建环境：macOS 12 免密码部署

这个包只做“部署”，不会刷机，也不需要管理员密码。

## 一键部署

双击 `deploy.command`，或在终端执行：

```bash
cd ~/Downloads/ios16-6s-macos-deploy
bash deploy-macos12-nosudo.sh
```

脚本会：

1. 从 Apple 官方 CDN 下载 Command Line Tools 14.2 的三个包（约 580 MB）；
2. 用系统自带的 `pkgutil --expand-full` 把它们解压到
   `~/Doubao/ios16-6s/tools/clt`，**不安装到 /Library，不需要 sudo**；
3. 在 `~/Doubao/ios16-6s/tools/bin` 生成 `clang`、`gcc`、`git`、`make`、
   `xcrun` 等用户级包装器；
4. 解包已经改好的 `iphone6s-ios16-src` 仓库；
5. 实际编译一个 hello world 和 `mthax-n71.c` 做校验。

完成后：

```bash
source ~/Doubao/ios16-6s/env.sh
cd ~/Doubao/ios16-6s/iphone6s-ios16-src
./build-ipsw.sh
```

构建阶段需要：

- 你自己的 iPhone 6s 15.8.8 `N71_IBOOT_KBAG`（96 位十六进制）；
- 6s 15.8.8、iPhone 8 16.x、iPad 5 16.x 三个 IPSW；
- **macOS 管理员密码**（`hdiutil` 挂载和写入系统卷要用 `sudo`）。

如果想把三个 IPSW 也一起下好（约 14 GB）：

```bash
WITH_FIRMWARE=1 bash deploy-macos12-nosudo.sh
```

## 已知限制

- 只支持 4.7 英寸 iPhone 6s（N71），不支持 6s Plus。
- 这版没有移植 N71 基带栈，预计无蜂窝信号。
- 没有整机验证；iBoot 补丁、SEP 握手是下一个失败点。
- SEP 默认 j72，失败可试 `SEP_SOURCE=j71`。
- 音频未验证；不放 SE 15.8.8 固件时默认静音。

详细说明见同目录的 `iPhone6s-iOS16-N71移植说明.md`。
