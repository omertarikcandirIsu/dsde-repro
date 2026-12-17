import { useEffect, useRef } from "react";
import * as echarts from "echarts/core";
import { BarChart, LineChart, ScatterChart } from "echarts/charts";
import { GridComponent, LegendComponent, TooltipComponent, MarkLineComponent } from "echarts/components";
import { SVGRenderer } from "echarts/renderers";

echarts.use([BarChart, LineChart, ScatterChart, GridComponent, LegendComponent, TooltipComponent, MarkLineComponent, SVGRenderer]);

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
