#!/usr/bin/env bash
# Prints the path of a working uv, installing it for this user if needed.
#   uv="$(bash scripts/ensure-uv.sh)", then run the skill's tool with "$uv" as its SKILL.md gives it.
# Exit 0: uv ready (stdout is its path). Exit 3: offline, the install command is on stderr.
# Exit 1: anything else, explained on stderr. Never uses sudo; never edits shell profiles,
# since an agent should not change a user's shell behind their back.
# Shared by every uv skill: byte-identical copies, kept so by the factory's drift gate.
set -euo pipefail

# A fixed release, not "latest": what a user's machine runs is what was reviewed. Raised with
# every uv release the house moves to (one edit here, then each repo's dev/sync-copies.sh).
UV_VERSION="0.13.15"
# The sha256 of Astral's installer for that release, as the factory fetched it: a different
# file under the same URL is never run. The installer then checks each uv archive itself.
UV_INSTALLER_SHA256="5a0906a450d34d1fe2a5436538ca85129d0bd906a358aad064e0a4936ea4c277"
INSTALLER_URL="https://astral.sh/uv/$UV_VERSION/install.sh"
# Shown to a person who installs it themselves: fetched first, then run, as this script does.
INSTALL_COMMAND="curl -LsSf $INSTALLER_URL -o uv-install.sh && sh uv-install.sh"
bin_dir="$HOME/.local/bin"

if found="$(command -v uv 2>/dev/null)"; then
  echo "$found"
  exit 0
fi
# Installed earlier but its folder never reached this shell's PATH.
if [ -x "$bin_dir/uv" ]; then
  echo "$bin_dir/uv"
  exit 0
fi

offline() {
  echo "uv is not installed, and Astral's installer could not be downloaded." >&2
  echo "Install it yourself when online:  $INSTALL_COMMAND" >&2
  echo "(Windows PowerShell:  irm https://astral.sh/uv/$UV_VERSION/install.ps1 -OutFile uv-install.ps1; powershell -ExecutionPolicy ByPass -File uv-install.ps1)" >&2
  exit 3
}

# Hashed from stdin: a path with a backslash in it changes how sha256sum prints the hash.
lend_sha256sum=0
if command -v sha256sum >/dev/null 2>&1; then
  sha256() { sha256sum < "$1" | cut -d " " -f 1; }
elif command -v shasum >/dev/null 2>&1; then
  sha256() { shasum -a 256 < "$1" | cut -d " " -f 1; }
  # Astral's installer checks uv's archive only with sha256sum, and under --quiet skips
  # that check without a word when it is missing: it gets one, made of shasum.
  lend_sha256sum=1
else
  echo "Neither sha256sum nor shasum is available to check uv's installer." >&2
  echo "Install uv yourself: $INSTALL_COMMAND" >&2
  exit 1
fi

installer="$(mktemp)"
lent=""
trap 'rm -rf "$installer" ${lent:+"$lent"}' EXIT
if command -v curl >/dev/null 2>&1; then
  curl -LsSf "$INSTALLER_URL" -o "$installer" 2>/dev/null || offline
elif command -v wget >/dev/null 2>&1; then
  wget -qO "$installer" "$INSTALLER_URL" 2>/dev/null || offline
else
  echo "Neither curl nor wget is available to fetch uv. Install uv: $INSTALL_COMMAND" >&2
  exit 1
fi

got="$(sha256 "$installer")"
if [ "$got" != "$UV_INSTALLER_SHA256" ]; then
  echo "uv's installer at $INSTALLER_URL differs from the one reviewed; not run." >&2
  echo "  expected sha256 $UV_INSTALLER_SHA256" >&2
  echo "  received sha256 $got" >&2
  exit 1
fi

installer_path="$PATH"
if [ "$lend_sha256sum" = 1 ]; then
  lent="$(mktemp -d)"
  printf '#!/bin/sh\nexec shasum -a 256 "$@"\n' > "$lent/sha256sum"
  chmod +x "$lent/sha256sum"
  installer_path="$lent:$PATH"
fi

echo "Installing uv into $bin_dir (Astral's installer, user level)..." >&2
if ! PATH="$installer_path" UV_INSTALL_DIR="$bin_dir" UV_NO_MODIFY_PATH=1 sh "$installer" --quiet >&2; then
  echo "Astral's installer failed. Install uv yourself: $INSTALL_COMMAND" >&2
  exit 1
fi
"$bin_dir/uv" --version >&2
echo "$bin_dir/uv"
