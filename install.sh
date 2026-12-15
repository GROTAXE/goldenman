#!/usr/bin/env bash
# GROTAXE GOLDENMAN — local release installer (Linux)
set -euo pipefail
umask 077
export LC_ALL=C
fail() { printf '[XX] %s\n' "$*" >&2; exit 1; }
info() { printf '[ i] %s\n' "$*"; }
ok() { printf '[OK] %s\n' "$*"; }
mode=${1:-install}
[[ $# -le 1 ]] || fail 'Usage: bash install.sh [--check | --replace | --help]'
case "$mode" in
  --help|-h) printf '%s\n' 'GOLDENMAN v0.1.0 — local installer' 'Usage: bash install.sh [--check | --replace]' 'Default: install to /usr/local/bin/goldenman; refuse to overwrite a different file.' '--check: verify local payload and dependencies without installing.' '--replace: explicitly allow replacement; keep a rollback copy.'; exit 0 ;;
  install|--check|--replace) ;;
  *) fail 'Unknown option. See --help.' ;;
esac
[[ $OSTYPE == linux* ]] || fail 'This installer requires Linux.'
(( BASH_VERSINFO[0] > 4 || (BASH_VERSINFO[0] == 4 && BASH_VERSINFO[1] >= 4) )) || fail 'Bash 4.4+ is required.'
for cmd in sha256sum dirname install mktemp mv rm cmp; do command -v "$cmd" >/dev/null || fail "Missing dependency: $cmd"; done
base=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
source_file="$base/goldenman"
expected=72197316384957a34da07c8cd4e2166ef8dd512f0817418b72e228cde9674f3a
[[ -f $source_file && ! -L $source_file ]] || fail 'Local goldenman file missing or is a symbolic link.'
printf '%s  %s\n' "$expected" "$source_file" | sha256sum -c - || fail 'Payload checksum mismatch.'
bash -n "$source_file" || fail 'Payload syntax check failed.'
bash "$source_file" --check-dependencies || fail 'Install the required packages and retry.'
ok 'Local release verified.'
[[ $mode != --check ]] || exit 0
bin=/usr/local/bin
target=$bin/goldenman
[[ -d $bin && ! -L $bin ]] || fail 'Expected a real /usr/local/bin directory.'
if [[ -L $target || ( -e $target && ! -f $target ) ]]; then fail 'Installation target is not a regular file.'; fi
if [[ -f $target ]] && cmp -s -- "$source_file" "$target"; then ok 'This exact build is already installed.'; exit 0; fi
if [[ -e $target && $mode != --replace ]]; then fail 'A different goldenman exists. Review it, then use --replace if desired.'; fi
priv=()
if (( EUID != 0 )); then
  if command -v sudo >/dev/null; then priv=(sudo); elif command -v doas >/dev/null; then priv=(doas); else fail 'sudo or doas required for installation.'; fi
fi
as_admin() { "${priv[@]}" "$@"; }
stage=''
cleanup() { if [[ -n $stage ]]; then as_admin rm -f -- "$stage" || :; fi; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP
stage=$(as_admin mktemp "$bin/.goldenman.install.XXXXXXXX")
as_admin install -o root -g root -m 0755 -- "$source_file" "$stage"
# Verify the actual privileged staging copy before publishing it.
actual=$(as_admin sha256sum -- "$stage")
[[ ${actual%% *} == "$expected" ]] || fail 'Staged copy checksum mismatch.'
if [[ -L $target || ( -e $target && ! -f $target ) ]]; then fail 'Installation target changed to an unsupported type.'; fi
if [[ -e $target ]]; then
  [[ $mode == --replace ]] || fail 'Installation target appeared during installation.'
  rollback=$(as_admin mktemp "$bin/goldenman.rollback.XXXXXXXX")
  as_admin install -o root -g root -m 0755 -- "$target" "$rollback"
  as_admin cmp -- "$target" "$rollback" || fail 'Rollback copy verification failed.'
  info "Rollback copy: $rollback"
fi
as_admin mv -fT -- "$stage" "$target"
stage=''
actual=$(sha256sum -- "$target")
[[ ${actual%% *} == "$expected" ]] || fail 'Installed checksum mismatch.'
ok "Installed: $target"
"$target" --version
