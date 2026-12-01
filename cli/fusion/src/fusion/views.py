"""fusion status / today / agenda — the composed day (design spec §5)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from dataclasses import asdict
from pathlib import Path
from typing import Any

from . import bucket, hub, ledger
from .document import AURORAS, Document


def _label(value: Any, fallback: str) -> str:
    """SPEC §0: half-migrated frontmatter never crashes a composed view.
    Non-scalar values become their string form and keep composing — the
    checker's E-codes are where the document itself gets judged."""
    if not value:
        return fallback
    return value if isinstance(value, str) else str(value)


def filter_since(entries: list[ledger.Entry], since: str | None) -> list[ledger.Entry]:
    if not since:
        return entries
    if since == "last-reflection":
        last = max(
            (i for i, e in enumerate(entries) if e.verb == "reflected"),
            default=None,
        )
        return entries if last is None else entries[last + 1 :]
    return [e for e in entries if e.date >= since]


def status(root: Path, since: str | None = None) -> dict[str, Any]:
    b = bucket.load(root)
    auroras: Counter[str] = Counter()
    types: Counter[str] = Counter()
    activities: Counter[str] = Counter()
    total = 0
    for zone, rel, doc in bucket.iter_documents(root):
        total += 1
        auroras[_label(doc.aurora, "—")] += 1
        types[_label(doc.type, "—")] += 1
        if zone == "activities":
            activities[_label(doc.status, "unset")] += 1
    entries = filter_since(ledger.read(root), since)
    return {
        "bucket": b.name or root.name,
        "documents": total,
        "auroras": dict(sorted(auroras.items())),
        "types": dict(sorted(types.items())),
        "activities": dict(sorted(activities.items())),
        "ledger": [asdict(e) for e in entries[-10:]],
    }


def _hub_buckets() -> Iterator[tuple[str, Path]]:
    """Yield (bucket_name, root) for every readable hub bucket — read means
    a BUCKET.md exists, not that the bucket holds any documents yet."""
    for entry in hub.load():
        root = hub.resolve(entry)
        if not (root / "BUCKET.md").is_file():
            continue
        b = bucket.load(root)
        yield (b.name or entry.name), root


def _hub_documents() -> Iterator[tuple[str, str, Path, Document]]:
    """Yield (bucket_name, zone, rel, doc) across every readable hub bucket."""
    for name, root in _hub_buckets():
        for zone, rel, doc in bucket.iter_documents(root):
            yield name, zone, rel, doc


def missing_hub_entries() -> list[dict[str, Any]]:
    """Hub entries whose path holds no readable BUCKET.md — a bucket not
    yet cloned to this machine, moved, or gone."""
    return [
        {"name": entry.name, "path": entry.path}
        for entry in hub.load()
        if not (hub.resolve(entry) / "BUCKET.md").is_file()
    ]


def _item(
    name: str, zone: str, rel: Path, doc: Document, date: str | None = None
) -> dict[str, Any]:
    return {
        "bucket": name,
        "title": doc.title or rel.stem,
        "path": f"{zone}/{rel.as_posix()}",
        "type": doc.type,
        "aurora": doc.aurora,
        "status": doc.status,
        "date": date,
    }


def today() -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = {}
    buckets: list[str] = []
    for name, root in _hub_buckets():
        buckets.append(name)
        for zone, rel, doc in bucket.iter_documents(root):
            if "archive" in rel.parts or doc.aurora == "archive":
                continue
            is_active_activity = zone == "activities" and doc.status == "active"
            is_commitment = doc.aurora == "commitments"
            if is_active_activity or is_commitment:
                groups.setdefault(_label(doc.aurora, "—"), []).append(
                    _item(name, zone, rel, doc)
                )
    ordered = {a: groups[a] for a in AURORAS if a in groups}
    for aurora, items in groups.items():
        if aurora not in ordered:
            ordered[aurora] = items
    return {"buckets": buckets, "groups": ordered, "missing": missing_hub_entries()}


def agenda() -> dict[str, Any]:
    dated: list[dict[str, Any]] = []
    active: list[dict[str, Any]] = []
    for name, zone, rel, doc in _hub_documents():
        if "archive" in rel.parts or doc.aurora == "archive":
            continue
        fm = doc.frontmatter or {}
        raw = fm.get("due") or fm.get("date")
        if raw is not None:
            dated.append(_item(name, zone, rel, doc, date=str(raw)[:10]))
        elif zone == "activities" and doc.status == "active":
            active.append(_item(name, zone, rel, doc))
    dated.sort(key=lambda i: i["date"])
    return {"dated": dated, "active": active, "missing": missing_hub_entries()}
