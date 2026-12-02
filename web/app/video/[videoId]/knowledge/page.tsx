import Link from "next/link";
import { notFound } from "next/navigation";

import { getKnowledgeVideo, getRelatedKnowledgeForVideo } from "@/lib/content";
import { youtubeWatchUrl } from "@/lib/youtube";

export default async function VideoKnowledgePage({ params }: { params: Promise<{ videoId: string }> }) {
  const { videoId } = await params;
  const [video, related] = await Promise.all([getKnowledgeVideo(videoId), getRelatedKnowledgeForVideo(videoId)]);
  if (!video) return notFound();

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <section className="panel">
        <h1 style={{ marginTop: 0 }}>{video.title}</h1>
        <div className="muted">{video.date}</div>
        <p className="muted" style={{ marginTop: 12 }}>{video.summary}</p>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <a className="link-button" href={video.youtubeUrl} target="_blank" rel="noopener noreferrer">
            打开原视频
          </a>
          <Link className="link-button" href={`/search?q=${encodeURIComponent(video.title)}&videoId=${video.videoId}`}>
            去搜索
          </Link>
          <Link className="link-button" href={`/video/${video.videoId}/outline`}>
            查看大纲
          </Link>
        </div>
      </section>

      <section className="panel">
        <h2 style={{ marginTop: 0 }}>知识标签</h2>
        <div className="chips">
          {video.concepts.map((item) => (
            <Link key={`c-${item}`} className="chip" href={`/knowledge/concept/${toSlug(item)}`}>
              {item}
            </Link>
          ))}
          {video.people.map((item) => (
            <Link key={`p-${item}`} className="chip" href={`/knowledge/person/${toSlug(item)}`}>
              {item}
            </Link>
          ))}
          {video.organizations.map((item) => (
            <Link key={`o-${item}`} className="chip" href={`/knowledge/organization/${toSlug(item)}`}>
              {item}
            </Link>
          ))}
          {video.events.map((item) => (
            <Link key={`e-${item}`} className="chip" href={`/knowledge/event/${toSlug(item)}`}>
              {item}
            </Link>
          ))}
        </div>
      </section>

      <section className="panel">
        <h2 style={{ marginTop: 0 }}>关键片段</h2>
        <div className="outline-list">
          {video.highlights.map((highlight, idx) => {
            const atUrl = youtubeWatchUrl(video.videoId, highlight.start_sec);
            return (
              <article key={`${highlight.start_sec}-${idx}`} className="outline-item">
                <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                  <a className="muted" href={atUrl} target="_blank" rel="noopener noreferrer" style={{ textDecoration: "underline", textUnderlineOffset: 2 }}>
                    {formatRange(highlight.start_sec, highlight.end_sec)}
                  </a>
                  <a className="link-button" href={atUrl} target="_blank" rel="noopener noreferrer" style={{ fontSize: 12, padding: "2px 8px" }}>
                    打开此段
                  </a>
                </div>
                <div style={{ fontWeight: 700, marginTop: 4 }}>{highlight.title}</div>
                <div className="muted" style={{ marginTop: 6 }}>{highlight.summary}</div>
              </article>
            );
          })}
        </div>
      </section>

      <section className="panel">
        <h2 style={{ marginTop: 0 }}>相关知识节点</h2>
        <div className="knowledge-list compact">
          {related.entities.map((entity) => (
            <Link key={`${entity.kind}-${entity.slug}`} className="knowledge-list-item" href={`/knowledge/${entity.kind}/${entity.slug}`}>
              <strong>{entity.title}</strong>
              <span className="muted">{entity.summary}</span>
            </Link>
          ))}
        </div>
      </section>

      <section className="panel">
        <h2 style={{ marginTop: 0 }}>相关视频</h2>
        <div className="knowledge-list compact">
          {related.relatedVideos.map((item) => (
            <Link key={item.videoId} className="knowledge-list-item" href={`/video/${item.videoId}/knowledge`}>
              <strong>{item.title}</strong>
              <span className="muted">{item.date}</span>
              <span className="muted">{item.summary}</span>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}

function formatRange(start: number, end: number): string {
  return `${hms(start)} - ${hms(end)}`;
}

function hms(sec: number): string {
  const t = Math.max(0, Math.floor(sec));
  const h = Math.floor(t / 3600);
  const m = Math.floor((t % 3600) / 60);
  const s = t % 60;
  if (h > 0) return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function toSlug(value: string): string {
  return value.toLowerCase().replace(/[^\w\u4e00-\u9fff-]+/g, "-").replace(/-+/g, "-").replace(/^-|-$/g, "") || "untitled";
}
