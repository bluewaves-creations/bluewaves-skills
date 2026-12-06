# fusion — the notary of the Fusion Convention

The reference CLI. It records, checks, and composes; it never judges —
judgment belongs to the skill family. Buckets that follow
[the convention](../../dev/fusion/SPEC.md) are Fusion whether or not this tool ever
touches them.

## Install

You rarely install it yourself: each Fusion skill carries `scripts/ensure-fusion.sh`,
which installs the CLI released with the plugin the first time a skill needs it, and
upgrades an older one. Install the skills through the
[Bluewaves marketplace](../../README.md#install).

By hand, the same release through [uv](https://docs.astral.sh/uv/):

```sh
uv tool install --force "git+https://github.com/bluewaves-creations/bluewaves-skills@fusion-v27.0.1#subdirectory=cli/fusion"
fusion --version
```

The CLI and the plugin share one version, read from
`plugins/fusion/.claude-plugin/plugin.json`, and are released together as the tag
`fusion-v<version>`. The CLI installs no skills.

## The eight commands (there is no ninth)

| Command | Does |
|---|---|
| `fusion new <path>` | Scaffold a complete bucket + register it in the hub |
| `fusion hub` | List / register (`add <path>`) / retire (`remove <name>`) buckets |
| `fusion log <verb> <object>` | Append a ledger entry — the only writer. No args: read the ledger |
| `fusion index [path]` | Regenerate `INDEX.md` in `library/` and `activities/` |
| `fusion check [path]` | Audit a bucket against SPEC §11 — exit 1 on errors |
| `fusion status [path]` | One bucket at a glance |
| `fusion today` | The composed day, across every bucket in the hub |
| `fusion agenda` | The wider horizon — dated and active, across the hub |

Every command takes `--json` (agents parse, never scrape). `log`, `new`,
and `index` take `--as <actor>`; the pen defaults to `FUSION_ACTOR`, then
the OS username. `status` and `log` take `--since <date|last-reflection>`.
`log` also takes `--bucket` (resolves the ledger; default: walk up from the current directory).
The hub lives at `~/.fusion/hub.md` (`FUSION_HUB` overrides).

## Development

```sh
cd cli/fusion
uv run pytest        # the suite; golden tests run against dev/fusion/examples/crazy-ones
uv run ruff check && uv run ruff format --check && uv run mypy
uv run fusion check ../../dev/fusion/examples/crazy-ones
```

`uv run pytest dev/fusion/bootstrap/tests` (from the repo root, with pytest) proves the
skills' bootstrap installs this CLI from a release tag, in a sealed temporary HOME.
