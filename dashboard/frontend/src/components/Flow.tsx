import { ReactNode } from "react";

/**
 * Small reusable flowchart on a grid. Nodes sit in (col, row) cells; edges are orthogonal.
 * kinds: process (box), decision (baby-blue box with a dark left rule + "?"), io (rounded light-sage box), loop (dashed),
 * phase (graphite band). `tone` marks method identity (sage = Proposed, rose = Original, blue = auxiliary component).
 * The drawing is centred in its frame; edge labels carry a halo so they stay readable over lines.
 */
export type FNode = { id: string; col: number; row: number; title: string; sub?: string; kind?: "process" | "decision" | "io" | "loop" | "phase"; tone?: "sage" | "rose" | "blue" | "none"; w?: number };
export type FEdge = { from: string; to: string; label?: string; dashed?: boolean; via?: "right" | "left"; off?: number };

export function Flow({ nodes, edges, colW = 230, rowH = 84, nodeW = 200, nodeH = 58, caption, legend }:
  { nodes: FNode[]; edges: FEdge[]; colW?: number; rowH?: number; nodeW?: number; nodeH?: number; caption?: ReactNode; legend?: ReactNode }) {
  const cols = Math.max(...nodes.map((n) => n.col)) + 1;
  const rows = Math.max(...nodes.map((n) => n.row)) + 1;
  const M = 44; // side margin for edges routed left/right and their labels
  const W = cols * colW + 2 * M, H = rows * rowH + 12;
  const pos = (n: FNode) => {
    const w = n.w ? n.w * colW - (colW - nodeW) : nodeW;
    return { x: M + n.col * colW + (colW - nodeW) / 2, y: 6 + n.row * rowH, w, h: nodeH };
  };
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
  const paths = edges.map((e, i) => {
    const a = pos(byId[e.from]), b = pos(byId[e.to]);
    const ax = a.x + a.w / 2, bx = b.x + b.w / 2;
    let d: string, lx: number, ly: number;
    if (e.via) {
      const side = e.via === "right" ? Math.max(a.x + a.w, b.x + b.w) + 14 + (e.off ?? 0) : Math.min(a.x, b.x) - 14 - (e.off ?? 0);
      const sx = e.via === "right" ? a.x + a.w : a.x, ex = e.via === "right" ? b.x + b.w : b.x;
      const ay = a.y + a.h / 2, by = b.y + b.h / 2;
      d = `M${sx},${ay} H${side} V${by} H${ex}`; lx = e.via === "right" ? side + 9 : side - 9; ly = (ay + by) / 2;
    } else if (Math.abs(ax - bx) < 1) {
      const down = b.y > a.y;
      const y1 = down ? a.y + a.h : a.y, y2 = down ? b.y : b.y + b.h;
      d = `M${ax},${y1} V${y2}`; lx = ax + 5; ly = (y1 + y2) / 2;
    } else if (Math.abs(a.y - b.y) < 1) {
      const right = b.x > a.x;
      const x1 = right ? a.x + a.w : a.x, x2 = right ? b.x : b.x + b.w, y = a.y + a.h / 2;
      d = `M${x1},${y} H${x2}`; lx = (x1 + x2) / 2 - 10; ly = y - 5;
    } else {
      const y1 = a.y + a.h, my = b.y - (rowH - nodeH) / 2;
      d = `M${ax},${y1} V${my} H${bx} V${b.y}`; lx = (ax + bx) / 2 - 10; ly = my - 4;
    }
    return (
      <g key={i}>
        <path d={d} fill="none" stroke="#4a514e" strokeWidth={1.4} strokeDasharray={e.dashed ? "4 3" : undefined} markerEnd="url(#arr)" />
        {e.label && (e.via
          ? <text x={lx} y={ly} fontSize={11.5} fontWeight={600} fill="#2c5470" textAnchor="middle" dominantBaseline="middle"
              transform={`rotate(-90 ${lx} ${ly})`} stroke="#fbfaf6" strokeWidth={3.5} paintOrder="stroke">{e.label}</text>
          : <text x={lx} y={ly} fontSize={11.5} fontWeight={600} fill="#2c5470" dominantBaseline="middle"
              stroke="#fbfaf6" strokeWidth={3.5} paintOrder="stroke">{e.label}</text>)}
      </g>
    );
  });
  return (
    <figure className="m-0">
      <div className="overflow-x-auto border border-line bg-panel py-2">
        <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{ display: "block", margin: "0 auto" }} role="img" aria-label={typeof caption === "string" ? caption : "flowchart"}>
          <defs>
            <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
              <path d="M0,0 L10,5 L0,10 z" fill="#4a514e" />
            </marker>
          </defs>
          {paths}
          {nodes.map((n) => {
            const p = pos(n);
            const kind = n.kind ?? "process";
            const stroke = kind === "decision" ? "#2c5470" : n.tone === "sage" ? "#3d7660" : n.tone === "rose" ? "#ba6d8b"
              : n.tone === "blue" ? "#5f8fae" : "#303634";
            const fill = kind === "phase" ? "#303634" : kind === "decision" ? "#e6eff5" : kind === "io" ? "#dce6de"
              : n.tone === "sage" ? "#eef4f0" : n.tone === "rose" ? "#f8eef2" : n.tone === "blue" ? "#eef4f8" : "#ffffff";
            return (
              <g key={n.id}>
                <rect x={p.x} y={p.y} width={p.w} height={p.h} rx={kind === "io" ? 12 : 1} fill={fill} stroke={stroke}
                  strokeWidth={kind === "decision" || (n.tone && n.tone !== "none") ? 1.8 : 1.2} strokeDasharray={kind === "loop" ? "5 3" : undefined} />
                {kind === "decision" && <rect x={p.x} y={p.y} width={6} height={p.h} fill={stroke} />}
                <foreignObject x={p.x + (kind === "decision" ? 9 : 6)} y={p.y + 3} width={p.w - 14} height={p.h - 6}>
                  <div style={{ fontSize: 12.5, lineHeight: "15.5px", color: kind === "phase" ? "#f5f3ed" : "#222725", height: "100%",
                    display: "flex", flexDirection: "column", justifyContent: "center" }}>
                    <div style={{ fontWeight: 600 }}>{n.title}{kind === "decision" ? " ?" : ""}</div>
                    {n.sub && <div style={{ fontSize: 11.5, color: kind === "phase" ? "#dcdcd4" : "#474e4a" }}>{n.sub}</div>}
                  </div>
                </foreignObject>
              </g>
            );
          })}
        </svg>
      </div>
      <figcaption className="text-[12.5px] text-ink-2 mt-1.5 flex flex-wrap justify-between gap-x-6 gap-y-1">
        <span>{caption}</span>
        <span className="flex flex-wrap gap-x-4 gap-y-1">
          <FlowKey fill="#ffffff" stroke="#303634" label="process" />
          <FlowKey fill="#e6eff5" stroke="#2c5470" label="decision" bar />
          <FlowKey fill="#dce6de" stroke="#303634" label="input / output" round />
          {legend}
        </span>
      </figcaption>
    </figure>
  );
}

function FlowKey({ fill, stroke, label, bar, round }: { fill: string; stroke: string; label: string; bar?: boolean; round?: boolean }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <svg width="20" height="12"><rect x="1" y="1" width="18" height="10" rx={round ? 4 : 0} fill={fill} stroke={stroke} />
        {bar && <rect x="1" y="1" width="3" height="10" fill={stroke} />}</svg>{label}
    </span>
  );
}
