"use client";

import { useEffect, useRef, useState } from "react";
import { Skeleton } from "@/components/skeleton";
import type { EnrichmentResponse, EnrichmentResult } from "@/data/ioc-lookup";
import type vi from "@/messages/vi.json";

type Messages = typeof vi.w02;
type PanelState = { kind: "idle" } | { kind: "loading" } | { kind: "done"; response: EnrichmentResponse };

function Result({ result, messages }: { result: EnrichmentResult; messages: Messages }) {
  if (result.status === "disabled") return <p className="ioc-enrich__note">{messages.enrichDisabled}</p>;
  if (result.status === "allowlisted") return <p className="ioc-enrich__note">{messages.enrichAllowlisted}</p>;
  if (result.providers.length === 0) return <p className="ioc-enrich__note">{messages.enrichNoProviders}</p>;
  const labels: Record<string, string> = messages.enrichFactLabels;
  return <>
    <div className="ioc-enrich__table">
      <table>
        <caption className="sr-only">{messages.enrichTable}</caption>
        <thead><tr><th scope="col">{messages.enrichProvider}</th><th scope="col">{messages.enrichStatus}</th><th scope="col">{messages.enrichFacts}</th></tr></thead>
        <tbody>{result.providers.map((item) => <tr key={item.provider}>
          <th scope="row">{item.label}{item.cached && <small> · {messages.enrichCached}</small>}</th>
          <td><span className={`ioc-enrich__status ioc-enrich__status--${item.status}`}>{messages.enrichStatuses[item.status]}</span></td>
          <td>
            {item.facts.length > 0 && <dl className="ioc-enrich__facts">{item.facts.map((fact) => <div key={fact.key}>
              <dt>{labels[fact.key] ?? fact.key}</dt><dd className="mono">{fact.value}</dd>
            </div>)}</dl>}
            {item.status !== "ok" && item.message && <p className="ioc-enrich__message">{item.message}</p>}
          </td>
        </tr>)}</tbody>
      </table>
    </div>
    <p className="ioc-enrich__note">
      {result.confirmations.length > 0
        ? <>{messages.enrichConfirmations}: <strong>{result.confirmations.join(", ")}</strong></>
        : messages.enrichNoConfirmations}
    </p>
    {result.score && <section className={`ioc-lookup__score ioc-lookup__score--${result.score.level}`} aria-label={messages.enrichScore}>
      <strong>{result.score.value} / 100</strong>
      <span>{messages.enrichScore} · {messages.levels[result.score.level]}</span>
      <i className="ioc-lookup__meter" aria-hidden="true"><b style={{ width: `${result.score.value}%` }} /></i>
      <p>{result.score.reason}</p>
    </section>}
  </>;
}

/** Khối "Làm giàu" (F03) dưới kết quả tra cứu W02; chỉ gọi API khi người dùng bấm. */
export function EnrichmentPanel({ value, enrich, messages }: {
  value: string;
  enrich: (value: string) => Promise<EnrichmentResponse>;
  messages: Messages;
}) {
  const [state, setState] = useState<PanelState>({ kind: "idle" });
  const active = useRef(true);
  useEffect(() => {
    active.current = true;
    return () => { active.current = false; };
  }, []);

  const run = async () => {
    setState({ kind: "loading" });
    let response: EnrichmentResponse;
    try {
      response = await enrich(value);
    } catch {
      response = { state: "unavailable" };
    }
    if (active.current) setState({ kind: "done", response });
  };

  const response = state.kind === "done" ? state.response : null;
  return <section className="ioc-enrich" aria-labelledby="ioc-enrich-title">
    <header className="ioc-enrich__header">
      <div><h2 id="ioc-enrich-title">{messages.enrichPanel}</h2><p>{messages.enrichContext}</p></div>
      <button className="ioc-lookup__secondary" type="button" disabled={state.kind === "loading"} aria-busy={state.kind === "loading"} onClick={() => void run()}>
        {state.kind === "loading" ? messages.enrichLoading : messages.enrichButton}
      </button>
    </header>
    <div aria-live="polite">{state.kind === "loading" && <p role="status" className="ioc-enrich__note">{messages.enrichLoading}</p>}</div>
    {state.kind === "loading" && <Skeleton rows={3} />}
    {response && response.state !== "result" && <div className="ioc-enrich__error" role="alert">
      <strong>{messages.enrichErrorTitle}</strong> <span>{messages.enrichErrors[response.state]}</span>
    </div>}
    {response?.state === "result" && <Result result={response} messages={messages} />}
  </section>;
}
