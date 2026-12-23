"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { CopyIcon } from "@/components/copy-button";
import { EnrichmentPanel } from "@/components/enrichment-panel";
import { PortalShell } from "@/components/portal-sidebar";
import { Skeleton } from "@/components/skeleton";
import { sampleLookupSource, type LookupDataOrigin, type LookupDataSource, type LookupResponse, type LookupResult } from "@/data/ioc-lookup";
import { fill } from "@/lib/fill";
import { useLocale, type Locale } from "@/lib/locale";
import en from "@/messages/en.json";
import vi from "@/messages/vi.json";

function SeenTime({ value, locale }: { value: string; locale: Locale }) {
  return <time className="mono" dateTime={value}>{new Date(value).toLocaleString(locale === "vi" ? "vi-VN" : "en-GB", { timeZone: "Asia/Ho_Chi_Minh", dateStyle: "short", timeStyle: "short" })}</time>;
}

function ResultView({ result, messages, locale, copied, onCopy }: {
  locale: Locale;
  copied: boolean;
  result: LookupResult;
  messages: typeof vi.w02;
  onCopy: () => void;
}) {
  const related = [...result.related.techniques, ...result.related.malware, ...result.related.actors];
  const lastSeen = result.sources.flatMap((item) => item.lastSeen ?? []).sort((a, b) => Date.parse(b) - Date.parse(a))[0];
  const enrichment = [result.enrichment.country, result.enrichment.asn, result.enrichment.detections].filter(Boolean) as string[];
  return (
    <section className="ioc-lookup__result" aria-label={messages.resultRegion} tabIndex={-1}>
      <header className="ioc-lookup__result-header">
        <code className="ioc-lookup__display">{result.ioc.display}</code>
        <button className="ioc-lookup__secondary" type="button" onClick={onCopy}><CopyIcon done={copied} />{copied ? (locale === "vi" ? vi : en).copied : messages.copy}</button>
        <p className="ioc-lookup__meta">{messages.types[result.ioc.type]} · {result.tlp}</p>
      </header>
      <div className="ioc-lookup__badges">
        <span className={result.found ? "ioc-lookup__badge ioc-lookup__badge--found" : "ioc-lookup__badge"}>{result.found ? messages.found : messages.notFound}</span>
        {result.allowlisted && <span className="ioc-lookup__badge ioc-lookup__badge--allowlist">{messages.allowlisted}</span>}
      </div>
      {result.allowlisted && <p className="ioc-lookup__allowlist-note">{messages.allowlistNote}</p>}
      {result.assetMatch?.matched && <AssetMatchView assets={result.assetMatch.assets} messages={messages} />}
      {result.score && (
        <section className={`ioc-lookup__score ioc-lookup__score--${result.score.level}`} aria-label={messages.score}>
          <strong>{result.score.value} / 100</strong>
          <span>{messages.levels[result.score.level]}</span>
          <i className="ioc-lookup__meter" aria-hidden="true"><b style={{ width: `${result.score.value}%` }} /></i>
          <p>{result.score.reason}</p>
          <small>{fill(messages.sourceCount, { count: result.sources.length })}{lastSeen && <> · {messages.lastSeen}: <SeenTime value={lastSeen} locale={locale} /></>}</small>
        </section>
      )}
      <div className="ioc-lookup__columns">
        <section><h2>{messages.sources}</h2>{result.sources.length ? <ul>{result.sources.map((item) => <li key={`${item.name}-${item.firstSeen}`}><span>{item.name}</span><small>{messages.firstSeen}: <SeenTime value={item.firstSeen} locale={locale} /></small>{item.lastSeen && <small>{messages.lastSeen}: <SeenTime value={item.lastSeen} locale={locale} /></small>}</li>)}</ul> : <p>{messages.noSources}</p>}</section>
        <section><h2>{messages.related}</h2>{related.length ? <ul>{related.map((item) => <li key={item}>{item}</li>)}</ul> : <p>{messages.noRelated}</p>}</section>
        <section><h2>{messages.enrichment}</h2>{enrichment.length ? <ul>{enrichment.map((item) => <li key={item}>{item}</li>)}</ul> : <p>{messages.noEnrichment}</p>}</section>
      </div>
    </section>
  );
}

function AssetMatchView({ assets, messages }: { assets: string[]; messages: typeof vi.w02 }) {
  return (
    <section className="ioc-lookup__asset" aria-label={messages.assetMatch}>
      <div><strong>{messages.assetMatch}</strong><span>{messages.assetCaution}</span></div>
      <ul>{assets.map((asset) => <li key={asset}><code>{asset}</code></li>)}</ul>
    </section>
  );
}

export function IocLookup({
  dataSource = sampleLookupSource,
  sourceMode = "sample",
}: {
  dataSource?: LookupDataSource;
  sourceMode?: "sample" | "local-api";
}) {
  const [locale, setLocale] = useLocale();
  const [value, setValue] = useState("");
  const [response, setResponse] = useState<LookupResponse | null>(null);
  const [submitted, setSubmitted] = useState({ value: "", request: 0 });
  const [loading, setLoading] = useState(false);
  const [copyState, setCopyState] = useState<"success" | "error" | null>(null);
  const [apiOrigin, setApiOrigin] = useState<LookupDataOrigin | null>(null);
  const [copiedNow, setCopiedNow] = useState(false);
  const requestRef = useRef(0);
  const copyRef = useRef(0);
  const resultRef = useRef<HTMLElement | null>(null);
  const messages = locale === "vi" ? vi.w02 : en.w02;
  const apiLabel = apiOrigin === "snapshot"
    ? messages.snapshotApiLabel
    : apiOrigin === "fixture" ? messages.localApiLabel : messages.apiPendingLabel;
  const sourceLabel = sourceMode === "local-api" ? apiLabel : messages.sampleLabel;
  const noSources = sourceMode === "local-api" ? messages.localApiNoSources : messages.noSources;
  const noRelated = sourceMode === "local-api" ? messages.localApiNoRelated : messages.noRelated;
  const noEnrichment = sourceMode === "local-api" ? messages.localApiNoEnrichment : messages.noEnrichment;

  useEffect(() => {
    if (response?.state === "result") resultRef.current?.focus();
  }, [response]);

  useEffect(() => {
    if (!copiedNow) return;
    const timer = setTimeout(() => setCopiedNow(false), 1500);
    return () => clearTimeout(timer);
  }, [copiedNow]);

  useEffect(() => () => {
    copyRef.current += 1;
  }, []);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const request = ++requestRef.current;
    copyRef.current += 1;
    setSubmitted({ value, request });
    setLoading(true);
    setResponse(null);
    setCopyState(null);
    try {
      const next = await dataSource.lookup(value);
      if (request === requestRef.current) {
        setResponse(next);
        if (next.dataSource) setApiOrigin(next.dataSource);
      }
    } catch {
      if (request === requestRef.current) setResponse({ state: "unavailable" });
    } finally {
      if (request === requestRef.current) setLoading(false);
    }
  };

  const copy = async () => {
    if (response?.state !== "result") return;
    const request = requestRef.current;
    const copyAttempt = ++copyRef.current;
    const originalValue = response.ioc.value;
    setCopyState(null);
    try {
      if (!navigator.clipboard?.writeText) throw new Error("clipboard unavailable");
      await navigator.clipboard.writeText(originalValue);
      if (request === requestRef.current && copyAttempt === copyRef.current) {
        setCopyState("success");
        setCopiedNow(true);
      }
    } catch {
      if (request === requestRef.current && copyAttempt === copyRef.current) setCopyState("error");
    }
  };

  const stateMessage = response && response.state !== "result" ? messages.states[response.state] : null;
  const stateBody = response?.state !== "not-found" || sourceMode !== "local-api"
    ? stateMessage?.body
    : apiOrigin === "snapshot"
      ? messages.snapshotNotFoundBody
      : apiOrigin === "fixture" ? messages.localApiNotFoundBody : stateMessage?.body;
  return (
    <PortalShell current="ioc" locale={locale} sample={sourceMode === "sample"} onLocaleChange={setLocale}>
    <main className="ioc-lookup">
      <header className="ioc-lookup__topbar">
        <div><h1>{messages.title}</h1><p>{messages.description}</p></div>
      </header>
      <p className="ioc-lookup__sample-label">{sourceLabel}</p>
      <form className="ioc-lookup__form" onSubmit={submit}>
        <label htmlFor="ioc-lookup-value">{messages.inputLabel}</label>
        <div className="ioc-lookup__form-row">
          <input id="ioc-lookup-value" value={value} onChange={(event) => setValue(event.target.value)} placeholder={messages.placeholder} autoComplete="off" />
          <button className="ioc-lookup__primary" type="submit" aria-busy={loading}>{loading ? messages.loadingButton : messages.submit}</button>
        </div>
        <p>{messages.hint}</p>
      </form>
      <div className="ioc-lookup__live" aria-live="polite">
        {loading && <p role="status">{messages.loading}</p>}
        {copyState === "success" && <p role="status">{messages.copySuccess}</p>}
        {copyState === "error" && <p role="alert">{messages.copyError}</p>}
      </div>
      {loading && <Skeleton rows={4} />}
      {stateMessage && <section className={`ioc-lookup__state${response?.state === "not-found" ? " ioc-lookup__state--neutral" : ""}`} role="alert"><h2>{stateMessage.title}</h2><p>{stateBody}</p>
        {response?.state === "not-found" && <><h3>{messages.nextSteps}</h3><ul><li>{messages.nextFormat}</li>{dataSource.enrich && <li>{messages.nextEnrich}</li>}</ul></>}
      </section>}
      {response?.state === "not-found" && response.assetMatch?.matched && (
        <div className="ioc-lookup__not-found-asset">
          <h2>{messages.noThreatData}</h2>
          <AssetMatchView assets={response.assetMatch.assets} messages={messages} />
        </div>
      )}
      {response?.state === "result" && (
        <div ref={(node) => { resultRef.current = node?.querySelector("section") ?? null; }}>
          <ResultView
            result={response}
            messages={{ ...messages, noSources, noRelated, noEnrichment }}
            locale={locale}
            copied={copiedNow}
            onCopy={copy}
          />
        </div>
      )}
      {dataSource.enrich && (response?.state === "result" || response?.state === "not-found") && (
        <EnrichmentPanel key={submitted.request} value={submitted.value} enrich={dataSource.enrich} messages={messages} />
      )}
    </main>
    </PortalShell>
  );
}
