#!/usr/bin/env bash
# Prints the path of a fusion CLI at least as new as this plugin, installing it if needed.
#   fusion="$(bash scripts/ensure-fusion.sh)" && "$fusion" check
# Exit 0: fusion ready (stdout is its path). Exit 3: offline, the install command is on stderr.
# Exit 1: anything else, explained on stderr. The CLI comes from a fixed commit of this plugin's
# release, so the skills and the notary they call always match, and what installs cannot move
# as a tag can; its dependencies and build backend are pinned exactly in that commit's
# cli/fusion/pyproject.toml. Installs through uv (ensure-uv.sh).
# Shared by every bucket skill: byte-identical copies, kept so by the factory's drift gate.
set -euo pipefail

VERSION="27.0.0" # the plugin's version: released together, as tag fusion-v<VERSION>
# The release's version commit: a release is two commits, the version, then this line naming it.
COMMIT="503ba8912bfb25062d45cfa3fa6e89b0d3f08bf5"
SOURCE="git+https://github.com/bluewaves-creations/bluewaves-skills@$COMMIT#subdirectory=cli/fusion"
here="$(cd "$(dirname "$0")" && pwd)"

# at_least <installed> <wanted>: numeric, part by part; a pre-release suffix is ignored.
at_least() {
  local IFS=. i x y
  local -a have=($1) want=($2)
  for i in 0 1 2; do
    x="${have[i]:-0}" y="${want[i]:-0}"
    x="${x%%[!0-9]*}" y="${y%%[!0-9]*}"
    ((10#${x:-0} > 10#${y:-0})) && return 0
    ((10#${x:-0} < 10#${y:-0})) && return 1
  done
  return 0
}

current() {  # current <fusion>: prints its version, or nothing if it does not run
  local out
  out="$("$1" --version 2>/dev/null)" || return 0
  echo "${out##* }"
}

uv="$(bash "$here/ensure-uv.sh")" || exit $?
bin_dir="$("$uv" tool dir --bin)"

found="$(command -v fusion 2>/dev/null || true)"
[ -n "$found" ] || { [ -x "$bin_dir/fusion" ] && found="$bin_dir/fusion"; } || true
if [ -n "$found" ]; then
  have="$(current "$found")"
  if [ -n "$have" ] && at_least "$have" "$VERSION"; then
    echo "$found"
    exit 0
  fi
  echo "fusion ${have:-(unreadable)} is older than this plugin's $VERSION; upgrading..." >&2
fi

if ! command -v git >/dev/null 2>&1; then
  echo "git is needed to fetch the fusion CLI. Install git, then: $uv tool install --force \"$SOURCE\"" >&2
  exit 1
fi

echo "Installing the fusion CLI $VERSION (uv tool, user level)..." >&2
if ! "$uv" tool install --force --quiet "$SOURCE" >&2; then
  repo="https://github.com/bluewaves-creations/bluewaves-skills"
  if ! git ls-remote "$repo" HEAD >/dev/null 2>&1; then
    echo "The fusion CLI could not be fetched: $repo is unreachable. When online:" >&2
    echo "  $uv tool install --force \"$SOURCE\"" >&2
    exit 3
  fi
  if ! git ls-remote --exit-code "$repo" "refs/tags/fusion-v$VERSION" >/dev/null 2>&1; then
    echo "Release tag fusion-v$VERSION is not on $repo yet; update the plugin, or install by hand." >&2
    exit 1
  fi
  echo "uv could not install the fusion CLI. Run it yourself to see why:" >&2
  echo "  $uv tool install --force \"$SOURCE\"" >&2
  exit 1
fi

installed="$bin_dir/fusion"
have="$(current "$installed")"
if [ "$have" != "$VERSION" ]; then
  echo "Installed fusion reports '${have:-nothing}', expected $VERSION." >&2
  exit 1
fi
echo "$installed"
