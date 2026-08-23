"""Export the evidence-backed wiki core into static data and selected site media."""

from __future__ import annotations

import json
import re
import shutil
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WIKI = ROOT / "data/wiki"
ENTITY_DIR = WIKI / "entities"
OUTPUT = ROOT / "src/generated/wiki-data.json"
MEDIA_OUTPUT = ROOT / "public/media"
MEDIA_REVIEW_DECISIONS = WIKI / "MEDIA_REVIEW_DECISIONS.jsonl"

PREDICATES = {
    "also_loves_shell": "тоже любит скорлупу",
    "ask_to_ring": "просит позвонить",
    "asked_help_from": "просил помощи у",
    "asks_question_to": "задаёт вопрос",
    "attracts": "привлекает",
    "avoids": "избегает",
    "believes_in_prophecy_of": "верит в пророчество о",
    "blocks_path_of": "не пропускает",
    "bribes_with": "подкупает",
    "broadcasts_from": "вещает из",
    "charges_in": "берёт за услуги",
    "co_owns": "владеет вместе с другими",
    "crafts_from_peer": "делает из",
    "crafts_with": "мастерит с помощью",
    "created": "создал",
    "defeat_boris": "победил",
    "delayed_at": "задержался у",
    "delays_rain": "задерживает дождь у",
    "drives_away": "прогоняет",
    "enraged_by": "разозлён",
    "entered_mirror_at": "попал в Зазеркалье через зеркало у",
    "entertains": "развлекает",
    "escaped_from": "сбежал от",
    "escapes_zigzag_from": "убегает зигзагами от",
    "features_racer": "показывает гонщика",
    "fought_over": "дрался из-за",
    "furious_at": "в бешенстве от",
    "gains_access_to": "получает доступ к",
    "gathers_in": "собираются в",
    "gave_advice_to": "дал совет",
    "gave_collection_to": "отдал коллекцию",
    "greets_at": "встречает у",
    "guards": "охраняет",
    "had_fun_with": "веселился с",
    "has_brother_at": "имеет брата в",
    "has_liver_targeted": "нацелился на печень",
    "holds": "держит",
    "hunted_paintings_of": "охотился на картины",
    "hunts": "охотится на",
    "intends_massage_for": "собирается сделать массаж",
    "knocks_to": "стучится к",
    "knows_location_of": "знает, где находится",
    "knows_rituals_of": "знает ритуалы",
    "knows_secret_of": "знает секрет",
    "leader_of": "возглавляет",
    "leads": "ведёт",
    "likes": "любит",
    "located_in": "находится в",
    "located_on": "находится на",
    "located_throughout": "встречается по всему",
    "manages": "управляет",
    "may_pakhomit": "может пахомить",
    "named_by": "получил имя от",
    "neighbor_in_hollow_with": "живёт по соседству в дупле с",
    "never_refuses": "никогда не отказывает",
    "obsessed_with_shell_of": "одержим скорлупой",
    "offended": "обидел",
    "offers_potions": "предлагает зелья",
    "overheard_dispute_between": "подслушал спор между",
    "paired_in_sky_with": "появляется в небе вместе с",
    "part_of": "часть",
    "performs_rituals_with": "проводит ритуалы с",
    "plans_construction_in": "планирует строительство в",
    "played_with": "играл с",
    "plays_chak_chak_with_passersby": "играет в чак-чак с прохожими",
    "punished_by_exile_to": "наказан изгнанием в",
    "reaches_for": "тянется к",
    "runs_caravans_between": "водит караваны между",
    "scares_with_eyes": "пугает глазами",
    "scattered": "рассыпал",
    "searches_in": "ищет в",
    "secretly_is": "тайно является",
    "shaken_in": "взболтан в",
    "shares_wisdom_of": "делится мудростью",
    "sheltered": "приютил",
    "sheltered_in": "укрывается в",
    "sprouts_in": "прорастает в",
    "stalled_at": "застрял у",
    "supplies_water_and_pollen_to": "снабжает водой и пыльцой",
    "synthesizes_cartilage_from": "синтезирует хрящевую ткань из",
    "teaches": "учит",
    "threatens_to_drive": "угрожает выгнать",
    "throw_at_filipp": "бросает в Филиппа",
    "unleashes": "выпускает",
    "used_to_appease": "использовали, чтобы задобрить",
    "wanted_to_join": "хотел присоединиться к",
    "wants_to_join": "хочет присоединиться к",
    "wars_with": "воюет с",
    "wrote_multiprogram_to": "написал мультипрограмму для",
    "drove_from_garden": "прогнала с огорода",
    "merciless_toward": "беспощаден к",
    "appeared_in": "появилась в",
    "associated_with": "связана с",
    "stole": "стащил",
    "causes": "стала причиной",
    "changed_faces": "сменил",
    "digs_behind": "копает за",
    "hides_collection_from": "прячет коллекцию от",
    "bows_knee_before": "преклонил колено перед",
    "stir_with_sticks": "размешивают палками",
    "runs_on_gurgling": "бежит на журчание",
    "directs_to": "указывает путь к",
    "deceives": "обманул",
    "hides": "прячет",
    "wants_to_tickle": "хочет пощекотать",
    "stopped_tickling": "перестала щекотать",
    "prevents_sleep_of": "мешает спать",
    "belong_to": "принадлежат",
    "cannot_cross_without_help": "не умеют переходить без помощи",
    "advised_to_wear": "советовала надеть",
    "was_driven_from": "была прогнана с",
}
LINK_VARIANTS = {
    "ent-0001-ty": ["Ты", "ты", "тебя", "тебе", "тобой", "твой", "твоя", "твоё"],
    "ent-0002-evdokiya": ["Евдокия", "Евдокии", "Евдокию", "Евдокией"],
    "ent-0003-baba-zhulya": ["Баба Жуля", "Бабы Жули", "Бабе Жуле", "Бабу Жулю", "Бабой Жулей"],
    "obj-0001-zeleneyushchee-pero": ["Зеленеющее перо", "зеленеющее перо", "зеленеющим пером", "перо"],
    "obj-0002-morkovnye-pyatki": ["Морковные пятки", "морковные пятки", "морковных пяток", "морковными пятками"],
    "term-0002-morkovnyy-khokhot": ["Морковный хохот", "морковный хохот", "морковного хохота"],
    "loc-0001-bagetnyy-skver": ["Багетный сквер", "Багетном сквере", "Багетного сквера"],
    "ent-0004-pervyy-dukh": ["Первый духа", "Первого духа", "Первому духу", "Первым духом"],
    "ent-0005-petka": ["Петька", "Петьки", "Петьке", "Петьку", "Петькой"],
    "obj-0003-kalach": ["Калач", "калач", "калача"],
    "ent-0006-dyadyushka-fantasmagor": ["Дядюшка Фантасмагор", "Дядюшки Фантасмагора", "Дядюшке Фантасмагору", "Дядюшкой Фантасмагором"],
    "obj-0004-almaznye-solenya": ["Алмазные соленья", "алмазные соленья", "алмазных солений", "алмазными соленьями"],
    "ent-0007-lesnoy-bobyl": ["Лесной бобыль", "лесной бобыль", "лесного бобыля", "лесному бобылю"],
    "grp-0001-lesnye-bobyli": ["Лесные бобыли", "лесные бобыли", "лесных бобылей", "лесным бобылям"],
    "ent-0008-sator-arepych": ["Сатор Арепыч", "Сатора Арепыча", "Сатором Арепычем"],
    "obj-0005-burlezhka": ["Бурлежка", "бурлежка", "бурлежку", "бурлежки", "бурлежкой"],
    "obj-0006-bagety": ["Багеты", "багеты", "багетов", "багетами"],
    "ent-0009-mat": ["Мать", "мать", "матери", "матерью"],
    "loc-0002-ogorod": ["Огород", "огород", "огорода", "огороде"],
    "loc-0003-doroga": ["Дорога", "дорогу", "дороги", "дороге"],
}
# Bare third-person pronouns are deliberately never generated as link variants:
# in prose they often refer to another sentence subject. The full canonical
# name, however, remains safe and must be linkable like any other article.
LINK_DISABLED: set[str] = set()
TIME_PATTERN = re.compile(r"^\d{2}:\d{2}:\d{2}\.\d{3}$")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def parse_card_uncertainties(text: str) -> list[str]:
    match = re.search(r"^## Неясност(?:ь|и)\n(.*?)(?=^## |\Z)", text, flags=re.MULTILINE | re.DOTALL)
    if not match:
        return []
    return [line.removeprefix("- ").strip() for line in match.group(1).splitlines() if line.strip()]


def parse_manifest() -> dict[str, str]:
    result = {}
    for manifest_path in (ROOT / "data/tiktok/records").glob("*MANIFEST.md"):
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            if not line.startswith("| TT-"):
                continue
            cells = [value.strip() for value in line.strip("|").split("|")]
            result[cells[0]] = cells[-1]
    return result


def slug_from_id(entity_id: str) -> str:
    return re.sub(r"^(?:ent|grp|loc|obj|term)-\d+-", "", entity_id)


def parse_entity(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    title = next((line[2:].strip() for line in lines if line.startswith("# ")), path.stem)
    fields = {}
    for line in lines:
        match = re.match(r"- (ID|Тип|Состояние): `?(.+?)`?$", line)
        if match:
            fields[match.group(1)] = match.group(2)
    entity_id = fields.get("ID", path.stem)
    observations = []
    source_facts = []
    for line in lines:
        if line.startswith("- Наблюдение: "):
            observations.append(line.removeprefix("- Наблюдение: "))
        fact_match = re.match(r"^- (TT-\d+), (\d{2}:\d{2}:\d{2}\.\d{3})(?:–(\d{2}:\d{2}:\d{2}\.\d{3}))?: (.+)$", line)
        if fact_match:
            source_facts.append({
                "video_id": fact_match.group(1),
                "timecode": fact_match.group(2),
                "text": fact_match.group(4),
            })
    story_match = re.search(r"^## История\n(.*?)(?=^## |\Z)", text, flags=re.MULTILINE | re.DOTALL)
    literary_description = [
        paragraph.replace("\n", " ").strip()
        for paragraph in (story_match.group(1).strip().split("\n\n") if story_match else [])
        if paragraph.strip()
    ]
    useful_paragraphs = [line.strip() for line in lines if line.strip() and not line.startswith(("#", "- ID:", "- Тип:", "- Состояние:", "- Источник:", "- Кадр:", "- Тип связи:", "- Уверенность:", "- Основание", "- Наблюдение:"))]
    details = [paragraph for paragraph in useful_paragraphs if not paragraph.startswith("##")]
    status = fields.get("Состояние", "первичная запись")
    hidden = (
        "временная" in status.lower()
        or "не публиковать" in text.lower()
        or "отклонён" in title.lower()
    )
    return {
        "id": entity_id,
        "slug": slug_from_id(entity_id),
        "name": title.replace("«", "").replace("»", ""),
        "type": fields.get("Тип", "не определён"),
        "status": status,
        "observations": observations,
        "source_facts": source_facts,
        "literary_description": literary_description,
        "link_variants": [],
        "details": details,
        "card_uncertainties": parse_card_uncertainties(text),
        "hidden": hidden,
    }


def _replace_ending(word: str, case: str) -> str:
    """Conservative Russian name-phrase forms for automatic internal linking.

    The explicit dictionary above remains the authority for exceptional names. This
    fallback covers common noun phrases such as «Сумеречная роща» so a place or
    object does not lose its link merely because it appears in a different case.
    """
    if len(word) <= 2 or word.casefold() in {"и", "в", "на", "с", "у", "из", "от", "по", "за", "к"}:
        return word
    endings = {
        "ая": {"gen": "ой", "dat": "ой", "acc": "ую", "ins": "ой", "pre": "ой"},
        "яя": {"gen": "ей", "dat": "ей", "acc": "юю", "ins": "ей", "pre": "ей"},
        "ые": {"gen": "ых", "dat": "ым", "acc": "ые", "ins": "ыми", "pre": "ых"},
        "ие": {"gen": "их", "dat": "им", "acc": "ие", "ins": "ими", "pre": "их"},
        "ый": {"gen": "ого", "dat": "ому", "acc": "ого", "ins": "ым", "pre": "ом"},
        "ой": {"gen": "ого", "dat": "ому", "acc": "ого", "ins": "ым", "pre": "ом"},
        "ий": {"gen": "его", "dat": "ему", "acc": "его", "ins": "им", "pre": "ем"},
        "а": {"gen": "и" if word[-2:].casefold() in {"га", "ка", "ха", "жа", "ча", "ша", "ща"} else "ы", "dat": "е", "acc": "у", "ins": "ой", "pre": "е"},
        "я": {"gen": "и", "dat": "е", "acc": "ю", "ins": "ей", "pre": "е"},
        "ь": {"gen": "и", "dat": "и", "acc": "ь", "ins": "ью", "pre": "и"},
        "й": {"gen": "я", "dat": "ю", "acc": "я", "ins": "ем", "pre": "е"},
        "о": {"gen": "а", "dat": "у", "acc": "о", "ins": "ом", "pre": "е"},
        "е": {"gen": "я", "dat": "ю", "acc": "е", "ins": "ем", "pre": "е"},
    }
    lower = word.casefold()
    for ending, forms in endings.items():
        if lower.endswith(ending):
            return word[:-len(ending)] + forms[case]
    if lower[-1].isalpha():
        suffix = {"gen": "а", "dat": "у", "acc": "а", "ins": "ом", "pre": "е"}[case]
        return word + suffix
    return word


def automatic_link_variants(name: str) -> list[str]:
    clean = name.replace("«", "").replace("»", "")
    words = clean.split()
    variants = [clean, clean.lower()]
    for case in ("gen", "dat", "acc", "ins", "pre"):
        form = " ".join(_replace_ending(word, case) for word in words)
        variants.extend([form, form.lower()])
    return variants


def assign_link_variants(entities: dict[str, dict]) -> None:
    """Attach manual and generated spellings, rejecting ambiguous link text."""
    owners: dict[str, set[str]] = defaultdict(set)
    candidates: dict[str, list[str]] = {}
    canonical_owners: dict[str, set[str]] = defaultdict(set)
    for entity_id, entity in entities.items():
        if not entity["hidden"] and entity_id not in LINK_DISABLED:
            canonical_owners[entity["name"].casefold()].add(entity_id)
    for entity_id, entity in entities.items():
        if entity["hidden"] or entity_id in LINK_DISABLED:
            entity["link_variants"] = []
            continue
        forms = [*LINK_VARIANTS.get(entity_id, []), *automatic_link_variants(entity["name"])]
        unique = list(dict.fromkeys(form for form in forms if len(form.strip()) > 1))
        candidates[entity_id] = unique
        for form in unique:
            owners[form.casefold()].add(entity_id)
    for entity_id, forms in candidates.items():
        entities[entity_id]["link_variants"] = [
            form
            for form in forms
            if (
                canonical_owners.get(form.casefold()) == {entity_id}
                or (
                    form.casefold() not in canonical_owners
                    and owners[form.casefold()] == {entity_id}
                )
            )
        ]


def reader_text(value: str) -> str:
    """Keep technical provenance in source cards, but not in the reader-facing prose."""
    replacements = {
        "Субтитр называет бурлежку": "Упоминается бурлежка",
        "в субтитре названо ": "названо ",
        "название читается во встроенном субтитре": "их называют жвачниками",
        "Калач назван во встроенном субтитре.": "Калач назван.",
        "Морковные пятки названы во встроенном субтитре.": "Морковные пятки названы.",
        "Морковный хохот назван во встроенном субтитре.": "Морковный хохот назван.",
        "Кадр присутствует в полном покадровом архиве; визуальная привязка требует отдельной повторной выборки из-за повреждённого листа предпросмотра.": "Внешность пока не установлена.",
    }
    for old, new in replacements.items():
        value = value.replace(old, new)
    return value.replace("; ", ". ")


def narrative(relation: dict, names: dict[str, str]) -> str:
    source = names.get(relation["from_id"], relation["from_id"])
    target = names.get(relation["to_id"], relation["to_id"])
    predicate = relation["predicate"]
    qualifier = relation.get("qualifier", "")
    if predicate == "stole":
        text = f"{source} снова забирает {target.lower()}."
    elif predicate == "drove_from_garden":
        text = "Баба Жуля прогнала Евдокию с огорода."
    elif predicate == "appeared_in":
        text = f"{source} появился в Багетном сквере задолго до багетов."
    elif predicate == "deceives":
        text = f"{source} указывает путь, а затем обманывает тебя."
    elif predicate == "directs_to":
        text = f"{source} говорит, где искать {target.lower()}."
    elif predicate == "changed_faces":
        text = f"{source} за один день сменил {target.lower()}."
    elif predicate == "bows_knee_before":
        text = f"{source} преклоняет колено перед тобой. Жест назван дружеским."
    elif predicate == "hides":
        text = f"{source} прячет {target.lower()}."
    elif predicate == "wants_to_tickle":
        text = f"{source} хочет пощекотать {target.lower()}."
    elif predicate == "prevents_sleep_of":
        text = f"{source} мешает спать {target}."
    elif predicate == "merciless_toward":
        text = "Сатор Арепыч беспощаден ко всем лесным бобылям."
    elif predicate == "causes":
        text = "Многоликий Филипп стал причиной ночной икоты Бабы Жули."
    elif predicate == "secretly_is":
        text = f"{source} — шифрующийся пескарь."
    elif predicate == "knows_location_of":
        text = f"{source} хранит знания о потерянных жемчужинах."
    elif predicate == "features_racer":
        text = f"{target} — участник Заезда."
    elif predicate == "co_owns":
        text = f"{source} — совладелец Подпольного щекоточного клуба."
    elif predicate == "neighbor_in_hollow_with":
        text = f"{source} — сосед Пахомия по дуплу."
    elif predicate == "cannot_cross_without_help":
        text = "Первый духа до сих пор не научился переходить дорогу без помощи."
    elif predicate == "advised_to_wear":
        text = "Мать советовала тебе надеть Бурлежку."
    elif predicate == "was_driven_from":
        text = "Баба Жуля прогнала Евдокию с огорода."
    elif qualifier and "канон по решению пользователя" not in qualifier:
        # Qualifiers are written from the source observation and already carry
        # the correct Russian case. Reusing them avoids a generic template such
        # as «находится в Сумеречная роща» and keeps the reader-facing line
        # close to the actual wording of the video.
        cleaned = qualifier.rstrip(".").replace("; ", ". ")
        text = cleaned if cleaned.startswith(source) else f"{source} {cleaned}."
    else:
        verb = PREDICATES.get(predicate, predicate.replace("_", " "))
        text = f"{source} {verb} {target}."
    if relation.get("status") == "сопоставлено":
        text = "По сопоставлению источника, " + text[:1].lower() + text[1:]
    return text


def article_lore(entity: dict, appearances: list[dict], relations: list[dict]) -> dict:
    """Return the maintained author-written history from the entity's source card."""
    paragraphs = entity["literary_description"]
    if not paragraphs:
        raise SystemExit(f"{entity['id']}: отсутствует обязательный раздел «История»")
    return {
        "paragraphs": paragraphs,
        "appearance_ids": [item["id"] for item in appearances],
        "relation_ids": [item["id"] for item in relations],
    }


def validate(entities: dict[str, dict], media: dict[str, dict], appearances: list[dict], relations: list[dict], source_urls: dict[str, str], media_reviews: dict[str, dict]) -> None:
    """Fail the export rather than silently publishing a broken citation."""
    errors = []
    allowed_types = {"персонаж", "существо", "предмет", "место", "группа", "термин", "временный визуальный объект"}
    published_names: dict[str, str] = {}
    for entity in entities.values():
        if entity["type"] not in allowed_types:
            errors.append(f"{entity['id']}: недопустимый тип «{entity['type']}»")
        if not entity["hidden"] and entity["type"] == "временный визуальный объект":
            errors.append(f"{entity['id']}: временный визуальный объект нельзя публиковать")
        required_type_by_prefix = {
            "obj-": {"предмет"},
            "loc-": {"место"},
            "grp-": {"группа"},
            "term-": {"термин"},
            "ent-": {"персонаж", "существо"},
        }
        expected_types = next((types for prefix, types in required_type_by_prefix.items() if entity["id"].startswith(prefix)), None)
        if expected_types and entity["type"] not in expected_types:
            errors.append(f"{entity['id']}: тип «{entity['type']}» не соответствует постоянному ID")
        if not entity["hidden"]:
            previous = published_names.setdefault(entity["name"].casefold(), entity["id"])
            if previous != entity["id"]:
                errors.append(f"{entity['id']}: дублирующееся опубликованное название с {previous}")
        if not entity["hidden"] and entity["id"] not in LINK_DISABLED and not entity["link_variants"]:
            errors.append(f"{entity['id']}: нет уникальных вариантов внутренних ссылок")
    for entity_id, decision in media_reviews.items():
        if entity_id not in entities:
            errors.append(f"{decision.get('id', entity_id)}: неизвестная сущность в решении по медиа")
        if decision.get("decision") not in {"not_shown", "not_applicable"}:
            errors.append(f"{decision.get('id', entity_id)}: недопустимое решение по медиа")
        if decision.get("video_id") not in source_urls:
            errors.append(f"{decision.get('id', entity_id)}: ролик решения по медиа отсутствует в манифесте")
        if not TIME_PATTERN.match(decision.get("start", "")):
            errors.append(f"{decision.get('id', entity_id)}: неверный таймкод решения по медиа")
        if not (ROOT / decision.get("checked_frame", "")).exists():
            errors.append(f"{decision.get('id', entity_id)}: кадр решения по медиа не найден")
    for video_id, url in source_urls.items():
        if not re.match(r"^https://www\.tiktok\.com/@zazer_kalye/video/\d+$", url):
            errors.append(f"{video_id}: недопустимая TikTok-ссылка")
    for item in media.values():
        if item.get("video_id") not in source_urls:
            errors.append(f"{item['id']}: ролик отсутствует в манифесте")
        if not (ROOT / item.get("frame", "")).exists():
            errors.append(f"{item['id']}: кадр не найден")
    for item in appearances:
        if item.get("entity_id") not in entities:
            errors.append(f"{item.get('id')}: неизвестная сущность")
        if item.get("media_id") not in media:
            errors.append(f"{item.get('id')}: неизвестный кадр")
        if item.get("video_id") not in source_urls:
            errors.append(f"{item.get('id')}: ролик отсутствует в манифесте")
        if not TIME_PATTERN.match(item.get("start", "")):
            errors.append(f"{item.get('id')}: неверный таймкод")
    seen_relation_ids = set()
    seen_relation_facts = set()
    for item in relations:
        if item["id"] in seen_relation_ids:
            errors.append(f"{item['id']}: повторяющийся ID связи")
        seen_relation_ids.add(item["id"])
        if item.get("from_id") not in entities or item.get("to_id") not in entities:
            errors.append(f"{item.get('id')}: неизвестный участник связи")
        if item.get("predicate") not in PREDICATES:
            errors.append(f"{item.get('id')}: нет русской подписи типа связи {item.get('predicate')}")
        evidence = item.get("evidence", {})
        if evidence.get("video_id") not in source_urls:
            errors.append(f"{item.get('id')}: ролик связи отсутствует в манифесте")
        if not TIME_PATTERN.match(evidence.get("start", "")):
            errors.append(f"{item.get('id')}: неверный таймкод связи")
        fact_key = (item.get("from_id"), item.get("predicate"), item.get("to_id"), evidence.get("video_id"), evidence.get("start"), evidence.get("end"))
        if fact_key in seen_relation_facts:
            errors.append(f"{item.get('id')}: повторяющаяся фактическая связь")
        seen_relation_facts.add(fact_key)
    if errors:
        raise SystemExit("Проверка сайта не пройдена:\n- " + "\n- ".join(errors))


def main() -> None:
    entities = {
        item["id"]: item
        for item in (parse_entity(path) for path in ENTITY_DIR.glob("*.md") if path.name != "README.md")
    }
    assign_link_variants(entities)
    media = {}
    for media_file in sorted((WIKI / "media").glob("*.json")):
        for item in json.loads(media_file.read_text(encoding="utf-8")):
            media[item["id"]] = item
    appearances = load_jsonl(WIKI / "appearances.jsonl")
    relations = load_jsonl(WIKI / "relations/relations.jsonl")
    source_urls = parse_manifest()
    media_reviews = {item["entity_id"]: item for item in load_jsonl(MEDIA_REVIEW_DECISIONS)}
    validate(entities, media, appearances, relations, source_urls, media_reviews)
    by_entity: dict[str, list[dict]] = defaultdict(list)
    MEDIA_OUTPUT.mkdir(parents=True, exist_ok=True)

    for appearance in appearances:
        item = media.get(appearance["media_id"])
        if not item:
            continue
        source_frame = ROOT / item["frame"]
        file_name = f"{item['id']}.png"
        target = MEDIA_OUTPUT / file_name
        if source_frame.exists():
            shutil.copy2(source_frame, target)
        by_entity[appearance["entity_id"]].append({
            **appearance,
            "image": f"/media/{file_name}",
            "caption": item.get("caption", "Кадр из ролика"),
            "source_url": source_urls.get(item["video_id"], ""),
        })

    names = {entity_id: item["name"] for entity_id, item in entities.items()}
    published_ids = {entity_id for entity_id, item in entities.items() if not item["hidden"]}
    enriched_relations = []
    for relation in relations:
        # Raw links to an unpublished visual candidate remain in the evidence core,
        # but cannot leak an unlinked or speculative participant into a public article.
        if relation["from_id"] not in published_ids or relation["to_id"] not in published_ids:
            continue
        narrative_text = narrative(relation, names)
        if not narrative_text:
            raise SystemExit(f"{relation['id']}: не сформирован литературный слой связи")
        enriched_relations.append({
            **relation,
            "from_name": names.get(relation["from_id"], relation["from_id"]),
            "to_name": names.get(relation["to_id"], relation["to_id"]),
            "predicate_label": PREDICATES.get(relation["predicate"], relation["predicate"].replace("_", " ")),
            "narrative_relation": {
                "relation_id": relation["id"],
                "text": narrative_text,
            },
            "source_url": source_urls.get(relation["evidence"]["video_id"], ""),
        })

    relation_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"confirmed": 0, "matched": 0})
    for relation in enriched_relations:
        field = "confirmed" if relation["status"] in {"direct_canon", "зафиксировано"} else "matched" if relation["status"] == "сопоставлено" else None
        if not field:
            continue
        for entity_id in {relation["from_id"], relation["to_id"]}:
            relation_counts[entity_id][field] += 1

    published = []
    for entity in entities.values():
        if entity["hidden"]:
            continue
        own_appearances = sorted(by_entity.get(entity["id"], []), key=lambda item: (item["video_id"], item["start"]))
        own_relations = [relation for relation in enriched_relations if entity["id"] in (relation["from_id"], relation["to_id"])]
        first = own_appearances[0] if own_appearances else None
        article_facts = entity["observations"] or entity["details"][:1]
        if not article_facts and own_relations:
            article_facts = [relation["narrative_relation"]["text"] for relation in own_relations[:1]]
        entity["description"] = article_facts or ["Подробное описание появится после следующей проверки источника."]
        entity["aliases"] = []
        appearance_facts = [
            {
                "appearance_id": appearance["id"],
                "text": reader_text(appearance["description"]),
                "video_id": appearance["video_id"],
                "timecode": appearance["start"],
                "status": appearance["status"],
                "source_url": appearance["source_url"],
            }
            for appearance in own_appearances
        ]
        appearance_fact_keys = {(fact["video_id"], fact["timecode"], fact["text"]) for fact in appearance_facts}
        source_facts = [
            {
                "appearance_id": None,
                "text": reader_text(fact["text"]),
                "video_id": fact["video_id"],
                "timecode": fact["timecode"],
                "status": "direct_canon",
                "source_url": source_urls.get(fact["video_id"], ""),
            }
            for fact in entity["source_facts"]
            if (fact["video_id"], fact["timecode"], reader_text(fact["text"])) not in appearance_fact_keys
        ]
        entity["facts"] = appearance_facts + source_facts
        entity["appearances"] = own_appearances
        first_by_video = []
        seen_videos = set()
        for appearance in own_appearances:
            if appearance["video_id"] not in seen_videos:
                first_by_video.append(appearance)
                seen_videos.add(appearance["video_id"])
        entity["gallery"] = (first_by_video + [item for item in own_appearances if item not in first_by_video])[:5]
        entity["relations"] = own_relations
        entity["confirmed_relation_count"] = relation_counts[entity["id"]]["confirmed"]
        entity["matched_relation_count"] = relation_counts[entity["id"]]["matched"]
        entity["lore"] = article_lore(entity, own_appearances, own_relations)
        entity["cover"] = first
        statuses = [item["status"] for item in own_appearances + own_relations]
        entity["evidence_status"] = next((status for status in ("direct_canon", "сопоставлено", "зафиксировано") if status in statuses), "зафиксировано")
        entity["publication_status"] = "публикуется на сайте"
        source_references = {}
        for item in own_appearances:
            source_references[item["video_id"]] = item["source_url"]
        for fact in source_facts:
            source_references[fact["video_id"]] = fact["source_url"]
        for relation in own_relations:
            source_references[relation["evidence"]["video_id"]] = relation["source_url"]
        entity["source_references"] = [
            {"video_id": video_id, "url": url}
            for video_id, url in sorted(source_references.items())
            if url
        ]
        entity["source_urls"] = [item["url"] for item in entity["source_references"]]
        entity["uncertainties"] = [*entity["card_uncertainties"], *[relation["qualifier"] for relation in own_relations if relation["status"] == "сопоставлено"]]
        entity["media_review"] = media_reviews.get(entity["id"])
        published.append(entity)

    published.sort(key=lambda item: item["name"].casefold())
    data = {
        "title": "Вики Зазеркалья",
        "author": "@zazer_kalye",
        "entities": published,
        "relations": enriched_relations,
        "source_urls": source_urls,
        "generated_from": "data/wiki",
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"entities": len(published), "media": sum(len(item["appearances"]) for item in published), "output": str(OUTPUT)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
