/**
 * Replay helpers for the D7 simulation data. Nothing here optimises or re-evaluates a route:
 * positions between two recorded events are a linear interpolation for display (labelled Derived in the UI),
 * payloads come from the stored leg loads, truck loads from the stored drops.
 */
import type { Row } from "./api";

export const KINDS = ["truck_depart_depot", "truck_arrive_satellite", "satellite_ready", "truck_return_depot", "drone_loaded",
  "drone_depart", "arrive_delivery", "leave_delivery", "arrive_pickup", "leave_pickup", "drone_arrive_recovery"] as const;
export const KIND_LABEL: Record<string, string> = {
  truck_depart_depot: "Truck leaves the depot", truck_arrive_satellite: "Truck arrives at satellite",
  satellite_ready: "Satellite ready (parcels unloaded)", truck_return_depot: "Truck back at the depot",
  drone_loaded: "Drone loaded", drone_depart: "Drone take-off", arrive_delivery: "Arrives at delivery customer",
  leave_delivery: "Leaves delivery customer (parcel dropped)", arrive_pickup: "Arrives at pickup customer",
  leave_pickup: "Leaves pickup customer (parcel collected)", drone_arrive_recovery: "Drone lands at recovery satellite",
};

export type Geo = {
  depots: number[][]; satellites: number[][]; satellite_service_min: number[];
  customers: { xy: number[][]; type: string[]; demand_kg: number[]; e_min: number[]; l_min: number[]; service_min: number[] };
  fleet: { K1_truck_kg: number; K2_drone_kg: number }; family: string; customers_n: number;
};
export type Truck = { id: string; depot: number; satellites: number[]; drops_kg: number[] };
export type Drone = Row & { id: string; start: number; customers: number[]; end: number; leg_load_kg: number[] };
export type Sol = Row & { id: string; trucks: Truck[]; drones: Drone[];
  events?: { t: number[]; vehicle: string[]; kind: number[]; node: string[]; derived: number[] } };
export type Ev = { i: number; t: number; vehicle: string; kind: string; node: string; derived: boolean };

export function nodeXY(geo: Geo, node: string): [number, number] {
  const n = Number(node.slice(1)) - 1;
  const p = node[0] === "D" ? geo.depots[n] : node[0] === "S" ? geo.satellites[n] : geo.customers.xy[n];
  return [p[0], p[1]];
}

export function events(sol: Sol): Ev[] {
  const e = sol.events;
  if (!e) return [];
  const out = e.t.map((t, i) => ({ i, t, vehicle: e.vehicle[i], kind: KINDS[e.kind[i]], node: e.node[i], derived: e.derived[i] === 1 }));
  const vord = (v: string) => (v[0] === "T" ? 0 : 1) * 1000 + Number(v.slice(1));
  return out.sort((a, b) => a.t - b.t || vord(a.vehicle) - vord(b.vehicle) || a.i - b.i);
}

export function byVehicle(evs: Ev[]): Record<string, Ev[]> {
  const m: Record<string, Ev[]> = {};
  for (const e of evs) (m[e.vehicle] ??= []).push(e);
  return m;
}

export type Pos = { id: string; x: number; y: number; truck: boolean; state: "moving" | "at node" | "done"; derived: boolean;
  load: number | null; from?: string; to?: string };

/** Display position of every vehicle at time t (minutes from the truck's depot departure). */
export function positionsAt(geo: Geo, sol: Sol, lanes: Record<string, Ev[]>, t: number): Pos[] {
  const out: Pos[] = [];
  for (const [id, ev] of Object.entries(lanes)) {
    const truck = id[0] === "T";
    if (!ev.length || t < ev[0].t) continue; // a drone is not shown before it is loaded
    let k = 0;
    while (k + 1 < ev.length && ev[k + 1].t <= t) k++;
    const a = ev[k], b = ev[k + 1];
    const load = truck ? truckLoadAt(sol, ev, t) : droneLoadAt(sol, id, ev, t);
    if (!b) {
      const [x, y] = nodeXY(geo, a.node);
      out.push({ id, x, y, truck, state: "done", derived: a.derived, load, from: a.node });
      continue;
    }
    const [x1, y1] = nodeXY(geo, a.node), [x2, y2] = nodeXY(geo, b.node);
    if (a.node === b.node || b.t === a.t) out.push({ id, x: x1, y: y1, truck, state: "at node", derived: false, load, from: a.node });
    else {
      const f = (t - a.t) / (b.t - a.t);
      out.push({ id, x: x1 + f * (x2 - x1), y: y1 + f * (y2 - y1), truck, state: "moving", derived: b.derived, load, from: a.node, to: b.node });
    }
  }
  return out;
}

/** Drone payload: leg_load_kg[j] after the j-th leave event (schema), leg_load_kg[0] once loaded; null after landing. */
export function droneLoadAt(sol: Sol, id: string, ev: Ev[], t: number): number | null {
  const d = sol.drones.find((x) => x.id === id);
  if (!d) return null;
  let j = 0, landed = false;
  for (const e of ev) {
    if (e.t > t) break;
    if (e.kind === "leave_delivery" || e.kind === "leave_pickup") j++;
    if (e.kind === "drone_arrive_recovery") landed = true;
  }
  return landed ? null : d.leg_load_kg[Math.min(j, d.leg_load_kg.length - 1)];
}

/** Truck payload: all delivery parcels at the depot, minus the recorded drop at each satellite reached. */
export function truckLoadAt(sol: Sol, ev: Ev[], t: number): number | null {
  const tr = sol.trucks.find((x) => x.id === ev[0].vehicle);
  if (!tr) return null;
  let load = tr.drops_kg.reduce((a, b) => a + b, 0), k = 0;
  for (const e of ev) {
    if (e.t > t) break;
    if (e.kind === "satellite_ready") { load -= tr.drops_kg[k] ?? 0; k++; }
  }
  return Math.max(0, +load.toFixed(6));
}

export function bounds(geo: Geo): [number, number, number, number] {
  const pts = [...geo.depots, ...geo.satellites, ...geo.customers.xy];
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}

export const encodeId = (id: string) => encodeURIComponent(id);
export const decodeId = (s?: string) => (s ? decodeURIComponent(s) : undefined);
