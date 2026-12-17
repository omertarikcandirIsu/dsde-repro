import React, { useState } from "react";
import { fmt } from "../lib/format";

export type Drone = { id: string; start: number; customers: number[]; end: number; leg_load_kg: number[]; max_load_kg: number;
  energy_Wh_msecond: number; battery_left_ratio_msecond: number; initial_load_kg: number; pickup_recovered_kg: number };
export type Truck = { id: string; depot: number; satellites: number[]; drops_kg: number[] };
export type Sol = { id: string; instance: string; seed: number; method: string; origin: string; status: string; f1: number; f2: number;
  cv: number; c: number[]; route2: number[]; end_sat: number[]; trucks: Truck[]; drones: Drone[]; metrics: Record<string, number> };
export type Inst = { depots: number[][]; satellites: number[][]; customers: { xy: number[][]; type: string[]; demand_kg: number[]; e_min: number[]; l_min: number[] } };

/** Route map of one stored solution (D7 simulation data): truck trips, drone sorties, customers by type. */
export function SolutionMap({ sol, inst, color, height = 430 }: { sol: Sol; inst: Inst; color: string; height?: number }) {
  const [hover, setHover] = useState<string | null>(null);
  const pts = [...inst.depots, ...inst.satellites, ...inst.customers.xy];
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const pad = 26, W = 560, H = height;
  const s = Math.min((W - 2 * pad) / (x1 - x0 || 1), (H - 2 * pad) / (y1 - y0 || 1));
  const P = (p: number[]) => [pad + (p[0] - x0) * s, H - pad - (p[1] - y0) * s];
  const dep = (i: number) => P(inst.depots[i - 1]);
  const sat = (i: number) => P(inst.satellites[i - 1]);
  const cus = (i: number) => P(inst.customers.xy[i - 1]);
  const active = sol.drones.find((d) => d.id === hover);
  return (
    <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,560px)_1fr] gap-5">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full border border-line bg-white" role="img" aria-label={`Route map of ${sol.id}`}>
        {sol.trucks.map((t) => {
          const seq = [dep(t.depot), ...t.satellites.map(sat), dep(t.depot)];
          return <polyline key={t.id} points={seq.map((p) => p.join(",")).join(" ")} fill="none" stroke="#303634" strokeWidth={3} strokeLinejoin="round" />;
        })}
        {sol.drones.map((d) => {
          const seq = [sat(d.start), ...d.customers.map(cus), sat(d.end)];
          const on = hover === d.id, dim = hover && !on;
          return (
            <polyline key={d.id} points={seq.map((p) => p.join(",")).join(" ")} fill="none" stroke={color}
              strokeWidth={on ? 3 : 1.6} opacity={dim ? 0.2 : 0.95} strokeDasharray={d.start !== d.end ? "5 3" : undefined}
              onMouseEnter={() => setHover(d.id)} onMouseLeave={() => setHover(null)} style={{ cursor: "pointer" }} />
          );
        })}
        {inst.customers.xy.map((p, i) => {
          const [x, y] = P(p);
          const isD = inst.customers.type[i] === "D";
          const t = <title>{`C${i + 1} ${isD ? "delivery" : "pickup"} ${inst.customers.demand_kg[i]} kg, window [${inst.customers.e_min[i]}, ${inst.customers.l_min[i]}] min`}</title>;
          return <CustomerMark key={i} x={x} y={y} delivery={isD}>{t}</CustomerMark>;
        })}
        {inst.satellites.map((p, i) => {
          const [x, y] = P(p);
          return <g key={i}><rect x={x - 7} y={y - 7} width={14} height={14} transform={`rotate(45 ${x} ${y})`} fill={SAT_FILL} stroke={SAT_STROKE} strokeWidth={1.8} />
            <text x={x + 10} y={y - 9} fontSize={12} fontWeight={600} fill={SAT_STROKE}>S{i + 1}</text></g>;
        })}
        {inst.depots.map((p, i) => {
          const [x, y] = P(p);
          return <g key={i}><rect x={x - 7} y={y - 7} width={14} height={14} fill="#303634" />
            <text x={x + 10} y={y - 9} fontSize={12} fontWeight={600} fill="#303634">P{i + 1}</text></g>;
        })}
      </svg>
      <div className="text-[12.5px]">
        <MapLegend color={color} />
        <table className="sci text-[12px]">
          <thead><tr><th>Sortie</th><th>Launch → recovery</th><th>Customers (visit order)</th><th className="num">Max load kg</th><th className="num">Energy Wh</th><th className="num">Battery left</th></tr></thead>
          <tbody>
            {sol.drones.map((d) => (
              <tr key={d.id} onMouseEnter={() => setHover(d.id)} onMouseLeave={() => setHover(null)} className={hover === d.id ? "bg-nav" : ""}>
                <td>{d.id}</td><td>S{d.start} → S{d.end}</td>
                <td className="mono">{d.customers.map((c) => `${inst.customers.type[c - 1]}${c}`).join(" ")}</td>
                <td className="num">{fmt(d.max_load_kg, 1)}</td><td className="num">{fmt(d.energy_Wh_msecond, 1)}</td>
                <td className="num">{fmt(100 * d.battery_left_ratio_msecond, 1)} %</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mt-2 text-ink-2">
          Trucks: {sol.trucks.map((t) => `${t.id}: P${t.depot} → ${t.satellites.map((x) => "S" + x).join(" → ")} → P${t.depot} (drops ${t.drops_kg.join(" / ")} kg)`).join("; ")}
        </div>
        {active && <div className="mt-1 text-ink-3">Payload by leg ({active.id}): {active.leg_load_kg.join(" → ")} kg</div>}
      </div>
    </div>
  );
}

export const SAT_FILL = "#A8C7DB", SAT_STROKE = "#2C5470", DELIVERY = "#303634", PICKUP = "#8e4a66";

/** Delivery customer: filled circle; pickup customer: hollow triangle (shape and colour, never colour alone). */
export function CustomerMark({ x, y, delivery, r = 4.6, ring, children }:
  { x: number; y: number; delivery: boolean; r?: number; ring?: string; children?: React.ReactNode }) {
  return (
    <g>
      {ring && <circle cx={x} cy={y} r={r + 4} fill="none" stroke={ring} strokeWidth={2.2} />}
      {delivery
        ? <circle cx={x} cy={y} r={r} fill={DELIVERY} stroke="#ffffff" strokeWidth={1}>{children}</circle>
        : <path d={`M${x},${y - r - 1.2} L${x + r + 0.8},${y + r * 0.8} L${x - r - 0.8},${y + r * 0.8} Z`} fill="#ffffff" stroke={PICKUP} strokeWidth={1.8}>{children}</path>}
    </g>
  );
}

export function MapLegend({ color, extra }: { color: string; extra?: React.ReactNode }) {
  return (
    <div className="flex flex-wrap gap-x-4 gap-y-1 text-[12.5px] text-ink-2 mb-2 items-center">
      <span className="inline-flex items-center gap-1"><svg width="12" height="12"><rect x="1" y="1" width="10" height="10" fill="#303634" /></svg>depot</span>
      <span className="inline-flex items-center gap-1"><svg width="14" height="14"><rect x="3" y="3" width="8" height="8" transform="rotate(45 7 7)" fill={SAT_FILL} stroke={SAT_STROKE} strokeWidth="1.5" /></svg>satellite</span>
      <span className="inline-flex items-center gap-1"><svg width="12" height="12"><circle cx="6" cy="6" r="4.5" fill={DELIVERY} /></svg>delivery customer</span>
      <span className="inline-flex items-center gap-1"><svg width="13" height="12"><path d="M6.5,1 L12,11 L1,11 Z" fill="#fff" stroke={PICKUP} strokeWidth="1.6" /></svg>pickup customer</span>
      <span className="inline-flex items-center gap-1"><svg width="22" height="8"><line x1="1" y1="4" x2="21" y2="4" stroke="#303634" strokeWidth="3" /></svg>truck trip</span>
      <span className="inline-flex items-center gap-1"><svg width="22" height="8"><line x1="1" y1="4" x2="21" y2="4" stroke={color} strokeWidth="2" /></svg>drone sortie</span>
      <span className="inline-flex items-center gap-1"><svg width="22" height="8"><line x1="1" y1="4" x2="21" y2="4" stroke={color} strokeWidth="2" strokeDasharray="5 3" /></svg>recovered at another satellite</span>
      {extra}
    </div>
  );
}

/** Conceptual schematic of the two-echelon system (not a solution). */
export function SystemSchematic() {
  const drone = "#3D7660";
  return (
    <svg viewBox="0 0 640 214" className="w-full max-w-[700px] bg-white border border-line" role="img" aria-label="Two-echelon truck–satellite–drone schematic">
      <defs><marker id="sa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0L10,5L0,10z" fill="#303634" /></marker></defs>
      <rect x="0" y="0" width="282" height="22" fill="#e8e9e4" /><rect x="288" y="0" width="352" height="22" fill="#e4ede7" />
      <text x="10" y="15" fontSize="11.5" fontWeight="700" fill="#303634">FIRST ECHELON — trucks</text>
      <text x="298" y="15" fontSize="11.5" fontWeight="700" fill="#2d5a49">SECOND ECHELON — drones</text>
      <line x1="285" y1="22" x2="285" y2="200" stroke="#d6d6cc" />
      <rect x="22" y="92" width="22" height="22" fill="#303634" /><text x="12" y="132" fontSize="11.5" fontWeight="600">Depot</text>
      <path d="M44,100 L150,58" stroke="#303634" strokeWidth="3" markerEnd="url(#sa)" />
      <path d="M152,68 L180,144" stroke="#303634" strokeWidth="3" markerEnd="url(#sa)" />
      <path d="M170,154 L46,108" stroke="#303634" strokeWidth="3" markerEnd="url(#sa)" />
      <text x="36" y="72" fontSize="11" fill="#474e4a">truck trip</text>
      {[[160, 56, "S1"], [186, 150, "S2"], [250, 100, "S3"]].map(([x, y, l]) => (
        <g key={String(l)}><rect x={Number(x) - 9} y={Number(y) - 9} width="18" height="18" transform={`rotate(45 ${x} ${y})`} fill={SAT_FILL} stroke={SAT_STROKE} strokeWidth="1.8" />
          <text x={Number(x) + 13} y={Number(y) + 4} fontSize="11.5" fontWeight="600" fill={SAT_STROKE}>{l}</text></g>
      ))}
      <path d="M170,56 L330,44 L390,74 L440,52 L520,64" fill="none" stroke={drone} strokeWidth="2" />
      <path d="M520,64 C470,14 300,14 172,50" fill="none" stroke={drone} strokeWidth="2" strokeDasharray="4 3" />
      <path d="M196,150 L330,164 L420,134 L470,174 L260,108" fill="none" stroke={drone} strokeWidth="2" strokeDasharray="5 3" />
      {([[330, 44, 1], [390, 74, 0], [440, 52, 1], [520, 64, 0], [330, 164, 1], [420, 134, 0], [470, 174, 1]] as number[][]).map(([x, y, d], i) => (
        <CustomerMark key={i} x={x} y={y} delivery={!!d} r={5} />
      ))}
      <text x="540" y="68" fontSize="11" fill="#2d5a49">multi-customer</text>
      <text x="540" y="81" fontSize="11" fill="#2d5a49">drone sortie</text>
      <g transform="translate(298,205)" fontSize="11" fill="#474e4a">
        <circle cx="4" cy="-4" r="4.5" fill={DELIVERY} /><text x="12" y="0">delivery</text>
        <path d="M74,-9 L79,0 L69,0 Z" fill="#fff" stroke={PICKUP} strokeWidth="1.6" /><text x="84" y="0">pickup</text>
        <line x1="134" y1="-4" x2="154" y2="-4" stroke={drone} strokeWidth="2" strokeDasharray="4 3" /><text x="158" y="0">recovery at another satellite</text>
      </g>
    </svg>
  );
}
