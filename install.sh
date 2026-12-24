#!/bin/sh
# Installs or updates omb. See the README for how to verify this script before running it.
# OMB_INSTALL_DIR chooses the folder (default ~/.local/bin), OMB_VERSION a release such as v0.1.0.
set -eu

die() { printf 'omb: %s\n' "$*" >&2; exit 1; }

# In a function, so a download that breaks off halfway runs nothing.
main() {
  case "$(uname -sm)" in
    "Linux x86_64") build=linux-x86_64 ;;
    "Linux aarch64") build=linux-arm64 ;;
    "Darwin arm64")
      os_version="$(sw_vers -productVersion)" || die "can't determine the macOS version"
      [ "${os_version%%.*}" -ge 15 ] 2> /dev/null || die "macOS 15 or newer is required (found ${os_version:-unknown})"
      build=macos-arm64 ;;
    *) die "there is no build for $(uname -sm). Build it from source instead: https://github.com/G-man3207/oh-my-blood#build-from-source" ;;
  esac
  releases=https://github.com/G-man3207/oh-my-blood/releases
  from="$releases/latest/download"
  [ -z "${OMB_VERSION:-}" ] || from="$releases/download/$OMB_VERSION"
  dir="${OMB_INSTALL_DIR:-$HOME/.local/bin}"
  # Resolve the destination before changing to the temporary folder.
  case "$dir" in
    /*) ;;
    *) dir="$PWD/${dir#./}" ;;
  esac
  tmp="$(mktemp -d)"
  # Its own name, because two omb windows may update at the same time.
  new="$dir/.omb.new.$$"
  trap 'rm -rf "$tmp" "$new"' EXIT

  archive="omb-$build.tar.gz"
  for file in "$archive" SHA256SUMS; do
    curl -qfsSL --proto '=https' --proto-redir '=https' "$from/$file" -o "$tmp/$file" || die "can't download $from/$file"
  done
  cd "$tmp"
  grep " $archive\$" SHA256SUMS > sum || die "$archive isn't listed in SHA256SUMS"
  if command -v sha256sum > /dev/null; then sha256sum -c sum > /dev/null; else shasum -a 256 -c sum > /dev/null; fi ||
    die "the download doesn't match its checksum, so nothing was installed"
  tar xzf "$archive"
  version="$(./omb --version)" || die "this build doesn't run on your system"

  mkdir -p "$dir"
  # Moved into place in one step, so an omb that is running keeps its own file.
  cp omb "$new"
  mv -f "$new" "$dir/omb"
  echo "Installed $version in $dir."
  case ":$PATH:" in
    *":$dir:"*) echo "Next: omb login, then omb." ;;
    *) echo "Next: add $dir to your PATH, then run omb login and omb." ;;
  esac
}

main
