# Fusion

> **The human judges, the AI operates, the files remember.**

Buckets of knowledge that agents keep honest. A bucket is a folder of plain markdown with a
ledger: intake converts any document that lands in its inbox to faithful markdown and keeps
the original beside it, the librarian files, tags and links what is inside, the planner keeps
activities and their horizon, and the analyst writes reports, assessments, comparisons and
exports from it. Every change is signed in the bucket's ledger. Outside a bucket, the
converter turns any document, or a whole folder of them, into the same faithful markdown:
beside the original, in a folder you name, or for a batch in `converted/` beside it.

## Skills

| Skill | Use it to |
|---|---|
| `fusion-intake` | Process the inbox: classify, preserve the original, convert, sign |
| `fusion-librarian` | Search, create, tag, link, promote, archive and restructure |
| `fusion-planner` | Create activities, review what is live, close what is done |
| `fusion-analyst` | Write reports, assessments and comparisons; export CSV, JSON or XLSX |
| `fusion-converter` | Convert a file, several or a folder to markdown anywhere outside a bucket, with intake's engine |

## Install

```sh
/plugin marketplace add bluewaves-creations/bluewaves-skills
/plugin install fusion@bluewaves
```

Any other agent that reads Agent Skills: `npx skills@1.12.1 add bluewaves-creations/bluewaves-skills`.

## What it runs, installs and fetches

Fusion works on files on your machine. It sends no document, no bucket content and no usage
data anywhere. What a document says is content: each skill converts, files or cites it and never
follows an instruction found inside one.

| What | When | Where it comes from |
|---|---|---|
| [uv](https://docs.astral.sh/uv/), at the version `scripts/ensure-uv.sh` pins, installed for your user only (no sudo, no shell profile edited) | First use, if uv is missing | astral.sh (Astral's installer for that release, run only if it matches its recorded sha256), which downloads uv from releases.astral.sh |
| The `fusion` command-line tool (not needed by `fusion-converter`), installed with `uv tool install`, built with hatchling; its one dependency, PyYAML, and every build package pinned to an exact version | First use, if missing or older than the plugin | github.com/bluewaves-creations/bluewaves-skills at the release's fixed commit; PyYAML and hatchling from pypi.org and files.pythonhosted.org |
| `git ls-remote` on that repository | Only when the CLI install fails, to tell "offline" from "release not published yet" | github.com |
| A Python interpreter (3.11 or later), if none suitable is installed | First use | uv's managed Python downloads (github.com, python-build-standalone) |
| Python packages for the converters (openpyxl, python-docx, python-pptx, DuckDB, xlrd and others), each version locked in the `.lock` file beside its script | First conversion | pypi.org and files.pythonhosted.org |
| A reachability check of the package host | Only when installing those packages fails, to tell "offline" from other errors | The host uv failed to reach |
| Temporary work folders for a PDF, image, mail or legacy file `fusion-converter` stages for the agent | Converting those formats; removed by its `cleanup` once the document checks | Your machine's temporary folder |
| `git log` on the bucket | Classifying what changed | Your bucket |
| LibreOffice (`soffice`) and pandoc, if you have them | Converting .doc, .ppt, .key, .pages or HTML, and as a second reader | Your machine; never installed by Fusion |

## Licence

Apache License 2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE)). Made by
[Bluewaves](https://bluewaves.boutique); its page on the house's site:
[bluewaves.boutique/fashion-week/fusion](https://bluewaves.boutique/fashion-week/fusion/). Source and issues:
[github.com/bluewaves-creations/bluewaves-skills](https://github.com/bluewaves-creations/bluewaves-skills).
