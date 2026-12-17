import { NavItem } from "../lib/nav";
import { PageHeader, Note } from "../components/ui";

export function Planned({ item }: { item: NavItem }) {
  return (
    <div>
      <PageHeader title={item.label} />
      <Note kind="info" title="Not built yet">This section is planned for interface phase UI-{item.stage}. No content or data is shown here yet.</Note>
    </div>
  );
}
