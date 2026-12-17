import katex from "katex";
import { useMemo } from "react";

/** KaTeX inline (`M`) and display (`Eq`) math. `n` = equation number as in the paper. */
export function M({ t }: { t: string }) {
  const html = useMemo(() => katex.renderToString(t, { throwOnError: false, displayMode: false }), [t]);
  return <span dangerouslySetInnerHTML={{ __html: html }} />;
}

export function Eq({ t, n, note }: { t: string; n?: string; note?: string }) {
  const html = useMemo(() => katex.renderToString(t, { throwOnError: false, displayMode: true }), [t]);
  return (
    <div className="flex items-center gap-4 my-1">
      <div className="flex-1 min-w-0" dangerouslySetInnerHTML={{ __html: html }} />
      {(n || note) && <div className="text-[12.5px] text-ink-2 whitespace-nowrap font-medium">{n ? `(${n})` : ""}{note ? ` ${note}` : ""}</div>}
    </div>
  );
}
