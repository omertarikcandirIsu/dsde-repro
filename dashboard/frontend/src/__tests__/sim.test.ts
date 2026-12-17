import { describe, expect, it } from "vitest";
import { byVehicle, droneLoadAt, events, positionsAt, truckLoadAt, Geo, Sol, encodeId, decodeId } from "../lib/sim";

// Small hand-made solution in the D7 schema: depot P1, satellites S1/S2, customers C1 (delivery 2 kg) and C2 (pickup 1 kg).
const geo: Geo = {
  depots: [[0, 0]], satellites: [[10, 0], [20, 0]], satellite_service_min: [10, 10],
  customers: { xy: [[10, 5], [20, 5]], type: ["D", "P"], demand_kg: [2, 1], e_min: [0, 0], l_min: [100, 100], service_min: [5, 5] },
  fleet: { K1_truck_kg: 100, K2_drone_kg: 10 }, family: "Ca", customers_n: 2,
};
const sol = {
  id: "x", trucks: [{ id: "T1", depot: 1, satellites: [1], drops_kg: [2] }],
  drones: [{ id: "D1", start: 1, customers: [1, 2], end: 2, leg_load_kg: [2, 0, 1] }],
  events: {
    t: [0, 10, 20, 30, 20, 25, 30, 35, 40, 45, 50],
    vehicle: ["T1", "T1", "T1", "T1", "D1", "D1", "D1", "D1", "D1", "D1", "D1"],
    kind: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
    node: ["D1", "S1", "S1", "D1", "S1", "S1", "C1", "C1", "C2", "C2", "S2"],
    derived: [0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1],
  },
} as unknown as Sol;

describe("simulation replay helpers", () => {
  const evs = events(sol);
  const lanes = byVehicle(evs);
  it("orders events by time and keeps the derived flag", () => {
    expect(evs.map((e) => e.t)).toEqual([...evs.map((e) => e.t)].sort((a, b) => a - b));
    expect(evs.find((e) => e.kind === "truck_return_depot")?.derived).toBe(true);
    expect(evs.find((e) => e.kind === "drone_arrive_recovery")?.node).toBe("S2");
  });
  it("uses stored leg loads: delivery dropped, pickup collected, nothing after landing", () => {
    expect(droneLoadAt(sol, "D1", lanes.D1, 26)).toBe(2);
    expect(droneLoadAt(sol, "D1", lanes.D1, 36)).toBe(0);
    expect(droneLoadAt(sol, "D1", lanes.D1, 46)).toBe(1);
    expect(droneLoadAt(sol, "D1", lanes.D1, 51)).toBeNull();
  });
  it("truck load falls by the recorded drop at the satellite", () => {
    expect(truckLoadAt(sol, lanes.T1, 5)).toBe(2);
    expect(truckLoadAt(sol, lanes.T1, 21)).toBe(0);
  });
  it("interpolates positions between events and hides a drone before loading", () => {
    const p = positionsAt(geo, sol, lanes, 5);
    expect(p.find((v) => v.id === "T1")).toMatchObject({ x: 5, y: 0, state: "moving" });
    expect(p.find((v) => v.id === "D1")).toBeUndefined();
    const q = positionsAt(geo, sol, lanes, 47.5);
    expect(q.find((v) => v.id === "D1")).toMatchObject({ x: 20, y: 2.5, derived: true });
  });
  it("round-trips solution ids through the URL", () => {
    const id = "Ca1-2,3,30|s7|prop|pareto1";
    expect(decodeId(encodeId(id))).toBe(id);
    expect(encodeId(id)).not.toContain("/");
  });
});
