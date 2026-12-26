#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — install the pinned pnpm after checking its archive

set -euo pipefail

version=12.31.0
digest=15b5e3cc5c56c51c66360783e8cebf6081d0b80fb3dff872be53ea0afadf7bc68dd2f7a4bfe414a7b16bbad230a9dda2aa1392b995901c24ee95174257f433ea
parent=${1:?Usage: setup_pnpm.sh existing-temporary-directory}
tool_dir="$parent/pnpm-$version"
mkdir "$tool_dir"
curl --fail --silent --show-error --proto '=https' --connect-timeout 20 --max-time 120 \
    "https://registry.npmjs.org/@pnpm/exe.linux-x64/-/exe.linux-x64-$version.tgz" --output "$tool_dir/archive.tgz"
printf '%s  %s\n' "$digest" "$tool_dir/archive.tgz" | sha512sum --check
tar --extract --gzip --file "$tool_dir/archive.tgz" --directory "$tool_dir" --no-same-owner
rm "$tool_dir/archive.tgz"
test "$("$tool_dir/package/pnpm" --version)" = "$version"
if [[ -n ${GITHUB_PATH:-} ]]; then
    printf '%s\n' "$tool_dir/package" >>"$GITHUB_PATH"
fi
printf '%s\n' "$tool_dir/package"
