import { Row, Src, useApi } from "../lib/api";
import { go } from "../lib/router";
import { DataTable, ErrorBox, KV, Loading, Note, PageHeader, Section, SourceRef, Tabs, Tag } from "../components/ui";

const TABS = [{ id: "literature", label: "Literature & Code" }, { id: "data", label: "Data Sources & Artifacts" }, { id: "config", label: "Final Configuration" }];
type R = { paper: Row & { source: Src }; upstream: Row; platform: { citation: string; doi: string; source: Src }; literature: Row[]; recorded_names: Row[]; artifacts: Row[]; final_configuration: Row[]; sources: Src[] };

export function References({ tab }: { tab?: string }) {
  const active = TABS.some((t) => t.id === tab) ? tab! : "literature";
  const q = useApi<R>("/api/ui3/references");
  const meta = useApi<{ refs: Record<string, string | null> }>("/api/meta");
  return (
    <div>
      <PageHeader title="References & Data Sources" scope="bibliography checked against the paper and Crossref · D9 artifact index · final configuration" />
      <Tabs tabs={TABS} active={active} onChange={(id) => go("references", id)} />
      {q.loading && <Loading what="references" />}
      {q.error && <ErrorBox error={q.error} />}
      {q.data && active === "literature" && (
        <div>
          <Section title="Primary source">
            <div className="text-[14px] leading-relaxed">
              {q.data.paper.authors} ({q.data.paper.year}). {q.data.paper.title}. <i>{q.data.paper.journal}</i>, {q.data.paper.volume}, {q.data.paper.article}.{" "}
              <a href={`https://doi.org/${q.data.paper.doi}`} target="_blank" rel="noreferrer">doi:{q.data.paper.doi}</a>
            </div>
            <div className="mt-1"><SourceRef s={q.data.paper.source} /></div>
          </Section>
          <Section title="Source code">
            <KV items={[["Authors' MATLAB source (paper, Data availability)", <a key="g" href={q.data.upstream.url} target="_blank" rel="noreferrer">{q.data.upstream.url}</a>],
              ["Local copy used in this study", <code key="u">{q.data.upstream.path}</code>], ["Note", q.data.upstream.note]]} />
            <div className="mt-3 text-[13.5px]"><b>Platform.</b> {q.data.platform.citation}{" "}
              <a href={`https://doi.org/${q.data.platform.doi}`} target="_blank" rel="noreferrer">doi:{q.data.platform.doi}</a></div>
            <div className="mt-1"><SourceRef s={q.data.platform.source} /></div>
          </Section>
          <Section title="Literature">
            <p className="text-[12.5px] text-ink-2 mb-2">Each entry was checked against the paper's reference list or the Crossref record of its DOI. An entry without a confirmed DOI shows none.</p>
            {[...new Set(q.data.literature.map((r) => r.group))].map((g) => (
              <div key={g} className="mb-3">
                <h4 className="text-[13px] font-semibold text-graphite mb-1">{g}</h4>
                <ul className="list-none pl-0 space-y-1.5 text-[13px]">
                  {q.data!.literature.filter((r) => r.group === g).map((r) => (
                    <li key={r.citation} className="border-l-2 border-blue pl-2">{r.citation}{" "}
                      {r.doi ? <a href={`https://doi.org/${r.doi}`} target="_blank" rel="noreferrer">doi:{r.doi}</a> : r.url ? <a href={r.url} target="_blank" rel="noreferrer">{r.url}</a> : null}
                      <div className="text-[12px] text-ink-2">Used for: {r.use} · checked: {r.checked}</div></li>))}
                </ul>
              </div>))}
          </Section>
          <Section title="Established concepts and the team's adaptations">
            <DataTable rows={q.data.recorded_names} dense cols={[{ key: "item", label: "Mechanism" }, { key: "status", label: "Origin" }]} />
            <Note kind="info" title="What is taken from the literature">Granular candidate lists, ejection chains, HV, IGD+ and the statistical
              procedures are established methods cited above. EGECS, A1, A2, V1 and Pareto-ES are the team's adaptations for this study, not methods
              taken unchanged from a publication.</Note>
          </Section>
          <Section title="Repository state">
            {meta.data ? <DataTable rows={Object.entries(meta.data.refs).map(([ref, c]) => ({ ref, commit: c ?? "N/A" }))} dense cols={[{ key: "ref", label: "Reference" }, { key: "commit", label: "Commit", render: (r) => <code className="text-[11.5px]">{r.commit}</code> }]} /> : <Loading what="git" />}
          </Section>
        </div>
      )}
      {q.data && active === "data" && (
        <Section title={`Artifact index (D9, ${q.data.artifacts.length} folders)`} sources={q.data.sources}>
          <div className="flex gap-2 mb-2 text-[12.5px]"><Tag tone="blue">D1–D9 stage folders</Tag><Tag>pre-D development</Tag></div>
          <DataTable rows={q.data.artifacts} dense pageSize={25} exportName="artifact_index" cols={[{ key: "path", label: "Path", render: (r) => <code className="text-[11.5px]">{r.path}</code> },
            { key: "stage", label: "Stage" }, { key: "purpose", label: "Purpose" }, { key: "tracked_files", label: "Files", num: true }, { key: "types", label: "Types" }, { key: "last_commit_at_base", label: "Last commit" }]} />
        </Section>
      )}
      {q.data && active === "config" && (
        <Section title="Final configuration (D9)" sources={q.data.sources.slice(1, 2)}>
          <DataTable rows={q.data.final_configuration} dense exportName="final_configuration" cols={[{ key: "group", label: "Group" }, { key: "parameter", label: "Parameter" }, { key: "value", label: "Value" },
            { key: "source", label: "Source", render: (r) => <code className="text-[11px] break-all">{r.source}</code> }, { key: "note", label: "Note" }]} />
        </Section>
      )}
    </div>
  );
}
