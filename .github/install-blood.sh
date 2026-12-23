#!/bin/sh
set -eu

version=$(sed -n 's/^ *toolchain: *"\([0-9.]*\)".*/\1/p' package.blood)
# All direct Blood dependencies must agree on one full commit for this toolchain.
commit=$(awk -F '"' -v tag="refs/tags/v$version" '
  /LockedDep/ { url = ref = "" }
  /^ *url:/ { url = $2 }
  /^ *ref:/ { ref = $2 }
  /^ *commit:/ && url == "https://github.com/anomalyco/blood.git" && ref == tag {
    if (length($2) != 40 || $2 !~ /^[0-9a-f]+$/) exit 1
    if (commit != "" && commit != $2) exit 1
    commit = $2
  }
  END { if (commit == "") exit 1; print commit }
' package.lock) || { echo "Expected one Blood v$version commit in package.lock" >&2; exit 1; }

sha256=2e2c0e901fda87443130bc45e69678974c581a466e645b441b3dc0d0dfe44ab8
installer="$RUNNER_TEMP/install.sh"
curl -qfsSL --proto '=https' --proto-redir '=https' "https://raw.githubusercontent.com/anomalyco/blood/$commit/tools/install/install.sh" -o "$installer"
if command -v sha256sum > /dev/null; then
  sum=$(sha256sum < "$installer")
else
  sum=$(shasum -a 256 < "$installer")
fi
if [ "${sum%% *}" != "$sha256" ]; then
  echo "Blood installer checksum mismatch" >&2
  exit 1
fi
sh "$installer" --version "$version"
echo "$HOME/.blood/bin" >> "$GITHUB_PATH"
