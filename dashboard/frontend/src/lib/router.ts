import { useEffect, useState } from "react";

/** Hash route: #/<page>[/<tab>] . No dependency; deep links survive reloads. */
export type Route = { page: string; tab?: string; sub?: string };

/** #/<page>[/<tab>[/<sub>]] — sub selects a view inside a tab (e.g. #/proposed/mechanisms/A2). */
export function parse(hash: string): Route {
  const [page, tab, sub] = hash.replace(/^#\/?/, "").split("/");
  return { page: page || "overview", tab: tab || undefined, sub: sub || undefined };
}

export function go(page: string, tab?: string, sub?: string) {
  window.location.hash = `/${page}${tab ? "/" + tab : ""}${tab && sub ? "/" + sub : ""}`;
}

export function useRoute(): Route {
  const [r, setR] = useState(() => parse(window.location.hash));
  useEffect(() => {
    const on = () => setR(parse(window.location.hash));
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return r;
}
