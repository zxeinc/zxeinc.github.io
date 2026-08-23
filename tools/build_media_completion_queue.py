"""Create a non-canonical visual-review queue for published wiki articles.

The tool never assigns a frame to an entity. It lists evidence timecodes from
the entity's own facts and direct relations so an editor can inspect the
original scene, including a crowded or background appearance, before adding a
media object and an appearance.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WIKI = ROOT / "data/wiki"
ENTITY_DIR = WIKI / "entities"
OUTPUT = WIKI / "MEDIA_COMPLETION_QUEUE.md"
DECISIONS = WIKI / "MEDIA_REVIEW_DECISIONS.jsonl"
FACT = re.compile(r"^- (TT-\d+), (\d{2}:\d{2}:\d{2}\.\d{3})(?:–(\d{2}:\d{2}:\d{2}\.\d{3}))?:", re.MULTILINE)


def entity_card(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    title = next(line[2:].strip() for line in text.splitlines() if line.startswith("# "))
    entity_id = re.search(r"^- ID: `?(.+?)`?$", text, re.MULTILINE).group(1)
    entity_type = re.search(r"^- Тип: (.+)$", text, re.MULTILINE).group(1)
    state = re.search(r"^- Состояние: (.+)$", text, re.MULTILINE).group(1)
    hidden = "не публиковать" in state.lower() or "временная" in state.lower()
    return {
        "id": entity_id,
        "name": title,
        "type": entity_type,
        "hidden": hidden,
        "facts": [(video_id, start, end or start) for video_id, start, end in FACT.findall(text)],
    }


def main() -> None:
    entities = {
        card["id"]: card
        for card in (entity_card(path) for path in ENTITY_DIR.glob("*.md") if path.name != "README.md")
    }
    appearances = [json.loads(line) for line in (WIKI / "appearances.jsonl").read_text(encoding="utf-8").splitlines() if line]
    relations = [json.loads(line) for line in (WIKI / "relations/relations.jsonl").read_text(encoding="utf-8").splitlines() if line]
    decisions = {
        item["entity_id"]: item
        for item in (
            json.loads(line)
            for line in (DECISIONS.read_text(encoding="utf-8").splitlines() if DECISIONS.exists() else [])
            if line.strip()
        )
    }
    with_media = {item["entity_id"] for item in appearances}
    relation_sources: dict[str, list[tuple[str, str, str, str]]] = defaultdict(list)
    for relation in relations:
        evidence = relation["evidence"]
        for entity_id in {relation["from_id"], relation["to_id"]}:
            relation_sources[entity_id].append((evidence["video_id"], evidence["start"], evidence.get("end", evidence["start"]), relation["id"]))

    reviewed_without_media = {
        entity_id for entity_id, decision in decisions.items()
        if decision["decision"] in {"not_shown", "not_applicable"}
    }
    missing = [
        entity for entity in entities.values()
        if not entity["hidden"] and entity["id"] not in with_media and entity["id"] not in reviewed_without_media
    ]
    lines = [
        "# Очередь подбора доказательных кадров",
        "",
        "Этот файл не добавляет медиа в канон. Каждая строка ниже требует просмотра исходного ролика и только после этого — создания `media`-объекта и `appearance` с точным кадром.",
        "",
        f"На момент формирования: {len(missing)} опубликованных статей ожидают решения о доказательном кадре.",
        f"Отдельно закрыто без кадра: {len(reviewed_without_media)}. Эти записи прямо названы, но в проверенной сцене не показаны отдельно или не требуют собственного изображения.",
        "",
    ]
    for entity in sorted(missing, key=lambda item: item["name"].casefold()):
        candidates = [(*item, "наблюдение") for item in entity["facts"]]
        candidates.extend([(*item[:3], f"связь {item[3]}") for item in relation_sources[entity["id"]]])
        unique = list(dict.fromkeys(candidates))
        lines.extend([f"## {entity['name']} — `{entity['id']}`", "", f"**Тип:** {entity['type']}  ", "**Статус:** ожидает визуальной проверки  "])
        if unique:
            lines.append("**Кандидаты для просмотра:**")
            for video_id, start, end, reason in unique:
                lines.append(f"- {video_id}, {start}–{end} ({reason}); проверить полный кадр и фон сцены.")
        else:
            lines.append("**Кандидаты для просмотра:** в карточке и связях нет таймкода. Требуется возврат к карте полноты ролика.")
        lines.extend(["", "**Решение визуальной проверки:**", "", "- [ ] объект показан: добавить кадр, медиа-объект и появление;", "- [ ] объект прямо назван, но не показан: оставить без кадра с явной пометкой в статье;", "- [ ] нужна дополнительная проверка: указать ролик, таймкод и причину.", ""])
    batches: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for entity in missing:
        candidates = [(*item, "наблюдение") for item in entity["facts"]]
        candidates.extend([(*item[:3], f"связь {item[3]}") for item in relation_sources[entity["id"]]])
        for video_id, start, end, _ in dict.fromkeys(candidates):
            batches[video_id].append((entity["name"], start, end))
    lines.extend(["# Пакеты сцен для экономной сверки", "", "Этот сводный список не заменяет карточки выше. Он показывает, какие несколько статей можно проверить за один просмотр одного ролика.", ""])
    for video_id, items in sorted(batches.items(), key=lambda pair: (-len({item[0] for item in pair[1]}), pair[0])):
        names = sorted({item[0] for item in items})
        if len(names) < 2:
            continue
        start = min(item[1] for item in items)
        end = max(item[2] for item in items)
        lines.append(f"- **{video_id}**, {start}–{end}: {', '.join(names)}.")
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"missing_media": len(missing), "output": str(OUTPUT)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
