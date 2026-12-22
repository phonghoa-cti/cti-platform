import { useSyncExternalStore } from "react";

export type Locale = "vi" | "en";

const KEY = "phonghoa.locale";
const listeners = new Set<() => void>();
let unsaved: Locale = "vi"; // chỉ dùng khi trình duyệt chặn lưu trữ, mất khi tải lại

function read(): Locale {
  try {
    const saved = localStorage.getItem(KEY);
    if (saved === "vi" || saved === "en") return saved;
  } catch {}
  return unsaved;
}

function setLocale(locale: Locale) {
  try {
    localStorage.setItem(KEY, locale);
  } catch {
    unsaved = locale;
  }
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  window.addEventListener("storage", listener);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", listener);
  };
}

/** Ngôn ngữ giao diện, lưu trong trình duyệt. HTML từ máy chủ luôn là tiếng Việt nên lần hydrate đầu khớp. */
export function useLocale() {
  return [useSyncExternalStore(subscribe, read, () => "vi" as Locale), setLocale] as const;
}
