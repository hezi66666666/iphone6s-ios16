#!/bin/bash
# 下载 N66mAP（TSMC 6s Plus）iOS 16.7.16 研究目标需要的 3 份官方 IPSW。
# 用法：./下载_6SP_iOS16_固件.command [目标目录]
set -euo pipefail

DIR="${1:-$HOME/Doubao/ios16-6sp/inputs/ipsw}"
mkdir -p "$DIR"
cd "$DIR"

size_of() {
  if stat -f%z "$1" >/dev/null 2>&1; then stat -f%z "$1"; else wc -c <"$1" | tr -d ' '; fi
}

sha1_of() {
  shasum -a 1 "$1" | awk '{print $1}'
}

fetch() {
  local name="$1" url="$2" sha1="$3" bytes="$4"
  if [ -f "$name" ]; then
    if [ "$(size_of "$name")" = "$bytes" ] && [ "$(sha1_of "$name")" = "$sha1" ]; then
      echo "[=] 已存在且校验通过: $name"
      return
    fi
    echo "[!] 已有文件校验不符，改名保留: $name"
    mv "$name" "$name.bad-$(date +%s)"
  fi
  local part="$name.part"
  echo "[*] 下载 $name ($bytes bytes)"
  if ! curl --fail --location --retry 3 --retry-all-errors --continue-at - --output "$part" "$url"; then
    echo "[!] 续传失败，删除分片后重试一次"
    rm -f "$part"
    curl --fail --location --retry 3 --retry-all-errors --output "$part" "$url"
  fi
  local got; got=$(size_of "$part")
  if [ "$got" != "$bytes" ]; then
    echo "[ERROR] 大小不符: 期望 $bytes，实际 $got" >&2
    exit 1
  fi
  local got_sha; got_sha=$(sha1_of "$part")
  if [ "$got_sha" != "$sha1" ]; then
    echo "[ERROR] SHA-1 不符: 期望 $sha1，实际 $got_sha" >&2
    exit 1
  fi
  mv "$part" "$name"
  echo "[+] 完成: $name"
}

fetch \
  "iPhone_5.5_15.8.8_19H422_Restore.ipsw" \
  "https://updates.cdn-apple.com/2025FallFCS/fullrestores/122-77536/9EE30DC1-EC4B-47CE-A002-24CD6B18947D/iPhone_5.5_15.8.8_19H422_Restore.ipsw" \
  "e44b9964d6a1cdaf8f3ed5d1675959da806301cf" \
  "5427724348"

fetch \
  "iPad_64bit_TouchID_ASTC_16.7.16_20H392_Restore.ipsw" \
  "https://updates.cdn-apple.com/2025FallFCS/fullrestores/122-76992/9EE008D2-2E68-4D3D-8FAB-DB1DFA658F99/iPad_64bit_TouchID_ASTC_16.7.16_20H392_Restore.ipsw" \
  "0c4849129810d926355952e0bd749740304707e8" \
  "5586732779"

fetch \
  "iPhone_4.7_P3_16.7.16_20H392_Restore.ipsw" \
  "https://updates.cdn-apple.com/2025FallFCS/fullrestores/122-77002/0281BFC6-38ED-485A-A8BE-8871861174B1/iPhone_4.7_P3_16.7.16_20H392_Restore.ipsw" \
  "0309e0e624abdf88e0e536bf06733f9fb9107984" \
  "6035280776"

echo
echo "[+] 三份固件已就绪: $DIR"
