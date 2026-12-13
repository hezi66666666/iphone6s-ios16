#!/bin/bash
# 查 6SP 的 ProductType / 版本 / 硬件型号；DFU 下查 CPID / BDID / MODEL。
# 用法：./检查_6SP_板型.command [irecovery 路径]
set -u

echo "== 正常系统模式 =="
if command -v ideviceinfo >/dev/null 2>&1; then
  for key in ProductType ProductVersion BuildVersion HardwareModel UniqueChipID; do
    value=$(ideviceinfo -k "$key" 2>/dev/null || true)
    [ -n "$value" ] && echo "$key: $value"
  done
  [ -z "$(ideviceinfo -k ProductType 2>/dev/null || true)" ] && echo "(没有识别到正常模式的设备)"
else
  echo "(缺少 ideviceinfo：brew install libimobiledevice)"
fi

echo
echo "== DFU 模式 =="
IRE="${1:-}"
if [ -z "$IRE" ]; then
  for candidate in \
    "$HOME/Doubao/ios16-6sp/6sp-iOS-16/vendor/plusra1n/Darwin/irecovery" \
    "$HOME/Doubao/ios16-6sp/6sp-iOS-16/n66map-cli-work/plusra1n/Darwin/irecovery" \
    "$HOME/Doubao/ios16-6s/yigitzra1n-src/build/bin/irecovery"; do
    if [ -x "$candidate" ]; then IRE="$candidate"; break; fi
  done
fi
if [ -z "$IRE" ] || [ ! -x "$IRE" ]; then
  echo "(找不到 irecovery；把完整路径作为第一个参数传进来)"
  exit 0
fi
"$IRE" -q 2>&1 | grep -E "CPID|BDID|MODEL|PRODUCT|ECID|MODE" || true
