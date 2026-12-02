// ─── Usage event types ──────────────────────────────────────────────────────

export type EventType =
  | "query_submitted"
  | "source_clicked"
  | "outline_opened"
  | "related_search_clicked"
  | "knowledge_note_opened"
  | "graph_opened";

export type EventPayload = {
  query?: string;
  videoId?: string;
  sourceIndex?: number;
  sourceUrl?: string;
  noteSlug?: string;
  noteKind?: string;
};

export type UsageEvent = {
  id: string;
  type: EventType;
  ts: string;
  payload: EventPayload;
};

// ─── Legacy outline types (kept for /video/[id]/outline pages) ───────────────

export type OutlineSegment = {
  start: number;
  end: number;
  title: string;
  description: string;
};

export type VideoOutline = {
  videoId: string;
  title: string;
  youtubeUrl: string;
  thumbnail: string;
  summary: string;
  meta: { date: string; type: string; status: string; durationSec: number };
  segments: OutlineSegment[];
};

export type RankedVideo = {
  videoId: string;
  title: string;
  thumbnail: string;
  youtubeUrl: string;
  summary: string;
  date: string;
  type: string;
  status: string;
  score: number;
};

// ─── New 6-category knowledge graph types ────────────────────────────────────

export type EntityKind =
  | "person"
  | "organization"
  | "company"
  | "place"
  | "concept"
  | "event";

export const ENTITY_LABELS: Record<EntityKind, string> = {
  person:       "人物",
  organization: "组织",
  company:      "公司",
  place:        "地方",
  concept:      "概念",
  event:        "事件",
};

export const ENTITY_KINDS: EntityKind[] = [
  "person", "organization", "company", "place", "concept", "event",
];

/** Full entity record as stored in site_index.json / entities[kind][n] */
export type KnowledgeEntity = {
  kind: EntityKind;
  slug: string;
  title: string;
  videoIds: string[];
  videoCount: number;
  // LLM-generated dossier fields
  intro: string;
  story: string;
  highlights: string[];
  // cross-category relations
  relatedPeople: string[];
  relatedOrganizations: string[];
  relatedCompanies: string[];
  relatedPlaces: string[];
  relatedConcepts: string[];
  relatedEvents: string[];
};

/** Lightweight video record stored in site_index.json / videos[] */
export type KnowledgeVideo = {
  videoId: string;
  title: string;
  youtubeUrl: string;
  date: string;
  summary: string;
  thumbnail: string;
};

/** LLM-generated cluster for a category landing page */
export type CategoryCluster = {
  title: string;
  items: string[];
};

export type CategoryMeta = {
  clusters: CategoryCluster[];
};

/** Root shape of data/knowledge/site_index.json */
export type KnowledgeIndex = {
  entities: Record<EntityKind, KnowledgeEntity[]>;
  categories: Record<EntityKind, CategoryMeta>;
  videos: KnowledgeVideo[];
};

/** Graph artifact types */
export type GraphNode = {
  id: string;
  label: string;
  kind: EntityKind;
  categoryLabel: string;
  count: number;
};

export type GraphEdge = {
  source: string;
  target: string;
  kind: string;
};
