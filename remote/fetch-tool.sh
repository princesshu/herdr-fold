#!/bin/bash
# Downloads one program for a machine (prepare-unix.sh runs it), into a folder, from a pinned release — and keeps it
# only if its SHA-256 matches the release's own published checksum (copied here). Exit status 1: nothing was installed.
#   bash fetch-tool.sh starship <platform> <folder>     e.g. starship x86_64-unknown-linux-musl ~/.local/bin
set -u
STARSHIP_VERSION=v1.28.1

sha_for() {  # sha_for <release asset>: its SHA-256, from the release's checksum files
  case "$1" in
    starship-x86_64-unknown-linux-musl.tar.gz)  echo e37c84a07c3ed34da273934c2474380ddac1f1c67a6593051e8a938b04e3e168 ;;
    starship-aarch64-unknown-linux-musl.tar.gz) echo d75976c3c9dc52da148657e7615ac04f7aa93ae0c87e5c67cd938e252812bdb4 ;;
    starship-aarch64-apple-darwin.tar.gz)       echo 96fa6d873e164a4a426bdf4189858c6b8ccf7d29375ca2f5b2e6f8082509c8e5 ;;
    starship-x86_64-apple-darwin.tar.gz)        echo d889ede64e6adfc030c3c096ba876f36ac2f9ccbf65e77a97541720ebb300f7e ;;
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
