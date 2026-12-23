#!/bin/sh
# Exercise the real installer against a local release, without contacting GitHub.
set -eu
installer="$PWD/install.sh"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
export HOME="$PWD" TMPDIR="$PWD" OMB_INSTALL_DIR=./tools
unset OMB_VERSION BROKEN

archive=omb-linux-x86_64.tar.gz
releases=https://github.com/G-man3207/oh-my-blood/releases
export expected="$releases/latest/download"
printf '%s\n' '#!/bin/sh' 'echo Linux x86_64' > ./uname
cat > ./curl <<'EOF'
#!/bin/sh
set -eu
while [ "$1" != -o ]; do url=$1; shift; done
[ "$url" = "$expected/${2##*/}" ] || { echo "Unexpected download: $url" >&2; exit 1; }
cp "$HOME/${2##*/}" "$2"
EOF
cat > ./omb <<'EOF'
#!/bin/sh
[ "$1" = --version ] || exit 1
touch "$HOME/ran"
[ -z "${BROKEN:-}" ] || exit 1
echo 'omb 9.9.9'
EOF
chmod +x uname curl omb
tar czf "$archive" omb
if command -v sha256sum > /dev/null; then sha256sum "$archive"; else shasum -a 256 "$archive"; fi > valid
export PATH="$PWD:$PATH"
mkdir tools
echo old > tools/omb
ln tools/omb original

fail() { echo "$*" >&2; exit 1; }

refuses() {
  if sh "$installer" > log 2>&1; then fail "Expected refusal: $1"; fi
  grep -Fq "$1" log || { cat log >&2; exit 1; }
  [ "$(cat tools/omb)" = old ] || fail "Replaced omb despite: $1"
}

refuses "can't download $expected/SHA256SUMS"
printf '%064d  omb-linux-arm64.tar.gz\n' 0 > SHA256SUMS
refuses "isn't listed in SHA256SUMS"
printf '%064d  %s\n' 0 "$archive" >> SHA256SUMS
refuses "doesn't match its checksum"
[ ! -e ran ] || fail 'Ran an unverified binary'

cp valid SHA256SUMS
# Even a valid download must be refused if the checker fails.
printf '%s\n' '#!/bin/sh' 'exit 1' > ./sha256sum
chmod +x sha256sum
refuses "doesn't match its checksum"
[ ! -e ran ] || fail 'Ran the binary after the checker failed'
rm sha256sum
(export BROKEN=1; refuses "this build doesn't run")

export OMB_VERSION=v9.9.9 expected="$releases/download/v9.9.9"
sh "$installer"
[ "$(./tools/omb --version)" = 'omb 9.9.9' ] || fail 'Wrong installed version'
[ "$(cat original)" = old ] || fail 'Overwrote the old executable in place'
