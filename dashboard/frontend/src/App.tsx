import { lazy, Suspense, useEffect } from "react";
import { Shell } from "./components/Shell";
import { findItem } from "./lib/nav";
import { useRoute } from "./lib/router";
import { Planned } from "./pages/Planned";
import { Loading, PageHeader } from "./components/ui";
import { ErrorBoundary } from "./components/ErrorBoundary";

// Each page is its own chunk, so KaTeX, ECharts and page code load only when a page is opened.
const Overview = lazy(() => import("./pages/Overview").then((m) => ({ default: m.Overview })));
const Problem = lazy(() => import("./pages/Problem").then((m) => ({ default: m.Problem })));
const OriginalDSDE = lazy(() => import("./pages/OriginalDSDE").then((m) => ({ default: m.OriginalDSDE })));
const Proposed = lazy(() => import("./pages/Proposed").then((m) => ({ default: m.Proposed })));
const Design = lazy(() => import("./pages/Design").then((m) => ({ default: m.Design })));
const Ablation = lazy(() => import("./pages/Ablation").then((m) => ({ default: m.Ablation })));
const Performance = lazy(() => import("./pages/Performance").then((m) => ({ default: m.Performance })));
const Statistics = lazy(() => import("./pages/Statistics").then((m) => ({ default: m.Statistics })));
const Simulation = lazy(() => import("./pages/Simulation").then((m) => ({ default: m.Simulation })));
const Validation = lazy(() => import("./pages/Validation").then((m) => ({ default: m.Validation })));
const Results = lazy(() => import("./pages/Results").then((m) => ({ default: m.Results })));
const Conclusion = lazy(() => import("./pages/Conclusion").then((m) => ({ default: m.Conclusion })));
const References = lazy(() => import("./pages/References").then((m) => ({ default: m.References })));

export default function App() {
  const r = useRoute();
  const item = findItem(r.page);
  useEffect(() => { document.getElementById("main")?.scrollTo(0, 0); }, [r.page, r.tab]);
  let body;
  switch (r.page) {
    case "overview": body = <Overview />; break;
    case "problem": body = <Problem tab={r.tab} />; break;
    case "dsde": body = <OriginalDSDE tab={r.tab} />; break;
    case "proposed": body = <Proposed tab={r.tab} sub={r.sub} />; break;
    case "design": body = <Design tab={r.tab} />; break;
    case "ablation": body = <Ablation tab={r.tab} />; break;
    case "performance": body = <Performance tab={r.tab} sub={r.sub} />; break;
    case "statistics": body = <Statistics tab={r.tab} />; break;
    case "simulation": body = <Simulation tab={r.tab} sub={r.sub} />; break;
    case "validation": body = <Validation tab={r.tab} />; break;
    case "results": body = <Results tab={r.tab} />; break;
    case "conclusion": body = <Conclusion />; break;
    case "references": body = <References tab={r.tab} />; break;
    default: body = item ? <Planned item={item} /> : <PageHeader title="Page not found" />;
  }
  return <Shell page={r.page}><ErrorBoundary resetKey={`${r.page}/${r.tab ?? ""}`}><Suspense fallback={<Loading what="page" />}>{body}</Suspense></ErrorBoundary></Shell>;
}
