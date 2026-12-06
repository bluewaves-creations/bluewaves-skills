#!/usr/bin/env python3
"""The seal every eval agent of this repo runs under (Claude Code's Bash sandbox, Seatbelt
on macOS, bubblewrap on Linux), added to the settings a harness passes with `--settings`.

Deny rules on Write and Edit never covered a shell command, so the sandbox holds Bash too:
it writes only in the run's own folder (the sandbox's working directory), reads nothing in
the owner's home, reaches no host, never retries unsandboxed and refuses to start without
the sandbox. The permissions deny the file tools the home and every write.

    python3 dev/sandbox.py '<settings json>'   prints those settings, sealed
"""

import json
import sys

SANDBOX = {
    "enabled": True,
    "autoAllowBashIfSandboxed": True,
    "allowUnsandboxedCommands": False,
    "failIfUnavailable": True,
    "filesystem": {"denyRead": ["~"]},
    "network": {"strictAllowlist": True, "allowedDomains": []},
}
# an eval agent reads its run folder and the skills it loads, and writes nothing by tool
DENY = ["Write", "Edit", "NotebookEdit", "Read(~/**)", "Bash(*secrets*)"]


def sealed(settings: dict) -> dict:
    """The settings with the sandbox and the denials added; a harness's own sandbox key is
    refused, so no harness runs with a weaker one."""
    if "sandbox" in settings:
        raise ValueError(
            "a harness sets no sandbox of its own: dev/sandbox.py is the one"
        )
    permissions = dict(settings.get("permissions", {}))
    permissions["deny"] = [*permissions.get("deny", []), *DENY]
    return {**settings, "permissions": permissions, "sandbox": SANDBOX}


if __name__ == "__main__":
    print(json.dumps(sealed(json.loads(sys.argv[1]))))
