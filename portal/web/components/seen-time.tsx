import type { Locale } from "@/lib/locale";

export function SeenTime({ value, locale }: { value: string; locale: Locale }) {
  return <time className="mono" dateTime={value}>{new Date(value).toLocaleString(locale === "vi" ? "vi-VN" : "en-GB", { timeZone: "Asia/Ho_Chi_Minh", dateStyle: "short", timeStyle: "short" })}</time>;
}
