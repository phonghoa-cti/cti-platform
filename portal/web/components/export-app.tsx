"use client";

import { useRef, useState, useSyncExternalStore } from "react";
import { LocaleSwitch, PortalSidebar } from "@/components/portal-sidebar";
import { BLOCKLIST_TYPES, TAXII_COLLECTION_ID, downloadExport, exportFiles, type ExportErrorKind } from "@/data/export";
import { fill } from "@/lib/fill";
import en from "@/messages/en.json";
import vi from "@/messages/vi.json";

type Locale = "vi" | "en";
type Fetcher = Parameters<typeof downloadExport>[1];
type Status = { kind: "busy" | "done"; file: string } | { kind: "error"; file: string; reason: ExportErrorKind } | null;

const noSubscription = () => () => {};
const TAXII_MEDIA = "application/taxii+json;version=2.1";

/** Trang F07: tải blocklist/luật từ `/api/export/...` và hướng dẫn cấu hình TAXII 2.1. */
export function ExportApp({ fetcher }: { fetcher?: Fetcher }) {
  const [locale, setLocale] = useState<Locale>("vi");
  const [minScore, setMinScore] = useState("");
  const [status, setStatus] = useState<Status>(null);
  const busy = useRef(false);
  const origin = useSyncExternalStore(noSubscription, () => window.location.origin, () => "");
  const m = locale === "vi" ? vi.f07 : en.f07;
  const nav = locale === "vi" ? vi.nav : en.nav;
  const valid = minScore === "" || (/^\d{2,3}$/.test(minScore) && Number(minScore) >= 20 && Number(minScore) <= 100);
  const files = exportFiles(valid ? minScore : "");
  const apiRoot = `${origin}/taxii2/phonghoa/`;

  async function download(key: string, label: string) {
    if (busy.current || !valid) return;
    busy.current = true;
    setStatus({ kind: "busy", file: label });
    const reason = await downloadExport(files[key], fetcher);
    busy.current = false;
    setStatus(reason ? { kind: "error", file: label, reason } : { kind: "done", file: label });
  }

  const button = (key: string, label: string) => <button key={key} type="button" className="assets-app__secondary"
    disabled={!valid || status?.kind === "busy"} onClick={() => void download(key, label)}>{label}</button>;

  return <div className="app-shell">
    <PortalSidebar current="export" locale={locale} />
    <main className="main-content overview">
      <header className="topbar overview-topbar">
        <span>{nav.operations} / {m.title}</span>
        <LocaleSwitch locale={locale} onChange={setLocale} />
      </header>
      <div className="overview-content">
        <div className="overview-heading"><h1>{m.title}</h1></div>
        <p className="overview-disclaimer">{m.description}</p>
        <p className="f07-scope">{m.scope}</p>
        <section className="overview-panel">
          <header className="f06-panel-head"><h2>{m.downloads}</h2><span>{m.downloadsNote}</span></header>
          <div className="f07-field">
            <label htmlFor="f07-min-score">{m.minScore}</label>
            <input id="f07-min-score" inputMode="numeric" autoComplete="off" placeholder="60" value={minScore}
              aria-describedby="f07-min-score-help" aria-invalid={!valid} onChange={(event) => setMinScore(event.target.value.trim())} />
            <p id="f07-min-score-help" className={valid ? undefined : "error-text"}>{valid ? m.minScoreHelp : m.minScoreInvalid}</p>
          </div>
          <div className="f07-group" role="group" aria-labelledby="f07-blocklist">
            <h3 id="f07-blocklist">{m.blocklist}</h3>
            <div className="f07-buttons">{BLOCKLIST_TYPES.map((type) => button(type, fill(m.txt, { type: m.types[type] })))}</div>
          </div>
          <div className="f07-group" role="group" aria-labelledby="f07-rules">
            <h3 id="f07-rules">{m.rules}</h3>
            <div className="f07-buttons">{button("csv", m.csv)}{button("suricata", m.suricata)}{button("sigma", m.sigma)}</div>
          </div>
          <div aria-live="polite">
            {status?.kind === "busy" && <p role="status">{fill(m.downloading, { file: status.file })}</p>}
            {status?.kind === "done" && <p role="status" className="success-text">{fill(m.downloaded, { file: status.file })}</p>}
          </div>
          {status?.kind === "error" && <p role="alert" className="error-text">{fill(m.errorPrefix, { file: status.file })}{m.errors[status.reason]}</p>}
        </section>
        <section className="overview-panel">
          <header className="f06-panel-head"><h2>{m.taxii}</h2><span>{m.taxiiNote}</span></header>
          <div className="f07-table">
            <table>
              <caption className="sr-only">{m.taxiiTable}</caption>
              <thead><tr><th scope="col">{m.item}</th><th scope="col">{m.value}</th></tr></thead>
              <tbody>
                <tr><th scope="row">{m.discovery}</th><td><code>{origin}/taxii2/</code></td></tr>
                <tr><th scope="row">{m.apiRoot}</th><td><code>{apiRoot}</code></td></tr>
                <tr><th scope="row">{m.collection}</th><td><code>{TAXII_COLLECTION_ID}</code></td></tr>
                <tr><th scope="row">{m.objects}</th><td><code>{apiRoot}collections/{TAXII_COLLECTION_ID}/objects/?added_after=…&amp;limit=1000</code></td></tr>
                <tr><th scope="row">{m.accept}</th><td><code>{TAXII_MEDIA}</code></td></tr>
              </tbody>
            </table>
          </div>
          <ol className="f07-steps">{m.steps.map((step) => <li key={step}>{step}</li>)}</ol>
        </section>
        <section className="overview-panel">
          <header className="f06-panel-head"><h2>{m.firewall}</h2></header>
          <p>{m.firewallBody}</p>
          <p><code>{origin}{exportFiles("60").ipv4.path}</code></p>
          <p>{m.firewallAuth}</p>
        </section>
      </div>
    </main>
  </div>;
}
