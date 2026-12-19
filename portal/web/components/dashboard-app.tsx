"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { LocaleSwitch, PortalSidebar } from "@/components/portal-sidebar";
import {
  ATTACK_TACTICS,
  DASHBOARD_TYPES,
  DashboardError,
  createDashboardHttpProvider,
  createSampleDashboardProvider,
  type Dashboard,
  type DashboardCount,
  type DashboardIocs,
  type DashboardProvider,
  type DashboardType,
} from "@/data/dashboard";
import { fill } from "@/lib/fill";
import en from "@/messages/en.json";
import vi from "@/messages/vi.json";

type Locale = "vi" | "en";
type Messages = typeof vi.f06;
type LoadState = { kind: "loading" } | { kind: "error"; reason: DashboardError["kind"] } | { kind: "ready"; data: Dashboard };

// Màu chuỗi dữ liệu thống nhất theo docs/design/DESIGN.md.
const SERIES: Record<DashboardType, string> = { ip: "#08BDBA", domain: "#A56EFF", url: "#4589FF", hash: "#6F7F92", email: "#F1C21B" };

function Bars({ items, color }: { items: { label: string; count: number; color?: string }[]; color?: string }) {
  const max = Math.max(1, ...items.map((item) => item.count));
  return <ul className="f06-bars">{items.map((item) => <li key={item.label}>
    <span className="f06-bars__label">{item.label}</span>
    <span className="f06-bars__track" aria-hidden="true">
      {item.count > 0 && <span style={{ width: `${(item.count / max) * 100}%`, background: item.color ?? color }} />}
    </span>
    <span className="mono">{item.count}</span>
  </li>)}</ul>;
}

function Timeline({ iocs, m, locale }: { iocs: DashboardIocs; m: Messages; locale: Locale }) {
  const totals = iocs.timeline.map((day) => DASHBOARD_TYPES.reduce((sum, type) => sum + day[type], 0));
  const max = Math.max(0, ...totals);
  const peak = iocs.timeline[totals.indexOf(max)];
  const scale = Math.max(1, max);
  const width = 600;
  const height = 160;
  const step = width / Math.max(1, iocs.timeline.length);
  const label = fill(m.timelineChart, {
    days: iocs.window_days, total: totals.reduce((a, b) => a + b, 0), max, date: peak?.date ?? "—",
  });
  const ticks = [0, Math.floor(iocs.timeline.length / 2), iocs.timeline.length - 1].filter((index) => iocs.timeline[index]);
  return <>
    <svg className="f06-timeline" viewBox={`0 0 ${width} ${height + 18}`} role="img" aria-label={label}>
      <line x1="0" x2={width} y1={height} y2={height} stroke="#3A4A5E" />
      {iocs.timeline.map((day, index) => {
        let top = height;
        return <g key={day.date}>{DASHBOARD_TYPES.map((type) => {
          const size = (day[type] / scale) * (height - 8);
          top -= size;
          return size > 0 ? <rect key={type} x={index * step + 2} y={top} width={step - 4} height={size} fill={SERIES[type]} /> : null;
        })}</g>;
      })}
      {ticks.map((index, position) => <text key={index} x={index * step + step / 2} y={height + 14} fill="#8193A8" fontSize="11"
        textAnchor={position === 0 ? "start" : position === ticks.length - 1 ? "end" : "middle"}>
        {iocs.timeline[index].date.slice(5)}
      </text>)}
    </svg>
    <ul className="f06-legend">{DASHBOARD_TYPES.map((type) => <li key={type}>
      <span className="f06-swatch" style={{ background: SERIES[type] }} aria-hidden="true" />{m.types[type]}
    </li>)}</ul>
    <table className="sr-only">
      <caption>{m.timelineTable}</caption>
      <thead><tr><th scope="col">{m.date}</th>{DASHBOARD_TYPES.map((type) => <th key={type} scope="col">{m.types[type]}</th>)}<th scope="col">{m.total}</th></tr></thead>
      <tbody>{iocs.timeline.map((day, index) => <tr key={day.date}>
        <th scope="row">{new Date(`${day.date}T00:00:00Z`).toLocaleDateString(locale, { timeZone: "UTC" })}</th>
        {DASHBOARD_TYPES.map((type) => <td key={type}>{day[type]}</td>)}<td>{totals[index]}</td>
      </tr>)}</tbody>
    </table>
  </>;
}

function Heatmap({ iocs, m }: { iocs: DashboardIocs; m: Messages }) {
  const max = Math.max(1, ...iocs.techniques.map((item) => item.count));
  const columns = ATTACK_TACTICS
    .map((tactic) => ({ tactic, items: iocs.techniques.filter((item) => item.tactic === tactic) }))
    .filter((column) => column.items.length > 0);
  return <>
    <div className="f06-heatmap">{columns.map((column) => <section key={column.tactic} aria-labelledby={`tactic-${column.tactic}`}>
      <h3 id={`tactic-${column.tactic}`}>{m.tactics[column.tactic]}</h3>
      <ul>{column.items.map((item) => <li key={item.technique}
        className={`f06-heat f06-heat--${Math.max(1, Math.ceil((item.count / max) * 5))}`}
        aria-label={fill(m.techniqueCell, { technique: item.technique, tactic: m.tactics[item.tactic], count: item.count })}>
        <code aria-hidden="true">{item.technique}</code><span className="mono" aria-hidden="true">{item.count}</span>
      </li>)}</ul>
    </section>)}</div>
    <p className="f06-scale" aria-hidden="true">{m.few}{[1, 2, 3, 4, 5].map((level) => <span key={level} className={`f06-heat--${level}`} />)}{m.many}</p>
  </>;
}

function Panel({ title, note, children, className }: { title: string; note?: string; children: React.ReactNode; className?: string }) {
  return <section className={`overview-panel ${className ?? ""}`}>
    <header className="f06-panel-head"><h2>{title}</h2>{note && <span>{note}</span>}</header>
    {children}
  </section>;
}

function Names({ items, empty }: { items: DashboardCount[]; empty: string }) {
  return items.length ? <Bars items={items.map((item) => ({ label: item.name, count: item.count }))} color="#EE5396" /> : <p>{empty}</p>;
}

function IocBlocks({ iocs, m, locale }: { iocs: DashboardIocs; m: Messages; locale: Locale }) {
  const days = { days: iocs.window_days };
  const empty = iocs.total === 0;
  return <>
    <div className="f06-row f06-row--wide">
      <Panel title={m.timeline} note={fill(m.timelineNote, days)}>{empty ? <p>{m.emptyIoc}</p> : <Timeline iocs={iocs} m={m} locale={locale} />}</Panel>
      <Panel title={m.byType}>{empty ? <p>{m.emptyIoc}</p>
        : <Bars items={iocs.by_type.map((item) => ({ label: m.types[item.type], count: item.count, color: SERIES[item.type] }))} />}</Panel>
    </div>
    <Panel title={m.heatmap} note={fill(m.heatmapNote, days)}>
      {iocs.techniques.length ? <Heatmap iocs={iocs} m={m} /> : <p>{fill(m.noTechniques, days)}</p>}
    </Panel>
    <div className="overview-two">
      <Panel title={m.malware} note={fill(m.topNote, days)}><Names items={iocs.malware} empty={fill(m.noMalware, days)} /></Panel>
      <Panel title={m.actors} note={fill(m.topNote, days)}><Names items={iocs.actors} empty={fill(m.noActors, days)} /></Panel>
    </div>
    <Panel title={m.bySource} note={m.bySourceNote}>{empty ? <p>{m.emptyIoc}</p>
      : <Bars items={iocs.by_source.map((item) => ({ label: item.name, count: item.count }))} color="#78A9FF" />}</Panel>
  </>;
}

export function DashboardApp({ mode, provider }: { mode: "sample" | "api"; provider: DashboardProvider }) {
  const [locale, setLocale] = useState<Locale>("vi");
  const [state, setState] = useState<LoadState>({ kind: "loading" });
  const [revision, setRevision] = useState(0);
  const m = locale === "vi" ? vi.f06 : en.f06;
  const sample = mode === "sample";

  useEffect(() => {
    let active = true;
    provider.load().then(
      (data) => { if (active) setState({ kind: "ready", data }); },
      (error: unknown) => { if (active) setState({ kind: "error", reason: error instanceof DashboardError ? error.kind : "unavailable" }); },
    );
    return () => { active = false; };
  }, [provider, revision]);

  const data = state.kind === "ready" ? state.data : null;
  const number = (value: number) => value.toLocaleString(locale);
  const stamp = (value: string) => new Date(value).toLocaleString(locale, { timeZone: "Asia/Ho_Chi_Minh", dateStyle: "short", timeStyle: "short" });
  const iocs = data?.iocs ?? null;
  const cves = data?.cves ?? null;
  const cvesHref = sample ? "/lo-hong/mau" : "/lo-hong";

  return <div className="app-shell">
    <PortalSidebar current="dashboard" locale={locale} sample={sample} />
    <main className="main-content overview">
      <header className="topbar overview-topbar">
        <span>{(locale === "vi" ? vi : en).nav.monitoring} / {m.title}</span>
        <LocaleSwitch locale={locale} onChange={setLocale} />
      </header>
      <div className="overview-content">
        <div className="overview-heading">
          <h1>{m.title}</h1>
          <div className="overview-actions">
            <Link href={sample ? "/bang-dieu-khien" : "/bang-dieu-khien/mau"}>{sample ? m.switchApi : m.switchSample}</Link>
            <button type="button" className="assets-app__secondary" disabled={state.kind === "loading"} onClick={() => {
              setState({ kind: "loading" });
              setRevision((value) => value + 1);
            }}>{m.refresh}</button>
          </div>
        </div>
        <p className="overview-disclaimer">{m.description} <strong className={sample ? "f06-label f06-label--sample" : "f06-label"}>{sample ? m.sampleLabel : m.apiLabel}</strong></p>
        {state.kind === "loading" && <p className="overview-panel" role="status">{m.loading}</p>}
        {state.kind === "error" && <section className="overview-panel f06-error" role="alert">
          <h2>{m.errorTitle}</h2><p>{m.errors[state.reason]}</p>
        </section>}
        {data && <>
          <div className="overview-kpis">
            <Panel title={m.kpiTotal}><strong className="overview-value mono">{iocs ? number(iocs.total) : "—"}</strong><p>{iocs ? m.kpiTotalNote : m.iocUnavailable}</p></Panel>
            <Panel title={m.kpiNew}><strong className="overview-value mono">{iocs ? number(iocs.new_24h) : "—"}</strong><p>{m.kpiNewNote}</p></Panel>
            <Panel title={m.kpiHigh}><strong className="overview-value mono">{iocs ? number(iocs.high) : "—"}</strong><p>{m.kpiHighNote}</p></Panel>
            <Panel title={m.kpiKev}><strong className="overview-value mono">{cves ? number(cves.kev) : "—"}</strong>
              <p>{cves ? fill(m.kpiKevNote, { matched: number(cves.matched) }) : m.cveUnavailable}</p></Panel>
          </div>
          {iocs ? <IocBlocks iocs={iocs} m={m} locale={locale} />
            : <section className="overview-panel f06-warning"><h2>{m.iocSource}</h2><p>{m.iocUnavailable}</p></section>}
          <div className="overview-two">
            <Panel title={m.cves} note={m.cvesNote}>
              {!cves ? <p>{m.cveUnavailable}</p> : cves.top.length === 0 ? <p>{m.noCves}</p> : <ul className="overview-list">{cves.top.map((item) => <li key={item.cve_id}>
                <div><code>{item.cve_id}</code> {item.kev && <span className="overview-tag overview-kev">KEV</span>}</div>
                <span>{item.title}</span><small>{m.priority} <code>{item.priority}</code></small>
              </li>)}</ul>}
              <Link href={cvesHref}>{m.openCves}</Link>
            </Panel>
            <Panel title={m.sources}>
              <ul className="overview-list">
                <li><strong>{m.iocSource}</strong><span>{iocs ? m.ready : m.missing}</span>{iocs && <small>{m.asOf}: <time dateTime={iocs.generated_at}>{stamp(iocs.generated_at)}</time></small>}</li>
                <li><strong>{m.cveSource}</strong><span>{cves ? m.ready : m.missing}</span></li>
              </ul>
            </Panel>
          </div>
        </>}
      </div>
    </main>
  </div>;
}

export function DashboardClient({ mode }: { mode: "sample" | "api" }) {
  const [provider] = useState(() => (mode === "sample" ? createSampleDashboardProvider() : createDashboardHttpProvider()));
  return <DashboardApp mode={mode} provider={provider} />;
}
