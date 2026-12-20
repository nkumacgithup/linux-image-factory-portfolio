#!/usr/bin/env bash
set -euo pipefail
# Linux x86_64 only. Cache outside the checkout.
version=8.30.1
digest=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
dir=$(mktemp -d)
trap 'rm -f "$dir/archive" "$dir/gitleaks"; rmdir "$dir"' EXIT
if [[ -n ${GITLEAKS_ARCHIVE:-} ]]; then
  cp "$GITLEAKS_ARCHIVE" "$dir/archive"
else
  curl -q -fsSL --proto '=https' --max-time 90 "https://github.com/gitleaks/gitleaks/releases/download/v$version/gitleaks_${version}_linux_x64.tar.gz" -o "$dir/archive"
fi
echo "$digest  $dir/archive" | sha256sum -c -
tar -xzf "$dir/archive" -C "$dir" gitleaks
"$dir/gitleaks" dir --redact --no-banner .
"$dir/gitleaks" git --redact --no-banner --log-opts="--all" .
