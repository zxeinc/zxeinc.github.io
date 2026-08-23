"""Commit a reviewed, explicit batch of evidence media.

The specifications below are decisions made after viewing the generated
contact sheets.  This helper only avoids mechanical copy/paste mistakes in the
media index and appearance log; it is not an image-recognition tool.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "data/wiki/media/first_20_media.json"
APPEARANCES = ROOT / "data/wiki/appearances.jsonl"
RECORDS = ROOT / "data/tiktok/records/rebuild_2026-08-19"
SPECS = [
    ("med-rb-0116", "app-rb-0131", "loc-0022-gryazevye-ugodya", "TT-0044", "00:00:25.233", "location", "Грязевые угодья, к которым стремятся мопсосвины."),
    ("med-rb-0117", "app-rb-0132", "loc-0009-zabytoe-vysokogore", "TT-0019", "00:00:13.333", "location", "Горный пейзаж Забытого высокогорья."),
    ("med-rb-0118", "app-rb-0133", "obj-0018-kolokol", "TT-0021", "00:00:06.099", "object", "Колокол в строительной сцене с засадой сошек."),
    ("med-rb-0119", "app-rb-0134", "loc-0015-logovo-pod-krivoy-goroy", "TT-0027", "00:00:03.400", "location", "Логово, где собирается Орден Босых Ведьм."),
    ("med-rb-0120", "app-rb-0135", "loc-0002-ogorod", "TT-0002", "00:00:10.543", "location", "Огород Бабы Жули у деревянного дома."),
    ("med-rb-0121", "app-rb-0136", "obj-0037-obsidianovye-bliny", "TT-0052", "00:00:09.000", "object", "Стопка обсидиановых блинов в упражнении Реутеня."),
    ("med-rb-0122", "app-rb-0137", "obj-0038-utyazhelyaly", "TT-0052", "00:00:13.599", "object", "Утяжелялы по сторонам Реутеня в упражнении."),
    ("med-rb-0123", "app-rb-0138", "obj-0021-ovsyanye-yadryshki", "TT-0025", "00:00:04.800", "object", "Овсяные ядрышки рассыпаны перед Горбатым крупоедом."),
    ("med-rb-0124", "app-rb-0139", "obj-0014-kollektsiya-skorlupok", "TT-0015", "00:00:10.399", "object", "Коллекция скорлупок в надёжном месте Доктора Эпикантуса."),
    ("med-rb-0125", "app-rb-0140", "obj-0027-poteryannye-zhemchuzhiny", "TT-0033", "00:00:16.440", "object", "Потерянные жемчужины на тропе у Бутыльона."),
    ("med-rb-0126", "app-rb-0141", "ent-0009-mat", "TT-0001", "00:00:11.774", "appearance", "Мать держит Бурлежку перед камерой."),
    ("med-rb-0127", "app-rb-0142", "obj-0025-parovoe-dvygalo", "TT-0030", "00:00:07.466", "object", "Паровое двигало с колёсами и дымящей трубой."),
    ("med-rb-0128", "app-rb-0143", "loc-0019-pochtamt", "TT-0034", "00:00:02.066", "location", "Почтамт у каменной стены, к которому идут сошки."),
    ("med-rb-0129", "app-rb-0144", "loc-0016-psarnya", "TT-0027", "00:00:33.066", "location", "Псарня с волками и братом Евдокии."),
    ("med-rb-0130", "app-rb-0145", "obj-0015-pyatki", "TT-0017", "00:00:04.933", "object", "Показаны мягкие и нежные пятки адресата."),
    ("med-rb-0131", "app-rb-0146", "loc-0024-sankt-peterburg", "TT-0050", "00:00:08.000", "location", "Санкт-Петербург у воды с золотым шпилем."),
    ("med-rb-0132", "app-rb-0147", "loc-0003-doroga", "TT-0003", "00:00:08.248", "location", "Дорога у Багетного сквера, которую первые духи не умеют переходить без помощи."),
    ("med-rb-0133", "app-rb-0148", "obj-0020-svezhiy-ukrop", "TT-0023", "00:00:09.466", "object", "Свежий укроп в руке перед Колбасным стражем."),
    ("med-rb-0134", "app-rb-0149", "loc-0012-spektralnyy-kolodets", "TT-0020", "00:00:09.533", "location", "Светящийся Спектральный колодец в лесной чаще."),
    ("med-rb-0135", "app-rb-0150", "obj-0030-uravnenie-vremeni", "TT-0036", "00:00:07.533", "object", "Уравнение времени на листе над каменным пьедесталом."),
]


def archive_id(video_id: str) -> str:
    card = (RECORDS / f"{video_id}.md").read_text(encoding="utf-8")
    return re.search(r"/video/(\d+)", card).group(1)


def nearest_frame(archive: str, timecode: str) -> Path:
    target = sum(float(part) * factor for part, factor in zip(timecode.split(":"), (3600, 60, 1)))
    candidates = []
    for path in (ROOT / "data/tiktok/derived" / archive / "frames").glob("frame_*.png"):
        match = re.search(r"_(\d+(?:\.\d+)?)ms\.png$", path.name)
        if match:
            candidates.append((abs(float(match.group(1)) / 1000 - target), path))
    return min(candidates, key=lambda pair: pair[0])[1]


def main() -> None:
    media = json.loads(MEDIA.read_text(encoding="utf-8"))
    appearances = [json.loads(line) for line in APPEARANCES.read_text(encoding="utf-8").splitlines() if line.strip()]
    known_media, known_appearances = {item["id"] for item in media}, {item["id"] for item in appearances}
    created = []
    for media_id, appearance_id, entity_id, video_id, timecode, kind, caption in SPECS:
        if media_id in known_media or appearance_id in known_appearances:
            continue
        archive = archive_id(video_id)
        raw = ROOT / "data/tiktok/raw" / f"{archive}.mp4"
        frame = nearest_frame(archive, timecode)
        source_url = f"https://www.tiktok.com/@zazer_kalye/video/{archive}"
        media.append({
            "id": media_id, "video_id": video_id, "frame": str(frame.relative_to(ROOT)).replace("\\", "/"),
            "timestamp": timecode, "source_url": source_url,
            "source_sha256": hashlib.sha256(raw.read_bytes()).hexdigest().upper(),
            "type": kind, "caption": caption, "status": "direct_canon",
        })
        appearances.append({
            "id": appearance_id, "entity_id": entity_id, "media_id": media_id, "video_id": video_id,
            "start": timecode, "end": timecode, "relation": "name_and_image_same_source",
            "description": caption, "confidence": "high", "status": "direct_canon",
        })
        created.append((media_id, entity_id))
    MEDIA.write_text(json.dumps(media, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    APPEARANCES.write_text("\n".join(json.dumps(item, ensure_ascii=False) for item in appearances) + "\n", encoding="utf-8")
    print(json.dumps({"created": created}, ensure_ascii=False))


if __name__ == "__main__":
    main()
