"""Audit internal-link variants in the generated public wiki snapshot.

The React renderer links text by these variants at runtime.  A collision would
silently send a reader to the first matching article, so this check is a cheap
replacement for manually clicking every name in every story.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "src/generated/wiki-data.json"


def main() -> None:
    data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    entities = [item for item in data["entities"] if not item.get("hidden")]
    variants: dict[str, set[str]] = defaultdict(set)
    slugs: dict[str, list[str]] = defaultdict(list)
    issues = []
    for entity in entities:
        slug = entity.get("slug", "")
        if not slug:
            issues.append({"kind": "missing_slug", "id": entity["id"]})
        slugs[slug].append(entity["id"])
        terms = set(entity.get("link_variants") or [])
        if entity["name"] not in terms:
            issues.append({"kind": "canonical_name_not_linkable", "id": entity["id"], "name": entity["name"]})
        for term in terms:
            if term.strip():
                variants[term.casefold()].add(entity["id"])
    for slug, ids in slugs.items():
        if slug and len(ids) > 1:
            issues.append({"kind": "duplicate_slug", "slug": slug, "ids": ids})
    for variant, ids in variants.items():
        if len(ids) > 1:
            issues.append({"kind": "ambiguous_link_variant", "variant": variant, "ids": sorted(ids)})
    print(json.dumps({
        "public_entities": len(entities),
        "link_variants": sum(len(item.get("link_variants") or []) for item in entities),
        "issues": len(issues),
        "issue_counts": {kind: sum(item["kind"] == kind for item in issues) for kind in sorted({item["kind"] for item in issues})},
        "items": issues,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
