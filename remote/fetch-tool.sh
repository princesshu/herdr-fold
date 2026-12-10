#!/bin/bash
# Downloads one program for a machine (prepare-unix.sh runs it), into a folder, from a pinned release — and keeps it
# only if its SHA-256 matches the release's own published checksum (copied here). Exit status 1: nothing was installed.
#   bash fetch-tool.sh starship <platform> <folder>     e.g. starship x86_64-unknown-linux-musl ~/.local/bin
set -u
STARSHIP_VERSION=v1.28.0

sha_for() {  # sha_for <release asset>: its SHA-256, from the release's checksum files
  case "$1" in
    starship-x86_64-unknown-linux-musl.tar.gz)  echo fbb1a6b10f148b0cc7a174601430d0f29b80df2a115f2ab2cfc3b1c744df0e04 ;;
    starship-aarch64-unknown-linux-musl.tar.gz) echo d29296faadd11db877086492dca0a3e8bb042ddaf9c3501323102a35ea20a499 ;;
    starship-aarch64-apple-darwin.tar.gz)       echo 216b41285a4e07ba8029ecc3e084f7c695186c274f4ae157d8787de25d93498e ;;
    starship-x86_64-apple-darwin.tar.gz)        echo bd4eca9c15938f848002e8c87b33d5a6eb15d4126e20049482bbd1186623a55c ;;
  esac
}
sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1
}

tool=$1 platform=$2 folder=$3
case "$tool" in
  starship) asset="starship-$platform.tar.gz"
            url="https://github.com/starship/starship/releases/download/$STARSHIP_VERSION/$asset" ;;
  *) exit 1 ;;
esac
want=$(sha_for "$asset")
[ -n "$want" ] || exit 1                       # no pinned checksum for this platform: nothing is downloaded
tmp=$(mktemp -d) || exit 1
part="$folder/.$tool.part-$$"
trap 'rm -rf "$tmp" "$part"' EXIT
curl -fsSL --retry 2 -o "$tmp/$asset" "$url" || exit 1
[ "$(sha256_of "$tmp/$asset")" = "$want" ] || exit 1
# into the folder under a temporary name first (a copy, if the folder is on another disk), then renamed there: the
# program under its own name is always whole, even when this is cut off
place() { mv "$1" "$part" && chmod +x "$part" && mv -f "$part" "$folder/$tool"; }
tar -xzf "$tmp/$asset" -C "$tmp" starship && place "$tmp/starship"
