import Link from "next/link";
import { notFound } from "next/navigation";

import { getEntity, getEntityRelations } from "@/lib/content";
import { ENTITY_KINDS, ENTITY_LABELS, type EntityKind, type KnowledgeEntity } from "@/lib/types";
import { youtubeWatchUrl } from "@/lib/youtube";

function isEntityKind(kind: string): kind is EntityKind {
  return ENTITY_KINDS.includes(kind as EntityKind);
}

function RelatedGroup({
  kind,
  entities,
}: {
  kind: EntityKind;
  entities: KnowledgeEntity[];
}) {
  if (!entities.length) return null;
  return (
    <div className="right-panel-group">
      <div className="right-panel-group-label">{ENTITY_LABELS[kind]}</div>
      <div className="right-panel-links">
        {entities.slice(0, 8).map((e) => (
          <Link
            key={e.slug}
            href={`/knowledge/${kind}/${e.slug}`}
            className="right-panel-link"
          >
            {e.title}
            <span className="muted"> {e.videoCount}</span>
          </Link>
        ))}
      </div>
    </div>
  );
}

export default async function EntityDossierPage({
  params,
}: {
  params: Promise<{ kind: string; slug: string }>;
}) {
  const { kind, slug } = await params;
  if (!isEntityKind(kind)) return notFound();

  const entity = await getEntity(kind, slug);
  if (!entity) return notFound();

  const relations = await getEntityRelations(entity);

  const hasRightPanel =
    relations.people.length > 0 ||
    relations.organizations.length > 0 ||
    relations.companies.length > 0 ||
    relations.places.length > 0 ||
    relations.concepts.length > 0 ||
    relations.events.length > 0;

  return (
    <div className="dossier-layout">
      {/* ── Left column ── */}
      <div className="dossier-main">
        {/* Breadcrumb + title */}
        <header className="panel dossier-header">
          <nav className="breadcrumb">
            <Link href="/knowledge" className="muted">知识库</Link>
            <span className="muted"> / </span>
            <Link href={`/knowledge/${kind}`} className="muted">{ENTITY_LABELS[kind]}</Link>
            <span className="muted"> / </span>
            <span>{entity.title}</span>
          </nav>
          <div className="dossier-kind-badge">{ENTITY_LABELS[kind]}</div>
          <h1 className="dossier-title">{entity.title}</h1>
          <div className="muted" style={{ marginTop: 6 }}>出现于 {entity.videoCount} 个视频</div>
        </header>

        {/* 简介 */}
        {entity.intro && (
          <section className="panel dossier-section">
            <h2 className="dossier-section-title">简介</h2>
            <p className="dossier-body">{entity.intro}</p>
          </section>
        )}

        {/* 故事 */}
        {entity.story && (
          <section className="panel dossier-section">
            <h2 className="dossier-section-title">故事</h2>
            <p className="dossier-body">{entity.story}</p>
          </section>
        )}

        {/* 精选 */}
        {entity.highlights.length > 0 && (
          <section className="panel dossier-section">
            <h2 className="dossier-section-title">精选</h2>
            <ul className="dossier-highlights">
              {entity.highlights.map((h, i) => (
                <li key={i}>{h}</li>
              ))}
            </ul>
          </section>
        )}

        {/* 相关视频 */}
        {relations.videos.length > 0 && (
          <section className="panel dossier-section">
            <h2 className="dossier-section-title">相关视频</h2>
            <div className="dossier-video-list">
              {relations.videos.map((v) => (
                <div key={v.videoId} className="dossier-video-item">
                  <a href={v.youtubeUrl} target="_blank" rel="noopener noreferrer">
                    <img
                      src={v.thumbnail}
                      alt={v.title}
                      className="dossier-video-thumb"
                    />
                  </a>
                  <div className="dossier-video-body">
                    <div className="dossier-video-title">
                      <a
                        href={v.youtubeUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="dossier-video-title-link"
                      >
                        {v.title}
                      </a>
                    </div>
                    <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>{v.date}</div>
                    <div className="muted dossier-video-summary">{v.summary}</div>
                    <div className="dossier-video-actions">
                      <Link
                        className="link-button"
                        href={`/video/${v.videoId}/knowledge`}
                        style={{ fontSize: 12 }}
                      >
                        知识页
                      </Link>
                      <Link
                        className="link-button"
                        href={`/search?q=${encodeURIComponent(entity.title)}&videoId=${v.videoId}`}
                        style={{ fontSize: 12 }}
                      >
                        搜索观点
                      </Link>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>

      {/* ── Right panel ── */}
      {hasRightPanel && (
        <aside className="dossier-sidebar">
          <div className="right-panel">
            <div className="right-panel-title">关联知识</div>

            <RelatedGroup kind="person"       entities={relations.people} />
            <RelatedGroup kind="organization" entities={relations.organizations} />
            <RelatedGroup kind="company"      entities={relations.companies} />
            <RelatedGroup kind="place"        entities={relations.places} />
            <RelatedGroup kind="concept"      entities={relations.concepts} />
            <RelatedGroup kind="event"        entities={relations.events} />
          </div>
        </aside>
      )}
    </div>
  );
}
