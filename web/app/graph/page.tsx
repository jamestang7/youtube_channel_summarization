import Link from "next/link";

import { getKnowledgeGraph } from "@/lib/content";

export default async function GraphPage() {
  const graph = await getKnowledgeGraph();
  const topNodes = [...graph.nodes]
    .sort((a, b) => (b.count ?? 0) - (a.count ?? 0) || a.label.localeCompare(b.label))
    .slice(0, 24);

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <section className="panel">
        <h1 style={{ marginTop: 0 }}>知识图谱</h1>
        <p className="muted">当前版本先提供图谱摘要和高频节点列表。后续可以在此基础上接入真正的交互式 graph UI。</p>
        <div className="graph-stats">
          <div className="graph-stat-card">
            <strong>{graph.nodes.length}</strong>
            <span className="muted">节点</span>
          </div>
          <div className="graph-stat-card">
            <strong>{graph.edges.length}</strong>
            <span className="muted">关系</span>
          </div>
        </div>
      </section>

      <section className="panel">
        <h2 style={{ marginTop: 0 }}>高频知识节点</h2>
        <div className="knowledge-list compact">
          {topNodes.map((node) => (
            <Link key={node.id} className="knowledge-list-item" href={toHref(node)}>
              <strong>{node.label}</strong>
              <span className="muted">类型：{node.kind}</span>
              {typeof node.count === "number" ? <span className="muted">关联次数：{node.count}</span> : null}
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}

function toHref(node: { id: string; kind: string }): string {
  if (node.kind === "video") {
    return `/video/${node.id.replace("video:", "")}/knowledge`;
  }
  const slug = node.id.split(":")[1] ?? "";
  return `/knowledge/${node.kind}/${slug}`;
}
