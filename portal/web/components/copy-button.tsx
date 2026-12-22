"use client";

import { useEffect, useState } from "react";
import en from "@/messages/en.json";
import vi from "@/messages/vi.json";

export function CopyIcon({ done }: { done: boolean }) {
  return <svg className="copy-icon" data-done={done || undefined} viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
    <path className="copy-icon__copy" d="M5.5 5.5h8v8h-8zM10.5 5.5v-3h-8v8h3" />
    <path className="copy-icon__done" d="m3 8.5 3.2 3.2L13 4.8" />
  </svg>;
}

/** Nút sao chép một giá trị kỹ thuật; nhãn đổi thành kết quả trong 1,5 giây. */
export function CopyButton({ value, name, locale }: { value: string; name: string; locale: "vi" | "en" }) {
  const [state, setState] = useState<"idle" | "done" | "failed">("idle");
  const m = locale === "vi" ? vi : en;
  useEffect(() => {
    if (state === "idle") return;
    const timer = setTimeout(() => setState("idle"), state === "done" ? 1500 : 4000);
    return () => clearTimeout(timer);
  }, [state]);
  const copy = () => {
    if (!navigator.clipboard?.writeText) { setState("failed"); return; }
    navigator.clipboard.writeText(value).then(() => setState("done"), () => setState("failed"));
  };
  return <span className="copy-button" aria-live="polite">
    <button type="button" className="assets-app__secondary" aria-label={state === "idle" ? `${m.copyShort} ${name}` : undefined} onClick={copy}>
      <CopyIcon done={state === "done"} />{state === "done" ? m.copied : state === "failed" ? m.copyError : m.copyShort}
    </button>
  </span>;
}
