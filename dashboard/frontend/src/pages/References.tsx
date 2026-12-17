import { Row, Src, useApi } from "../lib/api";
import { go } from "../lib/router";
import { DataTable, ErrorBox, KV, Loading, Note, PageHeader, Section, SourceRef, Tabs, Tag } from "../components/ui";

const TABS = [{ id: "literature", label: "Literature & Code" }, { id: "data", label: "Data Sources & Artifacts" }, { id: "config", label: "Final Configuration" }];
type R = { paper: Row & { source: Src }; upstream: Row; platform: { citation: string; source: Src }; recorded_names: Row[]; artifacts: Row[]; final_configuration: Row[]; sources: Src[] };

export function References({ tab }: { tab?: string }) {
  const active = TABS.some((t) => t.id === tab) ? tab! : "literature";
  const q = useApi<R>("/api/ui3/references");
  const meta = useApi<{ refs: Record<string, string | null> }>("/api/meta");
  return (
    <div>
      <PageHeader title="References & Data Sources" scope="only references recorded in the repository · D9 artifact index · final configuration" />
      <Tabs tabs={TABS} active={active} onChange={(id) => go("references", id)} />
      {q.loading && <Loading what="references" />}
      {q.error && <ErrorBox error={q.error} />}
      {q.data && active === "literature" && (
        <div>
          <Section title="Primary source">
            <div className="text-[14px] leading-relaxed">
              {q.data.paper.authors} {q.data.paper.title}. <i>{q.data.paper.journal}</i> {q.data.paper.volume} ({q.data.paper.year}) {q.data.paper.article}. doi:{q.data.paper.doi}
            </div>
            <div className="mt-1"><SourceRef s={q.data.paper.source} /></div>
          </Section>
          <Section title="Source code">
            <KV items={[["Authors' MATLAB implementation (local copy)", <code key="u">{q.data.upstream.path}</code>], ["Note", q.data.upstream.note]]} />
            <div className="mt-3 text-[13.5px]"><b>Platform.</b> {q.data.platform.citation}.</div>
            <div className="mt-1"><SourceRef s={q.data.platform.source} /></div>
          </Section>
          <Section title="Methods: literature concepts and the team's adaptations">
            <DataTable rows={q.data.recorded_names} dense cols={[{ key: "item", label: "Item" }, { key: "recorded", label: "Reference recorded" }, { key: "where", label: "Where", render: (r) => <code className="text-[11.5px]">{r.where}</code> }, { key: "status", label: "Status" }]} />
            <Note kind="info" title="No unrecorded citations">Granular neighbourhoods, ejection chains and IGD+ are established literature concepts, but the project records no full reference for them, so none is given here. EGECS, Pareto-ES, A1, A2 and V1 are the team's adaptations for this study, not methods taken unchanged from a publication.</Note>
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
