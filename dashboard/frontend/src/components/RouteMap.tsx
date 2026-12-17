import React, { useMemo, useRef, useState } from "react";
import { bounds, Geo, Pos, Sol } from "../lib/sim";
import { CustomerMark, SAT_FILL, SAT_STROKE } from "./SolutionMap";

export type Layers = { truck: boolean; drones: boolean; customers: boolean; labels: boolean; satLabels: boolean };
export const ALL_LAYERS: Layers = { truck: true, drones: true, customers: true, labels: false, satLabels: true };
export type Pick = { kind: "depot" | "satellite" | "customer" | "drone" | "truck"; id: string } | null;

const W = 640;

/**
 * Interactive route map of one stored solution on the instance's real coordinates (km, benchmark / 10).
 * Zoom with the wheel or the buttons, drag to pan; both maps of a side-by-side view get the same `box`, so the scale is equal.
 */
export function RouteMap({ geo, sol, color, height = 470, layers = ALL_LAYERS, focus, onPick, positions, box, label, pickId }:
  { geo: Geo; sol: Sol; color: string; height?: number; layers?: Layers; focus?: string | null; onPick?: (p: Pick) => void;
    positions?: Pos[]; box?: [number, number, number, number]; label?: string; pickId?: string | null }) {
  const H = height;
  const [x0, y0, x1, y1] = box ?? bounds(geo);
  const pad = 28;
  const s = Math.min((W - 2 * pad) / (x1 - x0 || 1), (H - 2 * pad) / (y1 - y0 || 1));
  const ox = (W - (x1 - x0) * s) / 2, oy = (H - (y1 - y0) * s) / 2;
  const P = (p: number[]) => [ox + (p[0] - x0) * s, H - oy - (p[1] - y0) * s];
  const [view, setView] = useState({ k: 1, tx: 0, ty: 0 });
  const drag = useRef<{ x: number; y: number; tx: number; ty: number } | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const toLocal = (e: React.MouseEvent | React.WheelEvent) => {
    const r = svgRef.current!.getBoundingClientRect();
    return [((e.clientX - r.left) / r.width) * W, ((e.clientY - r.top) / r.height) * H];
  };
  const zoom = (f: number, cx = W / 2, cy = H / 2) => setView((v) => {
    const k = Math.min(12, Math.max(1, v.k * f));
    const g = k / v.k;
    return { k, tx: cx - g * (cx - v.tx), ty: cy - g * (cy - v.ty) };
  });
  const sw = 1 / Math.sqrt(view.k); // keep strokes and marks readable when zoomed
  const sat = (i: number) => P(geo.satellites[i - 1]);
  const cus = (i: number) => P(geo.customers.xy[i - 1]);
  const dep = (i: number) => P(geo.depots[i - 1]);
  const visited = useMemo(() => new Set(sol.drones.flatMap((d) => d.customers)), [sol]);
  const focusD = focus ? sol.drones.find((d) => d.id === focus) : undefined;
  const focusCust = new Set(focusD?.customers ?? []);
  const pick = (p: Pick) => (e: React.MouseEvent) => { e.stopPropagation(); onPick?.(p); };
  const arrowId = `arr-${label ?? "m"}-${color.slice(1)}`;
  return (
    <div className="relative">
      <svg ref={svgRef} viewBox={`0 0 ${W} ${H}`} className="w-full max-h-[64vh] border border-line bg-white select-none touch-none" role="img"
        aria-label={`Route map of ${sol.id}`} style={{ cursor: drag.current ? "grabbing" : "grab" }}
        onWheel={(e) => { const [x, y] = toLocal(e); zoom(e.deltaY < 0 ? 1.2 : 1 / 1.2, x, y); }}
        onMouseDown={(e) => { drag.current = { x: e.clientX, y: e.clientY, tx: view.tx, ty: view.ty }; }}
        onMouseMove={(e) => {
          const d = drag.current; if (!d) return;
          const r = svgRef.current!.getBoundingClientRect();
          setView((v) => ({ ...v, tx: d.tx + ((e.clientX - d.x) / r.width) * W, ty: d.ty + ((e.clientY - d.y) / r.height) * H }));
        }}
        onMouseUp={() => { drag.current = null; }} onMouseLeave={() => { drag.current = null; }}>
        <defs>
          <marker id={arrowId} viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
            <path d="M0,0 L8,4 L0,8 Z" fill={color} />
          </marker>
          <marker id={`${arrowId}-t`} viewBox="0 0 8 8" refX="7" refY="4" markerWidth="4" markerHeight="4" orient="auto-start-reverse">
            <path d="M0,0 L8,4 L0,8 Z" fill="#303634" />
          </marker>
        </defs>
        <g transform={`translate(${view.tx} ${view.ty}) scale(${view.k})`}>
          {layers.truck && sol.trucks.map((t) => {
            const seq = [dep(t.depot), ...t.satellites.map(sat), dep(t.depot)];
            const on = pickId === t.id;
            return <g key={t.id} onClick={pick({ kind: "truck", id: t.id })} style={{ cursor: "pointer" }}>
              {seq.slice(0, -1).map((p, i) => <line key={i} x1={p[0]} y1={p[1]} x2={seq[i + 1][0]} y2={seq[i + 1][1]}
                stroke="#303634" strokeWidth={(on ? 4.5 : 3) * sw} opacity={focusD ? 0.35 : 0.9}
                strokeDasharray={i === seq.length - 2 ? `${6 * sw} ${4 * sw}` : undefined} markerEnd={`url(#${arrowId}-t)`} />)}
            </g>;
          })}
          {layers.drones && sol.drones.map((d) => {
            const seq = [sat(d.start), ...d.customers.map(cus), sat(d.end)];
            const on = focus === d.id || pickId === d.id, dim = !!focus && focus !== d.id;
            return (
              <g key={d.id} onClick={pick({ kind: "drone", id: d.id })} style={{ cursor: "pointer" }} opacity={dim ? 0.12 : 1}>
                <polyline points={seq.map((p) => p.join(",")).join(" ")} fill="none" stroke="transparent" strokeWidth={10 * sw} />
                {seq.slice(0, -1).map((p, i) => <line key={i} x1={p[0]} y1={p[1]} x2={seq[i + 1][0]} y2={seq[i + 1][1]} stroke={color}
                  strokeWidth={(on ? 3 : 1.7) * sw} strokeDasharray={i === seq.length - 2 && d.start !== d.end ? `${5 * sw} ${3 * sw}` : undefined}
                  markerEnd={`url(#${arrowId})`} />)}
                {layers.labels && on && d.customers.map((c, i) => {
                  const [x, y] = cus(c);
                  return <text key={c} x={x - 9 * sw} y={y + 14 * sw} fontSize={10.5 * sw} fill="#303634" fontWeight={600}>{i + 1}</text>;
                })}
              </g>
            );
          })}
          {layers.customers && geo.customers.xy.map((p, i) => {
            const [x, y] = P(p);
            const id = `C${i + 1}`, isD = geo.customers.type[i] === "D";
            const ring = pickId === id ? "#2C5470" : focusCust.has(i + 1) ? color : undefined;
            return <g key={i} onClick={pick({ kind: "customer", id })} style={{ cursor: "pointer" }} opacity={visited.has(i + 1) ? 1 : 0.35}>
              <CustomerMark x={x} y={y} delivery={isD} r={4.6 * sw} ring={ring}><title>{`${id} ${isD ? "delivery" : "pickup"} ${geo.customers.demand_kg[i]} kg`}</title></CustomerMark>
              {layers.labels && <text x={x + 6 * sw} y={y - 6 * sw} fontSize={10 * sw} fill="#474e4a">{id}</text>}
            </g>;
          })}
          {geo.satellites.map((p, i) => {
            const [x, y] = P(p), r = 7 * sw, id = `S${i + 1}`;
            return <g key={i} onClick={pick({ kind: "satellite", id })} style={{ cursor: "pointer" }}>
              <rect x={x - r} y={y - r} width={2 * r} height={2 * r} transform={`rotate(45 ${x} ${y})`} fill={SAT_FILL}
                stroke={pickId === id ? "#222725" : SAT_STROKE} strokeWidth={(pickId === id ? 3 : 1.8) * sw} />
              {layers.satLabels && <text x={x + 10 * sw} y={y - 9 * sw} fontSize={12 * sw} fontWeight={600} fill={SAT_STROKE}>{id}</text>}
            </g>;
          })}
          {geo.depots.map((p, i) => {
            const [x, y] = P(p), r = 7 * sw;
            return <g key={i} onClick={pick({ kind: "depot", id: `P${i + 1}` })} style={{ cursor: "pointer" }}>
              <rect x={x - r} y={y - r} width={2 * r} height={2 * r} fill="#303634" />
              {layers.satLabels && <text x={x + 10 * sw} y={y - 9 * sw} fontSize={12 * sw} fontWeight={600} fill="#303634">{`Depot ${i + 1}`}</text>}
            </g>;
          })}
          {positions?.map((v) => {
            const [x, y] = P([v.x, v.y]);
            if (focus && !v.truck && v.id !== focus) return null;
            return v.truck
              ? <g key={v.id}><rect x={x - 8 * sw} y={y - 5.5 * sw} width={16 * sw} height={11 * sw} fill="#F2B8C6" stroke="#303634" strokeWidth={1.6 * sw} />
                  <text x={x + 10 * sw} y={y + 4 * sw} fontSize={11 * sw} fontWeight={700} fill="#303634">{v.id}</text></g>
              : <g key={v.id} opacity={v.state === "done" ? 0.45 : 1}>
                  <circle cx={x} cy={y} r={6.5 * sw} fill="#ffffff" stroke={color} strokeWidth={2.6 * sw} strokeDasharray={v.derived ? `${2 * sw} ${1.5 * sw}` : undefined} />
                  <circle cx={x} cy={y} r={2.4 * sw} fill={color} />
                  {(layers.labels || focus) && <text x={x + 8 * sw} y={y - 7 * sw} fontSize={10.5 * sw} fontWeight={600} fill="#222725">{v.id}</text>}
                </g>;
          })}
        </g>
      </svg>
      <div className="absolute bottom-1.5 right-1.5 flex gap-1 text-[12px]">
        <button className="btn-mini" onClick={() => zoom(1.4)} aria-label="Zoom in">+</button>
        <button className="btn-mini" onClick={() => zoom(1 / 1.4)} aria-label="Zoom out">−</button>
        <button className="btn-mini" onClick={() => setView({ k: 1, tx: 0, ty: 0 })}>Reset</button>
      </div>
      {label && <div className="absolute top-1.5 left-2 text-[12px] font-semibold" style={{ color: color }}>{label}</div>}
    </div>
  );
}

export function RouteLegend({ color }: { color: string }) {
  return (
    <div className="flex flex-wrap gap-x-4 gap-y-1 text-[12px] text-ink-2">
      <span className="inline-flex items-center gap-1"><svg width="14" height="14"><rect x="3" y="3" width="8" height="8" fill="#303634" /></svg>depot</span>
      <span className="inline-flex items-center gap-1"><svg width="14" height="14"><rect x="3" y="3" width="8" height="8" transform="rotate(45 7 7)" fill={SAT_FILL} stroke={SAT_STROKE} strokeWidth="1.5" /></svg>satellite</span>
      <span className="inline-flex items-center gap-1"><svg width="12" height="12"><circle cx="6" cy="6" r="4.5" fill="#303634" /></svg>delivery customer</span>
      <span className="inline-flex items-center gap-1"><svg width="12" height="12"><path d="M6,1 L11,10 L1,10 Z" fill="#fff" stroke="#8e4a66" strokeWidth="1.6" /></svg>pickup customer</span>
      <span className="inline-flex items-center gap-1"><svg width="26" height="8"><line x1="0" y1="4" x2="26" y2="4" stroke="#303634" strokeWidth="3" /></svg>truck trip</span>
      <span className="inline-flex items-center gap-1"><svg width="26" height="8"><line x1="0" y1="4" x2="26" y2="4" stroke={color} strokeWidth="2" /></svg>drone sortie</span>
      <span className="inline-flex items-center gap-1"><svg width="26" height="8"><line x1="0" y1="4" x2="26" y2="4" stroke={color} strokeWidth="2" strokeDasharray="5 3" /></svg>return to another satellite</span>
      <span className="inline-flex items-center gap-1"><svg width="14" height="14"><rect x="1" y="3" width="12" height="8" fill="#F2B8C6" stroke="#303634" strokeWidth="1.4" /></svg>truck (replay)</span>
      <span className="inline-flex items-center gap-1"><svg width="14" height="14"><circle cx="7" cy="7" r="5" fill="#fff" stroke={color} strokeWidth="2" /></svg>drone (replay)</span>
    </div>
  );
}
