import Link from "next/link";

import { getKnowledgeIndex } from "@/lib/content";
import { ENTITY_KINDS, ENTITY_LABELS } from "@/lib/types";

export default async function KnowledgeHubPage() {
  const index = await getKnowledgeIndex();
  return (
    <div style={{ display: "grid", gap: 24 }}>
      <section className="panel">
        <h1 style={{ marginTop: 0 }}>频道知识库</h1>
        <p className="muted">
          由 AI 从频道视频中提炼的结构化知识卡片，分为六大类别。
        </p>
      </section>
      <div className="category-grid">
        {ENTITY_KINDS.map((kind) => {
          const entities = index.entities[kind] ?? [];
          const top = entities.slice(0, 6);
          return (
            <div key={kind} className="panel category-card-full">
              <div className="category-card-full-header">
                <h2 style={{ margin: 0 }}>{ENTITY_LABELS[kind]}</h2>
                <Link className="link-button" href={`/knowledge/${kind}`}>
                  查看全部 ({entities.length})
                </Link>
              </div>
              <div className="chips" style={{ marginTop: 14 }}>
                {top.map((e) => (
                  <Link key={e.slug} className="chip" href={`/knowledge/${kind}/${e.slug}`}>
                    {e.title}
                  </Link>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
