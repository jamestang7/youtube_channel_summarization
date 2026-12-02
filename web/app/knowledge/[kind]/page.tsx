import Link from "next/link";
import { notFound } from "next/navigation";

import { getAllEntities, getCategoryMeta } from "@/lib/content";
import { ENTITY_KINDS, ENTITY_LABELS, type EntityKind } from "@/lib/types";

function isEntityKind(kind: string): kind is EntityKind {
  return ENTITY_KINDS.includes(kind as EntityKind);
}

export default async function KnowledgeCategoryPage({
  params,
}: {
  params: Promise<{ kind: string }>;
}) {
  const { kind } = await params;
  if (!isEntityKind(kind)) return notFound();

  const [entities, meta] = await Promise.all([getAllEntities(kind), getCategoryMeta(kind)]);
  if (!entities) return notFound();

  const byTitle = Object.fromEntries(entities.map((e) => [e.title, e]));
  const clusteredTitles = new Set(meta.clusters.flatMap((c) => c.items));
  const unclustered = entities.filter((e) => !clusteredTitles.has(e.title));

  return (
    <div className="category-page-layout">
      <header className="panel category-header">
        <nav className="breadcrumb">
          <Link href="/knowledge" className="muted">知识库</Link>
          <span className="muted"> / </span>
          <span>{ENTITY_LABELS[kind]}</span>
        </nav>
        <h1 style={{ marginTop: 8, marginBottom: 4 }}>{ENTITY_LABELS[kind]}</h1>
        <p className="muted">{entities.length} 个词条</p>
      </header>

      {/* LLM-generated clusters */}
      {meta.clusters.map((cluster) => {
        const items = cluster.items.map((t) => byTitle[t]).filter(Boolean);
        if (!items.length) return null;
        return (
          <section key={cluster.title} className="cluster-section">
            <h2 className="cluster-title">{cluster.title}</h2>
            <div className="entity-card-grid">
              {items.map((entity) => (
                <Link
                  key={entity.slug}
                  href={`/knowledge/${kind}/${entity.slug}`}
                  className="entity-card"
                >
                  <div className="entity-card-title">{entity.title}</div>
                  <div className="entity-card-count muted">{entity.videoCount} 个视频</div>
                  {entity.intro && (
                    <div className="entity-card-intro muted">{entity.intro.slice(0, 60)}{entity.intro.length > 60 ? "…" : ""}</div>
                  )}
                </Link>
              ))}
            </div>
          </section>
        );
      })}

      {/* Unclustered entities */}
      {unclustered.length > 0 && (
        <section className="cluster-section">
          <h2 className="cluster-title">其他</h2>
          <div className="entity-card-grid">
            {unclustered.map((entity) => (
              <Link
                key={entity.slug}
                href={`/knowledge/${kind}/${entity.slug}`}
                className="entity-card"
              >
                <div className="entity-card-title">{entity.title}</div>
                <div className="entity-card-count muted">{entity.videoCount} 个视频</div>
                {entity.intro && (
                  <div className="entity-card-intro muted">{entity.intro.slice(0, 60)}{entity.intro.length > 60 ? "…" : ""}</div>
                )}
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
