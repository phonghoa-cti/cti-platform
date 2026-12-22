"use client";

import { useRef, useState, useSyncExternalStore } from "react";
import { CopyButton } from "@/components/copy-button";
import { PortalShell } from "@/components/portal-sidebar";
import { BLOCKLIST_TYPES, TAXII_COLLECTION_ID, downloadExport, exportFiles, type ExportErrorKind } from "@/data/export";
import { fill } from "@/lib/fill";
import { useLocale } from "@/lib/locale";
import en from "@/messages/en.json";
import vi from "@/messages/vi.json";

type Fetcher = Parameters<typeof downloadExport>[1];
type Status = { kind: "busy" | "done"; key: string; file: string } | { kind: "error"; key: string; file: string; reason: ExportErrorKind } | null;

const noSubscription = () => () => {};
const TAXII_MEDIA = "application/taxii+json;version=2.1";

/** Trang F07: tải blocklist/luật từ `/api/export/...` và hướng dẫn cấu hình TAXII 2.1. */
export function ExportApp({ fetcher }: { fetcher?: Fetcher }) {
  const [locale, setLocale] = useLocale();
  const [minScore, setMinScore] = useState("");
  const [status, setStatus] = useState<Status>(null);
  const busy = useRef(false);
  const origin = useSyncExternalStore(noSubscription, () => window.location.origin, () => "");
  const m = locale === "vi" ? vi.f07 : en.f07;
  const valid = minScore === "" || (/^\d{2,3}$/.test(minScore) && Number(minScore) >= 20 && Number(minScore) <= 100);
  const files = exportFiles(valid ? minScore : "");
  const apiRoot = `${origin}/taxii2/phonghoa/`;

  async function download(key: string, label: string) {
    if (busy.current || !valid) return;
    busy.current = true;
    setStatus({ kind: "busy", key, file: label });
    const reason = await downloadExport(files[key], fetcher);
    busy.current = false;
    setStatus(reason ? { kind: "error", key, file: label, reason } : { kind: "done", key, file: label });
  }

  const button = (key: string, label: string) => <button key={key} type="button" className="assets-app__secondary"
    disabled={!valid || status?.kind === "busy"} aria-busy={status?.kind === "busy" && status.key === key} data-done={status?.kind === "done" && status.key === key} onClick={() => void download(key, label)}>{label}</button>;

  // Kết quả hiện ngay dưới nhóm nút vừa bấm.
  const outcome = (keys: readonly string[]) => {
    const own = status && keys.includes(status.key) ? status : null;
    return <>
      <div aria-live="polite">
        {own?.kind === "busy" && <p role="status">{fill(m.downloading, { file: own.file })}</p>}
        {own?.kind === "done" && <p role="status" className="success-text">{fill(m.downloaded, { file: own.file })}</p>}
      </div>
      {own?.kind === "error" && <p role="alert" className="error-text">{fill(m.errorPrefix, { file: own.file })}{m.errors[own.reason]}</p>}
    </>;
  };
  const copyable = (name: string, value: string) => <td><div className="copy-value"><code>{value}</code><CopyButton value={value} name={name} locale={locale} /></div></td>;

  return <PortalShell current="export" locale={locale} onLocaleChange={setLocale}>
      <main className="overview-content">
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
            {outcome(BLOCKLIST_TYPES)}
          </div>
          <div className="f07-group" role="group" aria-labelledby="f07-rules">
            <h3 id="f07-rules">{m.rules}</h3>
            <div className="f07-buttons">{button("csv", m.csv)}{button("suricata", m.suricata)}{button("sigma", m.sigma)}</div>
            {outcome(["csv", "suricata", "sigma"])}
          </div>
        </section>
        <section className="overview-panel">
          <header className="f06-panel-head"><h2>{m.taxii}</h2><span>{m.taxiiNote}</span></header>
          <div className="f07-table">
            <table>
              <caption className="sr-only">{m.taxiiTable}</caption>
              <thead><tr><th scope="col">{m.item}</th><th scope="col">{m.value}</th></tr></thead>
              <tbody>
                <tr><th scope="row">{m.discovery}</th>{copyable(m.discovery, `${origin}/taxii2/`)}</tr>
                <tr><th scope="row">{m.apiRoot}</th>{copyable(m.apiRoot, apiRoot)}</tr>
                <tr><th scope="row">{m.collection}</th>{copyable(m.collection, TAXII_COLLECTION_ID)}</tr>
                <tr><th scope="row">{m.objects}</th><td><code>{apiRoot}collections/{TAXII_COLLECTION_ID}/objects/?added_after=…&amp;limit=1000</code></td></tr>
                <tr><th scope="row">{m.accept}</th>{copyable(m.accept, TAXII_MEDIA)}</tr>
              </tbody>
            </table>
          </div>
          <ol className="f07-steps">{m.steps.map((step) => <li key={step}>{step}</li>)}</ol>
        </section>
        <section className="overview-panel">
          <header className="f06-panel-head"><h2>{m.firewall}</h2></header>
          <p>{m.firewallBody}</p>
          <div className="copy-value"><code>{origin}{exportFiles("60").ipv4.path}</code><CopyButton value={origin + exportFiles("60").ipv4.path} name="URL blocklist" locale={locale} /></div>
          <p>{m.firewallAuth}</p>
        </section>
      </main>
  </PortalShell>;
}
