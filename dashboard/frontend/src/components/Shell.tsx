import { ReactNode, useEffect, useState } from "react";
import { BUILT_STAGE, FOOTER_NAV, NAV, NavItem } from "../lib/nav";
import { go } from "../lib/router";
import { useApi } from "../lib/api";

type Meta = { title: string; subtitle: string; branch: string; refs: Record<string, string | null>; project: { code: string; team: string } };

function NavLink({ item, active, collapsed }: { item: NavItem; active: boolean; collapsed: boolean }) {
  const planned = item.stage > BUILT_STAGE;
  return (
    <button onClick={() => go(item.id)} title={planned ? `${item.label} — planned for UI-${item.stage}` : item.label}
      aria-current={active ? "page" : undefined}
      className={`w-full text-left flex items-center justify-between gap-2 px-4 py-[5px] text-[13px] cursor-pointer border-l-[3px] ${
        active ? "border-graphite bg-sage text-white font-semibold" : "border-transparent hover:bg-nav-2"} ${active ? "" : planned ? "text-ink-3" : "text-ink"}`}>
      <span className="truncate">{collapsed ? item.label.split(" ").map((w) => w[0]).join("") : item.label}</span>
      {!collapsed && planned && <span className={`text-[10px] ${active ? "text-white" : "text-ink-3"}`}>UI-{item.stage}</span>}
    </button>
  );
}

export function Shell({ page, children }: { page: string; children: ReactNode }) {
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem("nav-collapsed") === "1");
  const [full, setFull] = useState(false);
  const meta = useApi<Meta>("/api/meta");
  useEffect(() => { localStorage.setItem("nav-collapsed", collapsed ? "1" : "0"); }, [collapsed]);
  useEffect(() => {
    const on = () => setFull(!!document.fullscreenElement);
    document.addEventListener("fullscreenchange", on);
    return () => document.removeEventListener("fullscreenchange", on);
  }, []);
  const m = meta.data;
  const head = m?.refs?.HEAD?.slice(0, 7);
  return (
    <div className="h-full flex flex-col">
      <header className="h-10 shrink-0 bg-graphite text-paper flex items-center gap-4 px-3 text-[13px]">
        <button onClick={() => setCollapsed(!collapsed)} aria-label="Toggle navigation" className="w-7 h-7 cursor-pointer text-[15px] text-[#d9d8cf] hover:text-white">☰</button>
        <button onClick={() => go("overview")} className="flex items-baseline gap-3 cursor-pointer">
          <span className="font-semibold tracking-wide text-[14px]">2E-VRPLDTW</span>
          <span className="text-[#c9cbc4]">Vehicle–Drone Routing Optimization</span>
        </button>
        <div className="flex-1" />
        <span className="text-[#aeb3ad] text-[12px] hidden md:inline">main study θ = 5 · protocol B</span>
        <span className="text-[#aeb3ad] text-[12px] mono hidden lg:inline" title="dashboard branch @ commit">{m ? `${m.branch} @ ${head}` : ""}</span>
        <span className="text-[#8f958f] text-[12px] hidden lg:inline">{m ? `${m.project.code} · ${m.project.team}` : ""}</span>
        <button onClick={() => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen())}
          className="text-[12px] text-[#d9d8cf] hover:text-white cursor-pointer border border-graphite-2 px-2 py-0.5">{full ? "Exit full screen" : "Full screen"}</button>
      </header>
      <div className="flex-1 flex min-h-0">
        <aside className={`${collapsed ? "w-14" : "w-60"} shrink-0 bg-nav border-r border-nav-2 flex flex-col overflow-y-auto transition-[width] duration-100`}>
          <nav className="flex-1 py-2" aria-label="Main">
            {NAV.map((g) => (
              <div key={g.label} className="mb-2">
                {!collapsed && <div className="px-4 pt-2 pb-1 text-[10.5px] tracking-[0.08em] uppercase text-sage-dark font-bold">{g.label}</div>}
                {collapsed && <div className="mx-3 my-1.5 border-t border-line" />}
                {g.items.map((it) => <NavLink key={it.id} item={it} active={page === it.id} collapsed={collapsed} />)}
              </div>
            ))}
          </nav>
          <div className="border-t border-line py-2"><NavLink item={FOOTER_NAV} active={page === FOOTER_NAV.id} collapsed={collapsed} /></div>
        </aside>
        <main className="flex-1 min-w-0 overflow-y-auto" id="main">
          <div className="px-7 py-5 max-w-[1500px]">{children}</div>
        </main>
      </div>
    </div>
  );
}
