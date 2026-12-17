import { useEffect, useRef } from "react";
import * as echarts from "echarts/core";
import { BarChart, LineChart, ScatterChart, CustomChart, HeatmapChart } from "echarts/charts";
import { GridComponent, LegendComponent, TooltipComponent, MarkLineComponent, MarkAreaComponent, VisualMapComponent } from "echarts/components";
import { SVGRenderer } from "echarts/renderers";

echarts.use([BarChart, LineChart, ScatterChart, CustomChart, HeatmapChart, GridComponent, LegendComponent, TooltipComponent, MarkLineComponent, MarkAreaComponent, VisualMapComponent, SVGRenderer]);

export const COLORS = { proposed: "#3D7660", original: "#BA6D8B", blue: "#A8C7DB", blueDark: "#2C5470", ink: "#222725", ink2: "#474e4a", grid: "#e2e1d9", graphite: "#303634" };

export const BASE = {
  textStyle: { fontFamily: "Inter, IBM Plex Sans, Segoe UI, system-ui, sans-serif", fontSize: 12, color: COLORS.ink2 },
  grid: { left: 52, right: 20, top: 28, bottom: 40, containLabel: false },
  tooltip: { trigger: "axis", backgroundColor: "#fbfaf6", borderColor: "#d9d8cf", textStyle: { color: COLORS.ink, fontSize: 12 } },
  animation: false,
};

export function axis(name: string, extra: object = {}) {
  return {
    name, nameLocation: "middle", nameGap: 28, nameTextStyle: { color: COLORS.ink2, fontSize: 12 },
    axisLine: { lineStyle: { color: "#9aa09c" } }, axisTick: { lineStyle: { color: "#9aa09c" } },
    splitLine: { lineStyle: { color: COLORS.grid } }, axisLabel: { color: COLORS.ink2 }, ...extra,
  };
}

/** ECharts wrapper (SVG renderer, resizes with its box). */
export function Chart({ option, height = 260, label }: { option: any; height?: number; label: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const inst = useRef<echarts.ECharts | null>(null);
  useEffect(() => {
    if (!ref.current) return;
    inst.current = echarts.init(ref.current, undefined, { renderer: "svg" });
    const ro = new ResizeObserver(() => inst.current?.resize());
    ro.observe(ref.current);
    return () => { ro.disconnect(); inst.current?.dispose(); };
  }, []);
  useEffect(() => { inst.current?.setOption({ ...BASE, ...option }, true); }, [option]);
  return <div ref={ref} role="img" aria-label={label} style={{ width: "100%", height }} />;
}

export type ForestRow = { label: string; est: number | null; lo: number | null; hi: number | null; sig?: boolean; tip?: string };

/** Forest plot: point estimate with interval per row, zero line; significant rows filled, others hollow. */
export function forestOption(rows: ForestRow[], xName: string, color = COLORS.proposed) {
  const labels = rows.map((r) => r.label);
  const ok = rows.map((r, i) => ({ r, i })).filter(({ r }) => r.est !== null && r.est !== undefined);
  return {
    grid: { left: 210, right: 24, top: 12, bottom: 44 },
    tooltip: { trigger: "item", formatter: (p: any) => rows[p.data?.[1] ?? p.dataIndex]?.tip ?? "" },
    xAxis: { ...axis(xName), type: "value", scale: true },
    yAxis: { type: "category", data: labels, inverse: true, axisLabel: { color: COLORS.ink, fontSize: 12, width: 196, overflow: "truncate" },
      axisTick: { show: false }, axisLine: { show: false } },
    series: [
      { type: "custom", silent: true, renderItem: (_: any, api: any) => {
          const lo = api.coord([api.value(0), api.value(2)]), hi = api.coord([api.value(1), api.value(2)]);
          return { type: "group", children: [
            { type: "line", shape: { x1: lo[0], y1: lo[1], x2: hi[0], y2: hi[1] }, style: { stroke: COLORS.ink2, lineWidth: 1.5 } },
            { type: "line", shape: { x1: lo[0], y1: lo[1] - 4, x2: lo[0], y2: lo[1] + 4 }, style: { stroke: COLORS.ink2, lineWidth: 1.5 } },
            { type: "line", shape: { x1: hi[0], y1: hi[1] - 4, x2: hi[0], y2: hi[1] + 4 }, style: { stroke: COLORS.ink2, lineWidth: 1.5 } }] };
        },
        data: ok.filter(({ r }) => r.lo !== null && r.hi !== null).map(({ r, i }) => [r.lo, r.hi, i]), encode: { x: [0, 1], y: 2 }, z: 1 },
      { type: "scatter", symbolSize: 11, z: 3,
        data: ok.map(({ r, i }) => ({ value: [r.est, i], itemStyle: { color: r.sig ? color : "#fbfaf6", borderColor: color, borderWidth: 2 } })),
        markLine: { silent: true, symbol: "none", data: [{ xAxis: 0 }], lineStyle: { color: COLORS.graphite, type: "dashed" }, label: { show: false } } },
    ],
  };
}
