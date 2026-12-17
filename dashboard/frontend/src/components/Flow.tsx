import { ReactNode } from "react";

/**
 * Small reusable flowchart on a grid. Nodes sit in (col, row) cells; edges are orthogonal.
 * kinds: process (box), decision (box with a double left rule + "?"), io (rounded), loop (dashed),
 * phase (graphite band). `tone` marks method identity (sage = Proposed, rose = Original).
 */
export type FNode = { id: string; col: number; row: number; title: string; sub?: string; kind?: "process" | "decision" | "io" | "loop" | "phase"; tone?: "sage" | "rose" | "none"; w?: number };
export type FEdge = { from: string; to: string; label?: string; dashed?: boolean; via?: "right" | "left" };

export function Flow({ nodes, edges, colW = 230, rowH = 84, nodeW = 200, nodeH = 58, caption, legend }:
  { nodes: FNode[]; edges: FEdge[]; colW?: number; rowH?: number; nodeW?: number; nodeH?: number; caption?: ReactNode; legend?: ReactNode }) {
  const cols = Math.max(...nodes.map((n) => n.col)) + 1;
  const rows = Math.max(...nodes.map((n) => n.row)) + 1;
  const W = cols * colW + 40, H = rows * rowH + 10;
  const pos = (n: FNode) => {
    const w = n.w ? n.w * colW - (colW - nodeW) : nodeW;
    return { x: 20 + n.col * colW + (colW - nodeW) / 2, y: 6 + n.row * rowH, w, h: nodeH };
  };
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
  const paths = edges.map((e, i) => {
    const a = pos(byId[e.from]), b = pos(byId[e.to]);
    const ax = a.x + a.w / 2, bx = b.x + b.w / 2;
    let d: string, lx: number, ly: number;
    if (e.via) {
      const side = e.via === "right" ? Math.max(a.x + a.w, b.x + b.w) + 14 : Math.min(a.x, b.x) - 14;
      const sx = e.via === "right" ? a.x + a.w : a.x, ex = e.via === "right" ? b.x + b.w : b.x;
      const ay = a.y + a.h / 2, by = b.y + b.h / 2;
      d = `M${sx},${ay} H${side} V${by} H${ex}`; lx = side + 3; ly = (ay + by) / 2;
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
        <path d={d} fill="none" stroke="#545b57" strokeWidth={1.2} strokeDasharray={e.dashed ? "4 3" : undefined} markerEnd="url(#arr)" />
        {e.label && <text x={lx} y={ly} fontSize={11} fill="#545b57" dominantBaseline="middle">{e.label}</text>}
      </g>
    );
  });
  return (
    <figure className="m-0">
      <div className="overflow-x-auto border border-line bg-panel">
        <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={typeof caption === "string" ? caption : "flowchart"}>
          <defs>
            <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
              <path d="M0,0 L10,5 L0,10 z" fill="#545b57" />
            </marker>
          </defs>
          {paths}
          {nodes.map((n) => {
            const p = pos(n);
            const kind = n.kind ?? "process";
            const stroke = n.tone === "sage" ? "#567b67" : n.tone === "rose" ? "#c38d96" : "#303634";
            const fill = kind === "phase" ? "#303634" : "#ffffff";
            return (
              <g key={n.id}>
                <rect x={p.x} y={p.y} width={p.w} height={p.h} rx={kind === "io" ? 12 : 1} fill={fill} stroke={stroke}
                  strokeWidth={n.tone && n.tone !== "none" ? 1.8 : 1} strokeDasharray={kind === "loop" ? "5 3" : undefined} />
                {kind === "decision" && <rect x={p.x} y={p.y} width={5} height={p.h} fill={stroke} />}
                <foreignObject x={p.x + (kind === "decision" ? 9 : 6)} y={p.y + 3} width={p.w - 14} height={p.h - 6}>
                  <div style={{ fontSize: 12, lineHeight: "15px", color: kind === "phase" ? "#f5f3ed" : "#262b29", height: "100%",
                    display: "flex", flexDirection: "column", justifyContent: "center" }}>
                    <div style={{ fontWeight: 600 }}>{n.title}{kind === "decision" ? " ?" : ""}</div>
                    {n.sub && <div style={{ fontSize: 11, color: kind === "phase" ? "#d9d8cf" : "#545b57" }}>{n.sub}</div>}
                  </div>
                </foreignObject>
              </g>
            );
          })}
        </svg>
      </div>
      {(caption || legend) && <figcaption className="text-[12px] text-ink-3 mt-1 flex justify-between gap-4"><span>{caption}</span><span>{legend}</span></figcaption>}
    </figure>
  );
}
