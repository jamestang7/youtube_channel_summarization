import { execFile } from "node:child_process";
import fs from "node:fs/promises";
import path from "node:path";
import { promisify } from "node:util";

import { readEvents } from "./events";
import type {
  CategoryMeta,
  EntityKind,
  GraphEdge,
  GraphNode,
  KnowledgeEntity,
  KnowledgeIndex,
  KnowledgeVideo,
  OutlineSegment,
  RankedVideo,
  UsageEvent,
  VideoOutline,
} from "./types";

const execFileAsync = promisify(execFile);

// ─── Paths ───────────────────────────────────────────────────────────────────

const PROCESSED_DIR  = path.join(process.cwd(), "..", "data", "processed");
const DB_FILE        = path.join(process.cwd(), "..", "data", "project.db");
const KNOWLEDGE_DIR  = path.join(process.cwd(), "..", "data", "knowledge");
const SITE_INDEX     = path.join(KNOWLEDGE_DIR, "site_index.json");
const GRAPH_NODES    = path.join(KNOWLEDGE_DIR, "graph", "nodes.json");
const GRAPH_EDGES    = path.join(KNOWLEDGE_DIR, "graph", "edges.json");

const RECENT_DAYS = 14;

// ─── site_index.json loader (cached for the process lifetime in dev) ─────────

let _indexCache: KnowledgeIndex | null = null;

const EMPTY_INDEX: KnowledgeIndex = {
  entities:   { person: [], organization: [], company: [], place: [], concept: [], event: [] },
  categories: { person: { clusters: [] }, organization: { clusters: [] }, company: { clusters: [] }, place: { clusters: [] }, concept: { clusters: [] }, event: { clusters: [] } },
  videos:     [],
};

async function loadIndex(): Promise<KnowledgeIndex> {
  if (_indexCache) return _indexCache;

  let raw: string;
  try {
    raw = await fs.readFile(SITE_INDEX, "utf-8");
  } catch {
    // site_index.json doesn't exist yet — return empty index so pages render
    _indexCache = structuredClone(EMPTY_INDEX);
    return _indexCache;
  }

  const parsed = JSON.parse(raw) as Record<string, unknown>;

  // Detect old flat schema (had top-level "concepts", "people" keys instead of "entities")
  if (!parsed.entities || typeof parsed.entities !== "object") {
    console.warn(
      "[knowledge] site_index.json uses the old schema. " +
      "Run `uv run python -m youtube_rag.main knowledge` to regenerate."
    );
    _indexCache = structuredClone(EMPTY_INDEX);
    // carry over the old videos array if present
    if (Array.isArray(parsed.videos)) {
      _indexCache.videos = parsed.videos as KnowledgeVideo[];
    }
    return _indexCache;
  }

  _indexCache = parsed as unknown as KnowledgeIndex;
  return _indexCache;
}

// ─── Knowledge index accessors ────────────────────────────────────────────────

export async function getKnowledgeIndex(): Promise<KnowledgeIndex> {
  return loadIndex();
}

export async function getKnowledgeVideos(): Promise<KnowledgeVideo[]> {
  const index = await loadIndex();
  return index.videos;
}

export async function getKnowledgeVideoById(videoId: string): Promise<KnowledgeVideo | null> {
  const index = await loadIndex();
  return index.videos.find((v) => v.videoId === videoId) ?? null;
}

export async function getAllEntities(kind: EntityKind): Promise<KnowledgeEntity[]> {
  const index = await loadIndex();
  return index.entities[kind] ?? [];
}

export async function getEntity(kind: EntityKind, slug: string): Promise<KnowledgeEntity | null> {
  const index = await loadIndex();
  return (index.entities[kind] ?? []).find((e) => e.slug === slug) ?? null;
}

export async function getCategoryMeta(kind: EntityKind): Promise<CategoryMeta> {
  const index = await loadIndex();
  return index.categories[kind] ?? { clusters: [] };
}

export async function getEntityRelations(entity: KnowledgeEntity): Promise<{
  people: KnowledgeEntity[];
  organizations: KnowledgeEntity[];
  companies: KnowledgeEntity[];
  places: KnowledgeEntity[];
  concepts: KnowledgeEntity[];
  events: KnowledgeEntity[];
  videos: KnowledgeVideo[];
}> {
  const index = await loadIndex();
  const byTitle = (kind: EntityKind, titles: string[]) =>
    (index.entities[kind] ?? []).filter((e) => titles.includes(e.title));

  return {
    people:        byTitle("person",       entity.relatedPeople),
    organizations: byTitle("organization", entity.relatedOrganizations),
    companies:     byTitle("company",      entity.relatedCompanies),
    places:        byTitle("place",        entity.relatedPlaces),
    concepts:      byTitle("concept",      entity.relatedConcepts),
    events:        byTitle("event",        entity.relatedEvents),
    videos:        index.videos.filter((v) => entity.videoIds.includes(v.videoId)),
  };
}

export async function getKnowledgeGraph(): Promise<{ nodes: GraphNode[]; edges: GraphEdge[] }> {
  const [nodesRaw, edgesRaw] = await Promise.all([
    fs.readFile(GRAPH_NODES, "utf-8"),
    fs.readFile(GRAPH_EDGES, "utf-8"),
  ]);
  return {
    nodes: JSON.parse(nodesRaw) as GraphNode[],
    edges: JSON.parse(edgesRaw) as GraphEdge[],
  };
}

// ─── Homepage signals (unchanged logic, updated to use new index) ─────────────

function withinRecentWindow(ts: string, days: number): boolean {
  return new Date(ts).getTime() >= Date.now() - days * 86400_000;
}

function scoreEvents(events: UsageEvent[], videoId: string): number {
  let score = 0;
  for (const e of events) {
    if (!withinRecentWindow(e.ts, RECENT_DAYS) || e.payload.videoId !== videoId) continue;
    if (e.type === "source_clicked")          score += 3;
    if (e.type === "outline_opened")          score += 2;
    if (e.type === "related_search_clicked")  score += 1.5;
    if (e.type === "query_submitted")         score += 1;
  }
  return score;
}

export async function getHomepageSignals(): Promise<{
  hotQuestions: string[];
  hotTopics: Array<{ videoId: string; title: string; score: number }>;
  topVideos: RankedVideo[];
}> {
  const [events, index] = await Promise.all([readEvents(), loadIndex()]);

  const queryCount = new Map<string, number>();
  for (const e of events) {
    if (e.type === "query_submitted" && withinRecentWindow(e.ts, 7) && e.payload.query) {
      const q = e.payload.query.trim();
      queryCount.set(q, (queryCount.get(q) ?? 0) + 1);
    }
  }

  const rankedRows: RankedVideo[] = index.videos.map((v) => ({
    videoId:   v.videoId,
    title:     v.title,
    thumbnail: v.thumbnail,
    youtubeUrl: v.youtubeUrl,
    summary:   v.summary,
    date:      v.date,
    type:      "深度解读",
    status:    "可检索",
    score:     scoreEvents(events, v.videoId),
  }));

  const hotTopics = rankedRows.filter((r) => r.score > 0).slice(0, 6)
    .map((r) => ({ videoId: r.videoId, title: r.title, score: r.score }));
  const hotQuestions = [...queryCount.entries()].sort((a, b) => b[1] - a[1]).slice(0, 6).map(([q]) => q);
  const topVideos = [...rankedRows].sort((a, b) => b.date.localeCompare(a.date)).slice(0, 4);

  return { hotQuestions, hotTopics, topVideos };
}

// ─── Legacy outline helpers (for /video/[id]/outline) ────────────────────────

async function readUploadDates(): Promise<Map<string, string>> {
  const script = [
    "import json, sqlite3, sys",
    "conn = sqlite3.connect(sys.argv[1])",
    "rows = conn.execute('SELECT video_id, upload_date FROM videos').fetchall()",
    "conn.close()",
    "print(json.dumps(rows, ensure_ascii=False))",
  ].join("; ");
  try {
    const { stdout } = await execFileAsync("python", ["-c", script, DB_FILE], {
      cwd: process.cwd(), windowsHide: true,
    });
    const rows = JSON.parse(stdout) as Array<[string, string | null]>;
    const m = new Map<string, string>();
    for (const [vid, d] of rows) {
      if (!d) continue;
      const raw = d.trim();
      const iso = /^\d{8}$/.test(raw)
        ? `${raw.slice(0,4)}-${raw.slice(4,6)}-${raw.slice(6,8)}`
        : new Date(raw).toISOString().slice(0, 10);
      m.set(vid, iso);
    }
    return m;
  } catch { return new Map(); }
}

export async function getVideoOutline(videoId: string): Promise<VideoOutline | null> {
  try {
    const uploadDates = await readUploadDates();
    const filePath = path.join(PROCESSED_DIR, `${videoId}.cleaned.json`);
    const [raw, stat] = await Promise.all([fs.readFile(filePath, "utf-8"), fs.stat(filePath)]);
    const data = JSON.parse(raw) as {
      video_id: string; title: string; youtube_url?: string | null;
      cleaned_full_text?: string;
      segments?: Array<{ start?: number; end?: number; text?: string }>;
    };
    const segs = (data.segments ?? []).slice(0, 12).map((s) => {
      const t = s.text ?? "";
      const clean = t.replace(/\s+/g, "");
      return {
        start: s.start ?? 0,
        end:   s.end ?? s.start ?? 0,
        title: clean.slice(0, 20) + (clean.length > 20 ? "…" : ""),
        description: clean.slice(20, 95) + (clean.length > 95 ? "…" : ""),
      } as OutlineSegment;
    });
    const full = data.cleaned_full_text ?? "";
    const summary = full.replace(/\s+/g, "").slice(0, 150) + (full.length > 150 ? "…" : "");
    const durationSec = (data.segments?.at(-1)?.end as number | undefined) ?? 0;
    const uploadDate = uploadDates.get(data.video_id) ?? stat.mtime.toISOString().slice(0, 10);
    return {
      videoId: data.video_id,
      title: data.title,
      youtubeUrl: data.youtube_url ?? `https://www.youtube.com/watch?v=${data.video_id}`,
      thumbnail: `https://i.ytimg.com/vi/${data.video_id}/hqdefault.jpg`,
      summary,
      meta: { date: uploadDate, type: "深度解读", status: uploadDates.has(data.video_id) ? "可检索" : "可检索 · 日期回退", durationSec },
      segments: segs,
    };
  } catch { return null; }
}

export function formatRange(start: number, end: number): string {
  const hms = (s: number) => {
    const t = Math.max(0, Math.floor(s));
    const h = Math.floor(t / 3600), m = Math.floor((t % 3600) / 60), sec = t % 60;
    return h > 0
      ? `${String(h).padStart(2,"0")}:${String(m).padStart(2,"0")}:${String(sec).padStart(2,"0")}`
      : `${String(m).padStart(2,"0")}:${String(sec).padStart(2,"0")}`;
  };
  return `${hms(start)} - ${hms(end)}`;
}
