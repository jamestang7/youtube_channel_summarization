import Link from "next/link";

import { getAllEntities, getHomepageSignals } from "@/lib/content";
import { ENTITY_KINDS, ENTITY_LABELS, type EntityKind } from "@/lib/types";
import OutlineCard from "@/components/OutlineCard";

const CATEGORY_ICONS: Record<EntityKind, string> = {
  person:       "👤",
  organization: "🏛️",
  company:      "🏢",
  place:        "📍",
  concept:      "💡",
  event:        "📅",
};

const CATEGORY_DESCRIPTIONS: Record<EntityKind, string> = {
  person:       "频道重点人物档案，从权力路径到人际关系网络",
  organization: "党政军媒各类机构，了解其角色与内部派系",
  company:      "资本平台、商业集团与政商关系节点",
  place:        "各省市与区域，理解地方政治格局",
  concept:      "权力逻辑、政治派系与运作机制",
  event:        "重大案件、会议与历史节点",
};

export default async function HomePage() {
  const [data, allCounts] = await Promise.all([
    getHomepageSignals(),
    Promise.all(ENTITY_KINDS.map((k) => getAllEntities(k).then((e) => ({ kind: k, count: e.length })))),
  ]);

  const counts = Object.fromEntries(allCounts.map((c) => [c.kind, c.count])) as Record<EntityKind, number>;

  const defaultQuestions = [
    "鲁社长如何评价薄瓜瓜？",
    "王立军如何登上历史舞台？",
    "泰国政治的三个阶段是什么？",
    "他信为什么会下台？",
  ];

  return (
    <div className="home-layout">
      <section className="panel hero-panel">
        <h1 style={{ marginTop: 0 }}>政经鲁社长频道检索</h1>
        <p className="muted">用检索证据回答问题，支持时间戳回看、知识卡片浏览与观点追踪。</p>
        <form action="/search" method="get">
          <div style={{ display: "flex", gap: 10 }}>
            <input className="hero-input" name="q" placeholder="例如：鲁社长如何评价薄瓜瓜？" />
            <button className="hero-button" type="submit">搜索</button>
          </div>
        </form>
      </section>

      <h2 className="section-title">大家最近在问什么</h2>
      <section className="panel chips">
        {(data.hotQuestions.length ? data.hotQuestions : defaultQuestions).map((q) => (
          <Link key={q} className="chip" href={`/search?q=${encodeURIComponent(q)}`}>{q}</Link>
        ))}
      </section>

      <h2 className="section-title">知识库</h2>
      <section className="category-grid">
        {ENTITY_KINDS.map((kind) => (
          <Link key={kind} href={`/knowledge/${kind}`} className="category-card">
            <div className="category-card-icon">{CATEGORY_ICONS[kind]}</div>
            <div className="category-card-body">
              <div className="category-card-label">{ENTITY_LABELS[kind]}</div>
              <div className="category-card-count">{counts[kind] ?? 0} 个词条</div>
              <div className="category-card-desc muted">{CATEGORY_DESCRIPTIONS[kind]}</div>
            </div>
          </Link>
        ))}
      </section>

      {data.hotTopics.length > 0 && (
        <>
          <h2 className="section-title">近期热门主题</h2>
          <section className="panel chips">
            {data.hotTopics.map((topic) => (
              <Link
                key={topic.videoId}
                className="chip"
                href={`/search?q=${encodeURIComponent(topic.title)}&videoId=${topic.videoId}&event=related&auto=0`}
              >
                {topic.title}
              </Link>
            ))}
          </section>
        </>
      )}

      <h2 className="section-title">近期值得先看</h2>
      <section className="video-grid">
        {data.topVideos.map((video) => (
          <OutlineCard
            key={video.videoId}
            videoId={video.videoId}
            title={video.title}
            thumbnail={video.thumbnail}
            youtubeUrl={video.youtubeUrl}
            date={video.date}
            type={video.type}
            status={video.status}
          />
        ))}
      </section>
    </div>
  );
}
