"""Build a Buffett-style 6-category knowledge graph from processed YouTube transcripts."""
from __future__ import annotations
import argparse, json, logging, re, sqlite3, time
from typing import Any
from youtube_rag.core import config
from youtube_rag.rag.llm_client import llm_generate

ENTITY_KINDS = ["person","organization","company","place","concept","event"]
ENTITY_LABELS = {"person":"人物","organization":"组织","company":"公司","place":"地方","concept":"概念","event":"事件"}
KIND_MAP = {"people":"person","organizations":"organization","companies":"company","places":"place","concepts":"concept","events":"event"}
REL_KEY_MAP = {"person":"relatedPeople","organization":"relatedOrganizations","company":"relatedCompanies","place":"relatedPlaces","concept":"relatedConcepts","event":"relatedEvents"}
CACHE_DIR = config.KNOWLEDGE_DIR / "cache"
GRAPH_DIR  = config.KNOWLEDGE_DIR / "graph"
SITE_INDEX = config.KNOWLEDGE_DIR / "site_index.json"

EXTRACT_SYSTEM = """你是一位专业的中国政治分析师与知识图谱构建专家。
我会给你一段视频的标题和摘要，请从中提取结构化实体。

严格按以下分类抽取，每类最多8个，只提取真实出现的实体：
- people（人物）：具体人名，如"习近平" "王岐山"
- organizations（组织/党政军）：如"中组部" "中纪委" "政法委"
- companies（公司/资本）：如"恒大" "博裕资本" "万科" "海航"
- places（地方/省市）：如"上海" "陕西" "深圳" "四川"
- concepts（概念/派系）：如"太子党" "团派" "小组治国" "白手套"
- events（事件/案件）：如"九三阅兵" "薄熙来案" "十九大"

格式要求：每个名称必须是常用简称，2-8个字。
只输出JSON，不含任何其他内容：{"people":[],"organizations":[],"companies":[],"places":[],"concepts":[],"events":[]}"""

SYNTHESIZE_SYSTEM = """你是一位专业的中国政治分析编辑，擅长为政治频道构建知识卡片。
我会给你一个实体名称、类型、以及相关视频摘要文本。

请生成包含三个部分的知识卡片：
1. 简介（intro）：100字以内，说明该实体是谁/是什么，在频道内容中的定位
2. 故事（story）：200字以内，叙述频道内容中关于该实体的主要叙事、关系、转折
3. 精选（highlights）：3-5个简短要点，每点20字以内

只输出JSON，格式：{"intro":"...","story":"...","highlights":["...","...","..."]}"""

CLUSTER_SYSTEM = """你是一位知识库编辑，擅长对中国政治人物和机构进行分类整理。
我会给你一批同类实体，请将它们分组为2-5个有意义的子类别。
每个子类别有一个简短中文标题（10字以内），每个实体只出现在一个子类别中。
只输出JSON，格式：{"clusters":[{"title":"标题","items":["实体1","实体2"]}]}"""


def slugify(value: str) -> str:
    value = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", value.strip().lower())
    return re.sub(r"-+", "-", value).strip("-") or "untitled"


def dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set(); out: list[str] = []
    for v in values:
        if v and v not in seen: seen.add(v); out.append(v)
    return out


def parse_llm_json(raw: str, fallback: Any) -> Any:
    clean = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try: return json.loads(clean)
    except Exception: return fallback


def ensure_dirs() -> None:
    for d in [config.KNOWLEDGE_DIR, CACHE_DIR, GRAPH_DIR]: d.mkdir(parents=True, exist_ok=True)


def load_upload_dates() -> dict[str, str]:
    if not config.DB_FILE.exists(): return {}
    conn = sqlite3.connect(config.DB_FILE)
    try: rows = conn.execute("SELECT video_id, upload_date FROM videos").fetchall()
    finally: conn.close()
    return {str(v): str(d or "") for v, d in rows}


def load_video_records(upload_dates: dict[str, str]) -> list[dict[str, Any]]:
    videos = []
    for path in sorted(config.PROCESSED_DIR.glob("*.cleaned.json")):
        vid = path.stem.replace(".cleaned", "")
        try: payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception: continue
        outline: dict[str, Any] = {}
        op = config.PROCESSED_DIR / f"{vid}.outline.json"
        if op.exists():
            try: outline = json.loads(op.read_text(encoding="utf-8"))
            except Exception: pass
        videos.append({
            "videoId": vid,
            "title": str(payload.get("title") or vid),
            "youtubeUrl": str(payload.get("youtube_url") or f"https://www.youtube.com/watch?v={vid}"),
            "date": upload_dates.get(vid, ""),
            "summary": str((outline.get("overall_summary") or payload.get("cleaned_full_text") or "")[:400]),
            "segments": outline.get("segments", []),
            "thumbnail": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
        })
    return videos


def extract_entities_for_video(
    video_id: str, title: str, summary: str,
    segments: list[dict[str, Any]], provider: str, force: bool = False,
) -> dict[str, list[str]]:
    cache_path = CACHE_DIR / f"{video_id}.entities.json"
    if not force and cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))
    seg_text = "\n".join(f"- {s.get('title','')}: {s.get('summary','')}" for s in segments[:8])
    user = f"视频标题：{title}\n\n整体摘要：{summary[:600]}\n\n段落摘要：\n{seg_text[:800]}"
    default: dict[str, list[str]] = {k: [] for k in KIND_MAP}
    raw = llm_generate(provider=provider, system=EXTRACT_SYSTEM, user=user, temperature=0)
    result: dict[str, list[str]] = parse_llm_json(raw, default)
    for key in default:
        if key not in result or not isinstance(result[key], list): result[key] = []
        result[key] = [str(e).strip() for e in result[key] if isinstance(e, str) and e.strip()][:8]
    cache_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    time.sleep(0.4)
    return result


def aggregate_entities(
    videos: list[dict[str, Any]], extraction_map: dict[str, dict[str, list[str]]],
) -> dict[str, dict[str, dict[str, Any]]]:
    entities: dict[str, dict[str, dict[str, Any]]] = {k: {} for k in ENTITY_KINDS}
    for video in videos:
        vid = video["videoId"]
        extracted = extraction_map.get(vid, {})
        per_kind: dict[str, list[str]] = {kind: dedupe(extracted.get(field, [])) for field, kind in KIND_MAP.items()}
        for kind, names in per_kind.items():
            for name in names:
                if name not in entities[kind]:
                    entities[kind][name] = {
                        "kind": kind, "slug": slugify(name), "title": name, "videoIds": [],
                        **{rel: [] for rel in REL_KEY_MAP.values()},
                    }
                entry = entities[kind][name]
                if vid not in entry["videoIds"]: entry["videoIds"].append(vid)
                for other_kind, other_names in per_kind.items():
                    rel_key = REL_KEY_MAP[other_kind]
                    for oname in other_names:
                        if oname != name and oname not in entry[rel_key]: entry[rel_key].append(oname)
    for bucket in entities.values():
        for entry in bucket.values():
            for rk in REL_KEY_MAP.values(): entry[rk] = dedupe(entry[rk])[:20]
    return entities


def synthesize_entity(
    entry: dict[str, Any], videos_by_id: dict[str, dict[str, Any]], provider: str, force: bool = False,
) -> dict[str, Any]:
    kind, slug = entry["kind"], entry["slug"]
    cache_path = CACHE_DIR / f"{kind}-{slug}.synthesis.json"
    if not force and cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))
    excerpts = [f"【{videos_by_id[v]['title']}】{videos_by_id[v]['summary']}" for v in entry["videoIds"][:10] if v in videos_by_id]
    user = (f"实体名称：{entry['title']}\n实体类型：{ENTITY_LABELS[kind]}\n\n相关视频摘要：\n" + "\n\n".join(excerpts[:8])[:2000])
    raw = llm_generate(provider=provider, system=SYNTHESIZE_SYSTEM, user=user, temperature=0.3)
    parsed = parse_llm_json(raw, {})
    synthesis = {"intro": str(parsed.get("intro") or ""), "story": str(parsed.get("story") or ""),
                 "highlights": [str(h) for h in parsed.get("highlights", []) if h][:5]}
    cache_path.write_text(json.dumps(synthesis, ensure_ascii=False, indent=2), encoding="utf-8")
    time.sleep(0.4)
    return synthesis


def cluster_category(kind: str, titles: list[str], provider: str, force: bool = False) -> dict[str, Any]:
    cache_path = CACHE_DIR / f"cluster-{kind}.json"
    if not force and cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))
    if not titles: return {"clusters": []}
    user = f"类别：{ENTITY_LABELS[kind]}\n实体列表（共{len(titles)}个）：\n" + "\n".join(f"- {t}" for t in titles[:60])
    raw = llm_generate(provider=provider, system=CLUSTER_SYSTEM, user=user, temperature=0.2)
    parsed = parse_llm_json(raw, {"clusters": []})
    clusters = [{"title": str(c.get("title","")), "items": [str(i) for i in c.get("items",[]) if isinstance(i,str)]}
                for c in parsed.get("clusters",[]) if isinstance(c, dict)]
    result = {"clusters": clusters}
    cache_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    time.sleep(0.4)
    return result


def build_graph_artifacts(entities: dict[str, dict[str, dict[str, Any]]]) -> None:
    nodes: list[dict[str, Any]] = []; edges: list[dict[str, Any]] = []; seen: set[tuple[str,str]] = set()
    inv_rel = {v: k for k, v in REL_KEY_MAP.items()}
    for kind, bucket in entities.items():
        for name, entry in bucket.items():
            nid = f"{kind}:{entry['slug']}"
            nodes.append({"id": nid, "label": name, "kind": kind, "categoryLabel": ENTITY_LABELS[kind], "count": len(entry["videoIds"])})
            for rel_key, target_kind in inv_rel.items():
                for tname in entry.get(rel_key, []):
                    te = entities.get(target_kind, {}).get(tname)
                    if not te: continue
                    tid = f"{target_kind}:{te['slug']}"
                    pair = (min(nid,tid), max(nid,tid))
                    if pair not in seen: seen.add(pair); edges.append({"source": nid, "target": tid, "kind": "related_to"})
    (GRAPH_DIR/"nodes.json").write_text(json.dumps(nodes, ensure_ascii=False, indent=2), encoding="utf-8")
    (GRAPH_DIR/"edges.json").write_text(json.dumps(edges, ensure_ascii=False, indent=2), encoding="utf-8")
    logging.info("Graph: %d nodes, %d edges", len(nodes), len(edges))


def build_knowledge_base(provider: str | None = None, force: bool = False) -> dict[str, int]:
    ensure_dirs()
    provider = provider or config.LLM_PROVIDER
    upload_dates = load_upload_dates()

    logging.info("Loading video records…")
    videos = load_video_records(upload_dates)
    if not videos:
        logging.warning("No processed videos found in %s", config.PROCESSED_DIR)
        return {}
    videos_by_id = {v["videoId"]: v for v in videos}

    logging.info("Phase 1 — Entity extraction (%d videos, provider=%s)…", len(videos), provider)
    extraction_map: dict[str, dict[str, list[str]]] = {}
    for i, video in enumerate(videos):
        logging.info("  [%d/%d] %s", i + 1, len(videos), video["title"][:60])
        extraction_map[video["videoId"]] = extract_entities_for_video(
            video["videoId"], video["title"], video["summary"], video["segments"], provider, force)

    logging.info("Phase 2 — Aggregating entities…")
    entities = aggregate_entities(videos, extraction_map)
    for kind in ENTITY_KINDS:
        entities[kind] = {n: e for n, e in entities[kind].items() if e["videoIds"]}

    logging.info("Phase 3 — Synthesizing entity dossiers…")
    full_entities: dict[str, list[dict[str, Any]]] = {}
    for kind in ENTITY_KINDS:
        bucket = sorted(entities[kind].values(), key=lambda e: (-len(e["videoIds"]), e["title"]))
        result_list = []
        for i, entry in enumerate(bucket):
            logging.info("  [%s %d/%d] %s", kind, i + 1, len(bucket), entry["title"])
            synthesis = synthesize_entity(entry, videos_by_id, provider, force)
            result_list.append({**entry, **synthesis, "videoCount": len(entry["videoIds"])})
        full_entities[kind] = result_list

    logging.info("Phase 4 — Clustering categories…")
    categories: dict[str, dict[str, Any]] = {}
    for kind in ENTITY_KINDS:
        titles = [e["title"] for e in full_entities[kind]]
        categories[kind] = cluster_category(kind, titles, provider, force)

    logging.info("Phase 5 — Writing artifacts…")
    build_graph_artifacts(entities)
    video_lite = [{k: v[k] for k in ("videoId","title","youtubeUrl","date","summary","thumbnail")} for v in videos]
    SITE_INDEX.write_text(json.dumps({"entities": full_entities, "categories": categories, "videos": video_lite},
                                     ensure_ascii=False, indent=2), encoding="utf-8")
    logging.info("site_index.json written")
    return {"videos": len(videos), **{k: len(full_entities[k]) for k in ENTITY_KINDS}}


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Buffett-style 6-category knowledge graph")
    parser.add_argument("--force", action="store_true", help="Re-extract even if cache exists")
    parser.add_argument("--provider", default=None, help="Override LLM_PROVIDER")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    counts = build_knowledge_base(provider=args.provider, force=args.force)
    logging.info("Done: %s", counts)


if __name__ == "__main__":
    main()
