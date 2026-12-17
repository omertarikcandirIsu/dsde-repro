import { useEffect, useState } from "react";

/** Hash route: #/<page>[/<tab>] . No dependency; deep links survive reloads. */
export type Route = { page: string; tab?: string };

export function parse(hash: string): Route {
  const [page, tab] = hash.replace(/^#\/?/, "").split("/");
  return { page: page || "overview", tab: tab || undefined };
}

export function go(page: string, tab?: string) {
  window.location.hash = `/${page}${tab ? "/" + tab : ""}`;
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
