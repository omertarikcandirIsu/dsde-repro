import { Component, ReactNode } from "react";

/** Shows a render or chunk-load error in place of the page instead of a blank screen. */
export class ErrorBoundary extends Component<{ children: ReactNode; resetKey: string }, { error: Error | null }> {
  state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) { return { error }; }
  componentDidUpdate(prev: { resetKey: string }) {
    if (prev.resetKey !== this.props.resetKey && this.state.error) this.setState({ error: null });
  }
  render() {
    if (!this.state.error) return this.props.children;
    const chunk = /dynamically imported module|Loading chunk/i.test(this.state.error.message);
    return (
      <div role="alert" className="border-l-4 border-bad bg-panel px-4 py-3 text-[13px] max-w-3xl">
        <div className="font-semibold text-bad mb-1">Error — this page could not be shown</div>
        <div className="mono text-[12px] text-ink-2 break-all">{this.state.error.message}</div>
        {chunk && <p className="mt-2">The dashboard was rebuilt while this tab was open.{" "}
          <button className="underline cursor-pointer" onClick={() => location.reload()}>Reload</button></p>}
      </div>
    );
  }
}
