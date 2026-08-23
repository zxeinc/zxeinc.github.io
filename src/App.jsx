import { useEffect, useMemo, useState } from "react";
import wiki from "./generated/wiki-data.json";

const sectionFor = (entity) => {
  // Места остаются отдельным разделом. Всё остальное — сущности с точным типом.
  if (entity.id.startsWith("loc-")) return "places";
  return "entities";
};

const sectionName = { entities: "Сущности", places: "Места" };
const statusName = {
  direct_canon: "прямой канон",
  "сопоставлено": "сопоставлено",
  "зафиксировано": "зафиксировано",
};
const escapeRegex = (value) => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const entityLinkTerms = wiki.entities
  .flatMap((entity) => (entity.link_variants || [entity.name]).map((variant) => ({ entity, variant })))
  .sort((a, b) => b.variant.length - a.variant.length);
const entityLinkPattern = new RegExp(`(?<![\\p{L}])(${entityLinkTerms.map((item) => escapeRegex(item.variant)).join("|")})(?![\\p{L}])`, "giu");

const videoLabel = (id) => `Ролик ${id.replace("TT-", "#")}`;
const timeLabel = (seconds) => {
  if (typeof seconds === "string" && seconds.includes(":")) {
    const parts = seconds.split(":");
    return `${Number(parts.at(-2))}:${String(Math.floor(Number(parts.at(-1)) || 0)).padStart(2, "0")}`;
  }
  const value = Number(seconds || 0);
  return `${Math.floor(value / 60)}:${String(Math.floor(value % 60)).padStart(2, "0")}`;
};

function DoorMark() {
  return <svg className="door-mark" viewBox="0 0 36 42" aria-hidden="true"><path d="M7 38V5.5L26 2v35.7L7 38Z" /><path d="M12 8.5 21 7v24.5l-9 .7V8.5Z" /><circle cx="18.5" cy="20" r="1.35" /></svg>;
}

function useLocation() {
  const [path, setPath] = useState(window.location.pathname);
  useEffect(() => {
    const listener = () => setPath(window.location.pathname);
    window.addEventListener("popstate", listener);
    return () => window.removeEventListener("popstate", listener);
  }, []);
  const go = (href) => {
    if (href === window.location.pathname) return;
    window.history.pushState({}, "", href);
    setPath(href);
    window.scrollTo({ top: 0, behavior: "instant" });
  };
  return [path, go];
}

function Link({ href, go, children, className = "", ...rest }) {
  return <a href={href} className={className} onClick={(event) => { event.preventDefault(); go(href); }} {...rest}>{children}</a>;
}

function SourceLink({ url, videoId, timecode }) {
  if (!url) return <span className="source-missing">источник ещё не привязан</span>;
  return <a className="source-link" href={url} target="_blank" rel="noreferrer">{videoLabel(videoId)}{timecode !== undefined ? ` · ${timeLabel(timecode)}` : ""} ↗</a>;
}

function WikiText({ text, go }) {
  const chunks = String(text).split(entityLinkPattern);
  return <>{chunks.map((chunk, index) => {
    const match = entityLinkTerms.find((item) => item.variant.toLocaleLowerCase() === chunk.toLocaleLowerCase());
    return match ? <Link key={`${chunk}-${index}`} href={`/wiki/${match.entity.slug}`} go={go} className="wiki-inline-link">{chunk}</Link> : chunk;
  })}</>;
}

function Header({ go, query, setQuery }) {
  const matches = useMemo(() => {
    const needle = query.trim().toLocaleLowerCase();
    if (needle.length < 2) return [];
    return wiki.entities.filter((entity) => `${entity.name} ${entity.type} ${entity.description.join(" ")} ${entity.lore.paragraphs.join(" ")}`.toLocaleLowerCase().includes(needle)).slice(0, 6);
  }, [query]);
  return <>
    <header className="topbar">
      <Link href="/" go={go} className="brand"><DoorMark /><span>ЗАЗЕРКАЛЬЕ</span></Link>
      <nav aria-label="Основная навигация"><Link href="/" go={go}>Главная</Link><Link href="/entities" go={go}>Сущности</Link><Link href="/places" go={go}>Места</Link><Link href="/chronology" go={go}>Хронология</Link></nav>
      <div className="search"><span aria-hidden="true">⌕</span><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Поиск по архиву" aria-label="Поиск по архиву" />
        {matches.length > 0 && <div className="search-results">{matches.map((item) => <Link key={item.id} href={`/wiki/${item.slug}`} go={(href) => { setQuery(""); go(href); }}><small>{item.type}</small>{item.name}</Link>)}</div>}
      </div>
    </header>
  </>;
}

function Layout({ children, go, query, setQuery }) {
  return <><Header go={go} query={query} setQuery={setQuery} /><main>{children}</main><footer>Вики создана по роликам <a href="https://www.tiktok.com/@zazer_kalye" target="_blank" rel="noreferrer">@zazer_kalye ↗</a>. Кадры и формулировки привязаны к источникам.</footer></>;
}

function EntityImage({ entity, appearance, className = "" }) {
  if (!appearance?.image) return <div className={`image-placeholder ${className}`}>кадр не найден</div>;
  return <figure className={`evidence-image ${className}`}><img src={appearance.image} alt={`${entity.name}: кадр из ${appearance.video_id}`} /><figcaption>{appearance.caption} · {timeLabel(appearance.start)}</figcaption></figure>;
}

function EntityCard({ entity, go }) {
  const relationLabel = entity.matched_relation_count ? `${entity.confirmed_relation_count} связей · ${entity.matched_relation_count} сопоставлено` : `${entity.confirmed_relation_count} связей`;
  return <article className="entity-card"><Link href={`/wiki/${entity.slug}`} go={go} className="card-image"><EntityImage entity={entity} appearance={entity.cover} /></Link><div className="card-copy"><span className="eyebrow" title="Точный тип записи">{entity.type}</span><h3><Link href={`/wiki/${entity.slug}`} go={go}>{entity.name}</Link></h3><p className="relation-count">{relationLabel}</p><p><WikiText text={entity.lore.paragraphs[0]} go={go} /></p><Link href={`/wiki/${entity.slug}`} go={go} className="read-more">Читать лор →</Link></div></article>;
}

function Home({ go }) {
  const featured = wiki.entities.filter((item) => item.cover).slice(0, 4);
  const appearances = wiki.entities.flatMap((entity) => entity.appearances.map((appearance) => ({ entity, appearance }))).sort((a, b) => b.appearance.video_id.localeCompare(a.appearance.video_id) || b.appearance.start - a.appearance.start).slice(0, 7);
  const types = [
    ["entities", "Сущности", wiki.entities.filter((e) => sectionFor(e) === "entities").length, "Персонажи, существа, предметы, группы и термины"],
    ["places", "Места", wiki.entities.filter((e) => sectionFor(e) === "places").length, "Рощи, дома, огороды и другие точки"],
  ];
  return <>
    <section className="hero"><div className="hero-copy"><p className="eyebrow">Архив наблюдений</p><h1>Вики<br /><em>Зазеркалья</em></h1><p>Собрание существ, мест и вещей из роликов. Каждая запись ведёт обратно к кадру и таймкоду.</p><div className="hero-actions"><Link href="/entities" go={go} className="button">Начать исследование</Link><a href="https://www.tiktok.com/@zazer_kalye" target="_blank" rel="noreferrer" className="quiet-link">Открыть TikTok ↗</a></div></div><div className="hero-art">{featured[0] && <EntityImage entity={featured[0]} appearance={featured[0].cover} />}</div></section>
    <section className="section-shell entity-types"><div className="section-heading"><div><p className="eyebrow">Каталоги</p><h2>Что уже внесено</h2></div><span>{wiki.entities.length} публикуемых записей</span></div><div className="type-grid">{types.map(([route, label, count, text]) => <Link href={`/${route}`} go={go} className="type-tile" key={route}><b>{String(count).padStart(2, "0")}</b><h3>{label}</h3><p>{text}</p><i>→</i></Link>)}</div></section>
    <section className="section-shell features"><div className="section-heading"><div><p className="eyebrow">Выбранные записи</p><h2>Недавние находки</h2></div><Link href="/entities" go={go} className="quiet-link">Все сущности →</Link></div><div className="entity-grid">{featured.map((entity) => <EntityCard entity={entity} go={go} key={entity.id} />)}</div></section>
    <section className="section-shell home-bottom"><div className="latest"><p className="eyebrow">Последние появления</p><h2>Следы в роликах</h2>{appearances.map(({ entity, appearance }) => <div className="appearance-row" key={`${entity.id}-${appearance.media_id}`}><EntityImage entity={entity} appearance={appearance} /><div><span>{entity.type}</span><h3><Link href={`/wiki/${entity.slug}`} go={go}>{entity.name}</Link></h3><SourceLink url={appearance.source_url} videoId={appearance.video_id} timecode={appearance.start} /></div></div>)}</div><aside className="method-note"><p className="eyebrow">Как читать архив</p><h2>Литература не заменяет источник</h2><p>Связи показываются в двух слоях: сначала точная запись с роликом, затем короткий текст о ней. Второй слой не добавляет новых фактов и сохраняет оговорки.</p><p className="red-note">«Сопоставлено» — это не окончательное утверждение.</p></aside></section>
  </>;
}

function Catalog({ kind, go }) {
  const [filter, setFilter] = useState("all");
  const [type, setType] = useState("all");
  const [sort, setSort] = useState("name");
  const types = useMemo(() => [...new Set(wiki.entities.filter((entity) => sectionFor(entity) === kind).map((entity) => entity.type))].sort((left, right) => left.localeCompare(right)), [kind]);
  const entries = useMemo(() => wiki.entities
    .filter((entity) => sectionFor(entity) === kind && (filter === "all" || entity.evidence_status === filter) && (type === "all" || entity.type === type))
    .toSorted((left, right) => sort === "relations-desc" ? right.confirmed_relation_count - left.confirmed_relation_count || left.name.localeCompare(right.name) : sort === "relations-asc" ? left.confirmed_relation_count - right.confirmed_relation_count || left.name.localeCompare(right.name) : left.name.localeCompare(right.name)), [filter, kind, sort, type]);
  const title = sectionName[kind];
  return <section className="catalog section-shell"><p className="eyebrow">Каталог</p><h1>{title}</h1><p className="catalog-intro">Публикуемые записи, собранные из проверенных кадров и расшифровок роликов. У каждой указан точный тип: персонаж, существо, предмет, место, группа или термин.</p><div className="catalog-controls"><div className="filters" role="group" aria-label="Фильтр статусов">{[["all", "Все"], ["direct_canon", "Прямой канон"], ["сопоставлено", "Сопоставлено"], ["зафиксировано", "Зафиксировано"]].map(([value, label]) => <button key={value} className={filter === value ? "active" : ""} onClick={() => setFilter(value)}>{label}</button>)}</div><label className="sort-control">Точный тип<select value={type} onChange={(event) => setType(event.target.value)}><option value="all">Все типы</option>{types.map((item) => <option value={item} key={item}>{item}</option>)}</select></label><label className="sort-control">Сортировка<select value={sort} onChange={(event) => setSort(event.target.value)}><option value="name">По названию</option><option value="relations-desc">Больше связей</option><option value="relations-asc">Меньше связей</option></select></label></div><p className="catalog-note">В счётчик входят только прямой канон и зафиксированные связи. Сопоставления показаны отдельно.</p><div className="entity-grid catalog-grid">{entries.map((entity) => <EntityCard entity={entity} go={go} key={entity.id} />)}</div>{entries.length === 0 && <p className="empty">В этом срезе пока нет публикуемых записей.</p>}</section>;
}

function Relation({ relation, entity, go }) {
  const from = wiki.entities.find((item) => item.id === relation.from_id);
  const to = wiki.entities.find((item) => item.id === relation.to_id);
  return <article className="relation"><div className="relation-table"><div><span>Участники</span><b>{from ? <Link href={`/wiki/${from.slug}`} go={go}>{relation.from_name}</Link> : relation.from_name} ↔ {to ? <Link href={`/wiki/${to.slug}`} go={go}>{relation.to_name}</Link> : relation.to_name}</b></div><div><span>Действие</span><b>{relation.predicate_label}</b></div><div><span>Статус</span><b className={`status status-${relation.status}`}>{statusName[relation.status] || relation.status}</b></div><div><span>Источник</span><SourceLink url={relation.source_url} videoId={relation.evidence.video_id} timecode={relation.evidence.start} /></div></div><div className="relation-narrative" data-relation-id={relation.narrative_relation.relation_id}><span>В мире Зазеркалья</span><p><WikiText text={relation.narrative_relation.text} go={go} /></p></div></article>;
}

function Toc() { return <aside className="toc"><p>Содержание</p><a href="#lore">История</a><a href="#description">Наблюдения</a><a href="#appearances">Появления</a><a href="#relations">Связи</a><a href="#gallery">Галерея</a><a href="#uncertainties">Неясности</a><a href="#sources">Источники</a></aside>; }

function Article({ entity, go }) {
  const relatedEntities = [...new Map(entity.relations.map((relation) => {
    const id = relation.from_id === entity.id ? relation.to_id : relation.from_id;
    const related = wiki.entities.find((entry) => entry.id === id);
    return related ? [related.id, related] : null;
  }).filter(Boolean)).values()];
  const uniqueAppearances = [...new Map(entity.appearances.map((item) => [`${item.video_id}:${item.media_id}`, item])).values()];
  return <div className="article-layout"><Toc /><article className="article"><div className="breadcrumbs"><Link href="/" go={go}>Главная</Link><span>/</span><Link href={`/${sectionFor(entity)}`} go={go}>{sectionName[sectionFor(entity)]}</Link><span>/</span><b>{entity.name}</b></div><header className="article-header"><p className="eyebrow" title="Точный тип записи">{entity.type}</p><h1>{entity.name}</h1></header><section id="lore" className="lore-section" data-appearance-ids={entity.lore.appearance_ids.join(",")} data-relation-ids={entity.lore.relation_ids.join(",")}><h2>История</h2>{entity.lore.paragraphs.map((paragraph, index) => <p key={index}><WikiText text={paragraph} go={go} /></p>)}</section><section id="description"><h2>Доказательные наблюдения</h2>{entity.facts.length ? <ul className="fact-list">{entity.facts.map((fact, index) => <li key={`${fact.appearance_id || "fact"}-${index}`}><span><WikiText text={fact.text} go={go} /></span><SourceLink url={fact.source_url} videoId={fact.video_id} timecode={fact.timecode} /></li>)}</ul> : entity.description.map((paragraph, index) => <p key={index}><WikiText text={paragraph} go={go} /></p>)}</section><section id="appearances"><h2>Появления</h2>{uniqueAppearances.length ? <div className="appearance-list">{uniqueAppearances.map((appearance) => <div className="source-record" key={`${appearance.video_id}-${appearance.media_id}`}><EntityImage entity={entity} appearance={appearance} /><div><h3>{videoLabel(appearance.video_id)}</h3><p><WikiText text={appearance.caption} go={go} /></p><SourceLink url={appearance.source_url} videoId={appearance.video_id} timecode={appearance.start} /></div></div>)}</div> : <p className="empty">{entity.media_review?.reader_note || "Подтверждённые появления будут добавлены вместе с кадром и ссылкой на ролик."}</p>}</section><section id="relations"><h2>Связи</h2><p>Фактическая запись и литературная формулировка ниже относятся к одной и той же связи.</p>{entity.relations.length ? entity.relations.map((relation) => <Relation relation={relation} entity={entity} go={go} key={relation.id} />) : <p className="empty">В опубликованных материалах связи пока не зафиксированы.</p>}</section><section id="gallery"><h2>Галерея</h2>{entity.gallery.length ? <div className="gallery">{entity.gallery.map((appearance) => <a href={appearance.source_url} target="_blank" rel="noreferrer" key={appearance.media_id} title={`${videoLabel(appearance.video_id)} · ${timeLabel(appearance.start)}`}><EntityImage entity={entity} appearance={appearance} /></a>)}</div> : <p className="empty">{entity.media_review?.reader_note || "Пока доступен только источник без отдельного кадра."}</p>}</section><section id="uncertainties"><h2>Неясности</h2>{entity.uncertainties.length ? <ul className="uncertainty-list">{entity.uncertainties.map((item, index) => <li key={index}>{item}</li>)}</ul> : <p className="empty">В текущем опубликованном слое не отмечены неясности.</p>}</section><section id="sources"><h2>Источники</h2><ol className="sources">{entity.source_references.map((source) => <li key={source.url}><a href={source.url} target="_blank" rel="noreferrer">TikTok, {videoLabel(source.video_id)} ↗</a></li>)}</ol></section>{relatedEntities.length > 0 && <section className="related"><h2>Связанные записи</h2>{relatedEntities.map((item) => <Link key={item.id} href={`/wiki/${item.slug}`} go={go}>{item.name}</Link>)}</section>}</article><aside className="infobox"><div className="infobox-image"><EntityImage entity={entity} appearance={entity.cover} /></div><h2>{entity.name}</h2><dl><dt>Точный тип</dt><dd>{entity.type}</dd><dt>Достоверность</dt><dd className={`status status-${entity.evidence_status}`}>{statusName[entity.evidence_status]}</dd><dt>Публикация</dt><dd>{entity.publication_status}</dd><dt>Первое появление</dt><dd>{entity.cover ? <SourceLink url={entity.cover.source_url} videoId={entity.cover.video_id} timecode={entity.cover.start} /> : "не установлено"}</dd><dt>Кадров в архиве</dt><dd>{entity.appearances.length}</dd></dl></aside></div>;
}

function Chronology({ go }) {
  const items = wiki.entities.flatMap((entity) => entity.appearances.map((appearance) => ({ entity, appearance }))).sort((a, b) => a.appearance.video_id.localeCompare(b.appearance.video_id) || a.appearance.start - b.appearance.start);
  return <section className="catalog section-shell"><p className="eyebrow">Архив</p><h1>Хронология появлений</h1><p className="catalog-intro">Порядок — по номеру обработанного ролика и таймкоду, а не по внутренней хронологии мира.</p><div className="timeline">{items.map(({ entity, appearance }) => <div className="timeline-row" key={`${entity.id}-${appearance.media_id}`}><span>{videoLabel(appearance.video_id)}<small>{timeLabel(appearance.start)}</small></span><EntityImage entity={entity} appearance={appearance} /><div><p className="eyebrow">{entity.type}</p><h3><Link href={`/wiki/${entity.slug}`} go={go}>{entity.name}</Link></h3><p>{appearance.caption}</p><SourceLink url={appearance.source_url} videoId={appearance.video_id} timecode={appearance.start} /></div></div>)}</div></section>;
}

function NotFound({ go }) { return <section className="not-found"><p className="eyebrow">Запись не найдена</p><h1>Здесь пока нет двери.</h1><Link href="/" go={go} className="button">Вернуться в архив</Link></section>; }

export default function App() {
  const [path, go] = useLocation();
  const [query, setQuery] = useState("");
  const slug = path.match(/^\/wiki\/([^/]+)$/)?.[1];
  let page;
  if (path === "/") page = <Home go={go} />;
  else if (["/entities", "/places"].includes(path)) page = <Catalog kind={path.slice(1)} go={go} />;
  else if (path === "/chronology") page = <Chronology go={go} />;
  else if (slug) { const entity = wiki.entities.find((item) => item.slug === slug); page = entity ? <Article entity={entity} go={go} /> : <NotFound go={go} />; }
  else page = <NotFound go={go} />;
  return <Layout go={go} query={query} setQuery={setQuery}>{page}</Layout>;
}
