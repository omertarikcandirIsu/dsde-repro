import { useState } from "react";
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
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full border border-line bg-panel" role="img" aria-label={`Route map of ${sol.id}`}>
        {sol.trucks.map((t) => {
          const seq = [dep(t.depot), ...t.satellites.map(sat), dep(t.depot)];
          return <polyline key={t.id} points={seq.map((p) => p.join(",")).join(" ")} fill="none" stroke="#303634" strokeWidth={2.6} />;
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
          return <circle key={i} cx={x} cy={y} r={4.2} fill={isD ? "#303634" : "#fbfaf6"} stroke="#303634" strokeWidth={1.3}>
            <title>{`C${i + 1} ${isD ? "delivery" : "pickup"} ${inst.customers.demand_kg[i]} kg, window [${inst.customers.e_min[i]}, ${inst.customers.l_min[i]}] min`}</title></circle>;
        })}
        {inst.satellites.map((p, i) => {
          const [x, y] = P(p);
          return <g key={i}><rect x={x - 6} y={y - 6} width={12} height={12} transform={`rotate(45 ${x} ${y})`} fill="#fbfaf6" stroke="#303634" strokeWidth={1.6} />
            <text x={x + 9} y={y - 8} fontSize={11} fill="#303634">S{i + 1}</text></g>;
        })}
        {inst.depots.map((p, i) => {
          const [x, y] = P(p);
          return <g key={i}><rect x={x - 6} y={y - 6} width={12} height={12} fill="#303634" />
            <text x={x + 9} y={y - 8} fontSize={11} fill="#303634">P{i + 1}</text></g>;
        })}
      </svg>
      <div className="text-[12.5px]">
        <div className="flex flex-wrap gap-x-4 gap-y-1 text-ink-2 mb-2">
          <span>■ depot</span><span>◇ satellite</span><span>● delivery customer</span><span>○ pickup customer</span>
          <span>━ truck trip</span><span style={{ color }}>── drone sortie</span><span style={{ color }}>- - sortie recovered at another satellite</span>
        </div>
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

/** Conceptual schematic of the two-echelon system (not a solution). */
export function SystemSchematic() {
  return (
    <svg viewBox="0 0 640 200" className="w-full max-w-[680px]" role="img" aria-label="Two-echelon truck–satellite–drone schematic">
      <defs><marker id="sa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0L10,5L0,10z" fill="#303634" /></marker></defs>
      <text x="10" y="16" fontSize="11" fill="#7c827e">FIRST ECHELON — trucks</text>
      <text x="300" y="16" fontSize="11" fill="#7c827e">SECOND ECHELON — drones</text>
      <line x1="285" y1="8" x2="285" y2="195" stroke="#d9d8cf" />
      <rect x="22" y="88" width="22" height="22" fill="#303634" /><text x="12" y="128" fontSize="11">Depot</text>
      <path d="M44,96 L150,52" stroke="#303634" strokeWidth="2.4" markerEnd="url(#sa)" />
      <path d="M150,62 L178,140" stroke="#303634" strokeWidth="2.4" markerEnd="url(#sa)" />
      <path d="M168,150 L46,104" stroke="#303634" strokeWidth="2.4" markerEnd="url(#sa)" />
      <text x="62" y="62" fontSize="10.5" fill="#545b57">delivery parcels</text>
      {[[160, 52, "S1"], [186, 146, "S2"], [250, 96, "S3"]].map(([x, y, l]) => (
        <g key={String(l)}><rect x={Number(x) - 8} y={Number(y) - 8} width="16" height="16" transform={`rotate(45 ${x} ${y})`} fill="#fbfaf6" stroke="#303634" strokeWidth="1.6" />
          <text x={Number(x) + 12} y={Number(y) + 4} fontSize="11">{l}</text></g>
      ))}
      <path d="M168,52 L330,40 L390,70 L440,48 L520,60" fill="none" stroke="#6d7470" strokeWidth="1.6" />
      <path d="M520,60 C470,10 300,10 170,46" fill="none" stroke="#6d7470" strokeWidth="1.6" strokeDasharray="4 3" />
      <path d="M194,146 L330,160 L420,130 L470,170 L258,104" fill="none" stroke="#6d7470" strokeWidth="1.6" strokeDasharray="5 3" />
      {[[330, 40, 1], [390, 70, 0], [440, 48, 1], [520, 60, 0], [330, 160, 1], [420, 130, 0], [470, 170, 1]].map(([x, y, d], i) => (
        <circle key={i} cx={x} cy={y} r="5" fill={d ? "#303634" : "#fbfaf6"} stroke="#303634" strokeWidth="1.3" />
      ))}
      <text x="540" y="64" fontSize="10.5" fill="#545b57">multi-customer</text>
      <text x="540" y="77" fontSize="10.5" fill="#545b57">sortie</text>
      <text x="636" y="190" textAnchor="end" fontSize="10.5" fill="#545b57">dashed: recovery at the nearest satellite of the last customer</text>
      <text x="300" y="118" fontSize="10.5" fill="#545b57">● delivery  ○ pickup</text>
    </svg>
  );
}
