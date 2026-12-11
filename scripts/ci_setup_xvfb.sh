#!/usr/bin/env bash
# SPDX-License-Identifier: MPL-2.0
# Provide Xvfb, xvfb-run and xauth on a GitHub-hosted Ubuntu runner.
#
# 1. Reuse what the runner image already ships (no network, no apt).
# 2. Only if something is missing, install it from the signed Ubuntu archive.
#    GitHub images may carry a third-party source (packages.microsoft.com) that
#    is unrelated to these tests and can answer 403 for a new release; it made
#    `apt-get update` exit 100 on ubuntu-latest (26.04), see run 48800118844.
#    That one source is moved aside on the throw-away runner and logged. Package
#    signature checks stay enabled and no error is suppressed.
set -euo pipefail

need=()
command -v Xvfb >/dev/null 2>&1 || need+=(xvfb)
command -v xvfb-run >/dev/null 2>&1 || need+=(xvfb)
command -v xauth >/dev/null 2>&1 || need+=(xauth)

if [ "${#need[@]}" -eq 0 ]; then
  echo "Xvfb, xvfb-run and xauth already present; skipping apt."
else
  echo "Missing: ${need[*]} (unique: $(printf '%s\n' "${need[@]}" | sort -u | tr '\n' ' '))"
  . /etc/os-release
  echo "Runner image: ${PRETTY_NAME:-unknown}"
  shopt -s nullglob
  for src in /etc/apt/sources.list.d/*; do
    if grep -qs "packages.microsoft.com" "$src"; then
      echo "Isolating unrelated third-party apt source for this runner: $src"
      sudo mv "$src" "$src.disabled-by-ci"
    fi
  done
  sudo apt-get update
  sudo apt-get install -y --no-install-recommends $(printf '%s\n' "${need[@]}" | sort -u)
fi

command -v Xvfb xvfb-run xauth
xvfb-run -a true
echo "Xvfb ready."
