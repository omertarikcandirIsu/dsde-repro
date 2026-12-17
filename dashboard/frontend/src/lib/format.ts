export const NA = "N/A";

export function isNum(v: unknown): v is number {
  return typeof v === "number" && Number.isFinite(v);
}

/** Number with a fixed number of significant decimals; null / undefined / NaN -> N/A. */
export function fmt(v: unknown, digits = 3): string {
  if (v === null || v === undefined || v === "" || (typeof v === "number" && Number.isNaN(v))) return NA;
  if (typeof v === "boolean") return v ? "yes" : "no";
  if (!isNum(v)) return String(v);
  if (Number.isInteger(v) && Math.abs(v) < 1e7) return v.toLocaleString("en-US");
  const a = Math.abs(v);
  if (a !== 0 && (a < 1e-3 || a >= 1e7)) return v.toExponential(2);
  return v.toLocaleString("en-US", { maximumFractionDigits: digits, minimumFractionDigits: 0 });
}

export function pct(v: unknown, digits = 2): string {
  return isNum(v) ? `${v.toFixed(digits)} %` : NA;
}

export function frac(n: number, d: number): string {
  return d ? `${n}/${d} (${((100 * n) / d).toFixed(1)} %)` : NA;
}

/** Exact wording required for the headline feasibility result (values from the D6 verified comparison). */
export function feasSentence(r: Record<string, any>) {
  const a = (Math.round(1000 * r.orig_mean_pairs) / 10).toFixed(1), b = (Math.round(1000 * r.prop_mean_pairs) / 10).toFixed(1);
  const dir = r.prop_mean_pairs < r.orig_mean_pairs ? "decreased" : "increased";
  return `The overall feasibility rate ${dir} from ${a}% to ${b}%; the difference was ${r.significant_holm ? "" : "not "}statistically significant.`;
}

