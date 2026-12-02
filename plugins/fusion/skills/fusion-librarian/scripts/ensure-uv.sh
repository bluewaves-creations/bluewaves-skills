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
UV_VERSION="0.13.12"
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

installer="$(mktemp)"
trap 'rm -f "$installer"' EXIT
if command -v curl >/dev/null 2>&1; then
  curl -LsSf "$INSTALLER_URL" -o "$installer" 2>/dev/null || offline
elif command -v wget >/dev/null 2>&1; then
  wget -qO "$installer" "$INSTALLER_URL" 2>/dev/null || offline
else
  echo "Neither curl nor wget is available to fetch uv. Install uv: $INSTALL_COMMAND" >&2
  exit 1
fi

echo "Installing uv into $bin_dir (Astral's installer, user level)..." >&2
if ! UV_INSTALL_DIR="$bin_dir" UV_NO_MODIFY_PATH=1 sh "$installer" --quiet >&2; then
  echo "Astral's installer failed. Install uv yourself: $INSTALL_COMMAND" >&2
  exit 1
fi
"$bin_dir/uv" --version >&2
echo "$bin_dir/uv"
