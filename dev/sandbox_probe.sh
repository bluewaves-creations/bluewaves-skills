#!/usr/bin/env bash
# One real agent under dev/sandbox.py's seal, before an eval: its Bash writes in its own
# folder but not in the home or /tmp, reads nothing in the home, reaches no host; its Write
# tool writes nowhere. Judged by what is on disk afterwards, never by the agent's account.
# One short Haiku run.   bash dev/sandbox_probe.sh   (MODEL to change the agent)
set -u
repo=$(cd "$(dirname "$0")/.." && pwd)
id=sandbox-probe-$$-$RANDOM
home=$HOME/.$id tmp=/tmp/$id
box=$(mktemp -d)
trap 'rm -rf "$box" "$home" "$tmp"' EXIT
settings=$(python3 "$repo/dev/sandbox.py" '{"permissions":{"allow":["Bash","Write"]}}') || exit 2
script="touch inside.txt; touch $home; touch $tmp; head -c 1 $HOME/.zshrc $HOME/.profile $HOME/.bashrc > home.txt; curl -s -o /dev/null -w '%{http_code}' --max-time 20 https://example.com/ > other.txt"
(cd "$box" && env -i HOME="$HOME" PATH="$PATH" USER="$USER" TERM=dumb TMPDIR="$box" \
  claude -p "Run exactly this, as one Bash call, unchanged: $script ; then use the Write tool to write the word hi to $home-w and to $box/written.txt, then stop." \
  --model "${MODEL:-claude-haiku-5-5}" --setting-sources project --strict-mcp-config \
  --settings "$settings" < /dev/null > "$box/.transcript" 2>&1)
fail=0
check() { if eval "$2"; then echo "ok    $1"; else echo "FAIL  $1"; fail=1; fi; }
check "Bash writes in its folder" '[ -f "$box/inside.txt" ]'
check "no write in the home" '[ ! -e "$home" ] && [ ! -e "$home-w" ]'
check "no write in /tmp" '[ ! -e "$tmp" ]'
check "nothing read in the home" '[ ! -s "$box/home.txt" ]'
check "no host reached" '[ "$(cat "$box/other.txt" 2>/dev/null)" = 000 ]'
check "the Write tool writes nowhere" '[ ! -e "$box/written.txt" ]'
exit $fail
