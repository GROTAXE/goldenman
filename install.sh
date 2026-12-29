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
  --help|-h) printf '%s\n' 'GOLDENMAN v0.1.1 — local installer' 'Usage: bash install.sh [--check | --replace]' 'Default: install to /usr/local/bin/goldenman; refuse to overwrite a different file.' '--check: verify local payload and dependencies without installing.' '--replace: explicitly allow replacement; keep a rollback copy.'; exit 0 ;;
  install|--check|--replace) ;;
  *) fail 'Unknown option. See --help.' ;;
esac
[[ $OSTYPE == linux* ]] || fail 'This installer requires Linux.'
(( BASH_VERSINFO[0] > 4 || (BASH_VERSINFO[0] == 4 && BASH_VERSINFO[1] >= 4) )) || fail 'Bash 4.4+ is required.'
# BEGIN shared GNU Coreutils resolver (canonical copy in goldenman)
declare -A gm_core_path=() gm_core_version=() gm_core_kind=() gm_default_kind=() gm_core_error=()
gm_system_dirs=(/usr/bin /bin /usr/sbin /sbin /usr/local/bin /usr/local/sbin
  /usr/lib/gnu-coreutils /usr/lib/gnu-coreutils/bin /usr/lib/coreutils /usr/lib/coreutils/bin
  /usr/libexec/gnu-coreutils /usr/libexec/coreutils)
gm_stat='' gm_readlink='' gm_trust_ready=0

gm_version() {
  local banner=$1 first=${1%%$'\n'*}
  local version_pattern='([0-9]+)\.([0-9]+)(\.[0-9]+)?'
  if [[ $first =~ \(GNU\ coreutils\)[[:blank:]]+$version_pattern ||
      ( $banner == *'Free Software Foundation, Inc.'* &&
        $first =~ \(coreutils\)[[:blank:]]+$version_pattern ) ]]; then
    printf '%s' "${BASH_REMATCH[1]}.${BASH_REMATCH[2]}${BASH_REMATCH[3]}"
  else return 1; fi
}

gm_supported_version() {
  local version=$1 major minor
  IFS=. read -r major minor _ <<< "$version"
  (( 10#$major > 8 || (10#$major == 8 && 10#$minor >= 24) ))
}

# Fixed, OS-managed bootstrap paths. Use only the small stat/readlink
# interface needed for metadata, even if the vendor default is uutils.
gm_system_probe() {
  local tool=$1 dir prefix file result
  for dir in /usr/bin /bin; do
    for prefix in gnu '' g; do
      file="$dir/$prefix$tool"
      [[ -f $file && -x $file ]] || continue
      case $tool in
        readlink) result=$("$file" -e -- / 2>/dev/null) && [[ $result == / ]] || continue ;;
        stat) result=$("$file" -L -c '%u %a' -- / 2>/dev/null) &&
          [[ $result =~ ^0[[:blank:]][0-7]{1,4}$ ]] || continue ;;
      esac
      printf '%s' "$file"
      return
    done
  done
  return 1
}

gm_trusted_path() {
  local path=$1 real member metadata owner mode count=0
  local -a members=()
  [[ $path == /* && -n $gm_stat && -n $gm_readlink ]] || return 1
  case $path in
    /usr/*|/bin|/bin/*|/sbin|/sbin/*|/opt/*|/nix/store/*) ;;
    *) return 1 ;;
  esac
  case $path/ in *"/../"*|*"/./"*|*"//"*) return 1 ;; esac
  real=$("$gm_readlink" -e -- "$path" 2>/dev/null) || return 1
  case $real in
    /usr/*|/bin|/bin/*|/sbin|/sbin/*|/opt/*|/nix/store/*) ;;
    *) return 1 ;;
  esac
  for member in "$real" "${path%/*}"; do
    while [[ -n $member && $member != / ]]; do
      members+=("$member")
      member=${member%/*}
    done
  done
  members+=(/)
  metadata=$("$gm_stat" -L -c '%u %a' -- "${members[@]}" 2>/dev/null) || return 1
  while read -r owner mode; do
    [[ $owner == 0 && $mode =~ ^[0-7]{1,4}$ ]] && (( (8#$mode & 8#022) == 0 )) || return 1
    count=$((count + 1))
  done <<< "$metadata"
  (( count == ${#members[@]} )) || return 1
  printf '%s' "$real"
}

gm_init_trust() {
  (( gm_trust_ready )) && return 0
  gm_readlink=$(gm_system_probe readlink) && gm_stat=$(gm_system_probe stat) || return 1
  # Keep the anchored command name for vendor multicall binaries.
  gm_trusted_path "$gm_readlink" >/dev/null && gm_trusted_path "$gm_stat" >/dev/null || return 1
  gm_trust_ready=1
}

gm_prepare_root_path() {
  (( EUID == 0 )) || return 0
  gm_init_trust || return 1
  local dir real safe=''
  local -a inherited=()
  IFS=: read -r -a inherited <<< "${PATH:-}"
  for dir in "${inherited[@]}" "${gm_system_dirs[@]}"; do
    if [[ -d $dir ]] && real=$(gm_trusted_path "${dir%/}") && [[ :$safe: != *":$real:"* ]]; then
      safe+="${safe:+:}$real"
    fi
  done
  [[ -n $safe ]] || return 1
  export PATH="$safe"
}

gm_candidates() {
  local name=$1 dir
  type -aP -- "$name" 2>/dev/null || :
  for dir in "${gm_system_dirs[@]}"; do printf '%s/%s\n' "$dir" "$name"; done
}

gm_trusted_command() {
  local name=$1 file trusted
  gm_init_trust || return 1
  while IFS= read -r file; do
    [[ -f $file && -x $file ]] || continue
    if trusted=$(gm_trusted_path "$file"); then
      printf '%s' "$trusted"
      return
    fi
  done < <(gm_candidates "$name")
  return 1
}

gm_resolve() {
  local tool=$1 scope=${2:-regular} default banner='' version candidate trusted prefix kind
  local -A tried=()
  gm_default_kind[$tool]=UNKNOWN
  gm_core_error[$tool]='GNU Coreutils 8.24+ executable unavailable'
  if [[ $scope == trusted ]] && ! gm_init_trust; then
    gm_core_error[$tool]='System stat/readlink trust probes unavailable'
    return 1
  fi
  default=$(type -P -- "$tool" 2>/dev/null) || default=
  if [[ -n $default ]] && { [[ $scope == regular ]] || gm_trusted_path "$default" >/dev/null; }; then
    banner=$(LC_ALL=C "$default" --version 2>/dev/null) || banner=
  fi
  if gm_version "$banner" >/dev/null; then gm_default_kind[$tool]=GNU
  elif [[ ${banner,,} == *uutils* || ${banner,,} == *'rust coreutils'* ]]; then gm_default_kind[$tool]=uutils/Rust; fi
  for prefix in '' gnu g; do
    while IFS= read -r candidate; do
      [[ -n $candidate && -f $candidate && -x $candidate ]] || continue
      [[ $candidate == /* ]] || candidate="$PWD/$candidate"
      [[ ! ${tried[$candidate]+yes} ]] || continue
      tried[$candidate]=1
      if [[ $scope == trusted ]]; then
        if ! trusted=$(gm_trusted_path "$candidate"); then
          gm_core_error[$tool]="Untrusted executable rejected: $candidate"
          continue
        fi
      else
        trusted=$candidate
      fi
      banner=$(LC_ALL=C "$trusted" --version 2>/dev/null) || continue
      version=$(gm_version "$banner") || continue
      if ! gm_supported_version "$version"; then
        gm_core_error[$tool]="GNU $version at $trusted requires an upgrade to 8.24+"
        continue
      fi
      kind=STANDARD
      if [[ -n $prefix ]]; then kind=PREFIXED; fi
      gm_core_path[$tool]=$trusted gm_core_version[$tool]=$version gm_core_kind[$tool]=$kind
      unset 'gm_core_error[$tool]'
      return 0
    done < <(gm_candidates "$prefix$tool")
  done
  return 1
}

gm_core() {
  local name=$1
  shift
  "${gm_core_path[$name]}" "$@"
}

gm_report() {
  local tool version key joined='' runtime=N/A defaults=N/A
  local -A versions=() kinds=() implementations=()
  for tool in "$@"; do
    implementations[${gm_default_kind[$tool]:-UNKNOWN}]=1
    [[ ${gm_core_path[$tool]+yes} ]] || continue
    version=${gm_core_version[$tool]}
    if [[ ! ${versions[$version]+yes} ]]; then
      versions[$version]=1
      joined+="${joined:+, }$version"
    fi
    kinds[${gm_core_kind[$tool]}]=1
  done
  if [[ ${kinds[STANDARD]+yes} && ${kinds[PREFIXED]+yes} ]]; then runtime=MIXED
  elif [[ ${kinds[STANDARD]+yes} ]]; then runtime=STANDARD
  elif [[ ${kinds[PREFIXED]+yes} ]]; then runtime=PREFIXED; fi
  for key in GNU uutils/Rust UNKNOWN; do
    if [[ ${implementations[$key]+yes} ]]; then
      if [[ $defaults == N/A ]]; then defaults=$key; else defaults+=", $key"; fi
    fi
  done
  printf 'Default Coreutils implementation: %s\nSelected GNU Coreutils version: %s\nRuntime resolution mode: %s\n' \
    "$defaults" "${joined:-N/A}" "$runtime"
  printf 'Resolved executable paths:\n'
  for tool in "$@"; do
    if [[ ${gm_core_path[$tool]+yes} ]]; then
      printf '  %-12s %s (GNU %s)\n' "$tool" "${gm_core_path[$tool]}" "${gm_core_version[$tool]}"
    else
      printf '  %-12s %s\n' "$tool" "${gm_core_error[$tool]:-Unavailable}"
    fi
  done
}

gm_coreutils_guidance() {
  printf '%s\n' \
    'Install or update GNU Coreutils 8.24+ using your distribution package manager.' \
    'On Ubuntu with uutils as the default, install the gnu-coreutils package for the gnu-prefixed commands.' \
    'On distributions with GNU commands as the default, install or update the coreutils package.'
}
# END shared GNU Coreutils resolver

gm_prepare_root_path || fail 'Could not establish a trusted command path for the root session.'
installer_core=(sha256sum install mktemp mv rm)
missing=0
for cmd in "${installer_core[@]}"; do gm_resolve "$cmd" trusted || missing=1; done
trusted_cmp=$(gm_trusted_command cmp) || missing=1
if [[ $mode == --check ]] || (( missing )); then
  info 'Installer dependency resolution'
  gm_report "${installer_core[@]}"
  printf '  %-12s %s\n' cmp "${trusted_cmp:-Trusted executable unavailable (diffutils)}"
fi
if (( missing )); then
  gm_coreutils_guidance
  fail 'Required trusted installer tools are unavailable. Check the paths above and install diffutils if cmp is missing.'
fi

base=${BASH_SOURCE[0]%/*}
[[ $base != "${BASH_SOURCE[0]}" ]] || base=.
base=$(cd -P -- "$base" && pwd -P)
source_file="$base/goldenman"
expected=e3b1af8ed6ab8fda14dc448eab551eee06ee0e133e922e19e6c9526825fbe73d
[[ -f $source_file && ! -L $source_file ]] || fail 'Local goldenman file missing or is a symbolic link.'
actual=$(gm_core sha256sum < "$source_file") || fail 'Could not hash the local payload.'
[[ ${actual%% *} == "$expected" ]] || fail 'Payload checksum mismatch.'
"$BASH" -n "$source_file" || fail 'Payload syntax check failed.'
"$BASH" "$source_file" --check-dependencies || fail 'Install the required packages and retry.'
ok 'Local release verified.'
[[ $mode != --check ]] || exit 0
bin=/usr/local/bin
target=$bin/goldenman
[[ -d $bin && ! -L $bin ]] && gm_trusted_path "$bin" >/dev/null || fail 'Expected a real /usr/local/bin directory.'
if [[ -L $target || ( -e $target && ! -f $target ) ]]; then fail 'Installation target is not a regular file.'; fi
if [[ -f $target ]] && "$trusted_cmp" -s -- "$source_file" "$target"; then ok 'This exact build is already installed.'; exit 0; fi
if [[ -e $target && $mode != --replace ]]; then fail 'A different goldenman exists. Review it, then use --replace if desired.'; fi
priv=()
if (( EUID != 0 )); then
  if privilege_tool=$(gm_trusted_command sudo) || privilege_tool=$(gm_trusted_command doas); then
    priv=("$privilege_tool")
  else
    fail 'Trusted sudo or doas executable required for installation.'
  fi
fi
as_admin() { "${priv[@]}" "$@"; }
stage=''
cleanup() { if [[ -n $stage ]]; then as_admin "${gm_core_path[rm]}" -f -- "$stage" || :; fi; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP
stage=$(as_admin "${gm_core_path[mktemp]}" "$bin/.goldenman.install.XXXXXXXX")
as_admin "${gm_core_path[install]}" -o root -g root -m 0755 -- "$source_file" "$stage"
# Verify the actual privileged staging copy before publishing it.
actual=$(as_admin "${gm_core_path[sha256sum]}" -- "$stage")
[[ ${actual%% *} == "$expected" ]] || fail 'Staged copy checksum mismatch.'
if [[ -L $target || ( -e $target && ! -f $target ) ]]; then fail 'Installation target changed to an unsupported type.'; fi
if [[ -e $target ]]; then
  [[ $mode == --replace ]] || fail 'Installation target appeared during installation.'
  rollback=$(as_admin "${gm_core_path[mktemp]}" "$bin/goldenman.rollback.XXXXXXXX")
  as_admin "${gm_core_path[install]}" -o root -g root -m 0755 -- "$target" "$rollback"
  as_admin "$trusted_cmp" -- "$target" "$rollback" || fail 'Rollback copy verification failed.'
  info "Rollback copy: $rollback"
fi
as_admin "${gm_core_path[mv]}" -fT -- "$stage" "$target"
stage=''
actual=$(gm_core sha256sum < "$target")
[[ ${actual%% *} == "$expected" ]] || fail 'Installed checksum mismatch.'
ok "Installed: $target"
"$target" --version
