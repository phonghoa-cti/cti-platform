"use client";

import Link from "next/link";
import { useEffect, useRef } from "react";
import en from "@/messages/en.json";
import vi from "@/messages/vi.json";

type Locale = "vi" | "en";
type Page = "overview" | "dashboard" | "ioc" | "cves" | "assets" | "drafts" | "export";

const GROUPS: { title: "monitoring" | "risk" | "operations"; items: [Page, string][] }[] = [
  { title: "monitoring", items: [["overview", "/tong-quan"], ["dashboard", "/bang-dieu-khien"], ["ioc", "/tra-cuu"]] },
  { title: "risk", items: [["cves", "/lo-hong"], ["assets", "/tai-san"]] },
  { title: "operations", items: [["drafts", "/duyet"], ["export", "/xuat-du-lieu"]] },
];

const messages = (locale: Locale) => (locale === "vi" ? vi.nav : en.nav);

/** Thanh điều hướng trái dùng chung mọi màn; trang mẫu trỏ tới bản `/mau` (trừ F07 không có bản mẫu). */
export function PortalSidebar({ current, locale, sample = false, badge, children }: {
  current: Page;
  locale: Locale;
  sample?: boolean;
  badge?: React.ReactNode;
  children?: React.ReactNode;
}) {
  const m = messages(locale);
  const active = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    // Trên mobile menu là một dải cuộn ngang: đưa mục đang mở vào tầm nhìn mà không cuộn cả trang.
    const nav = active.current?.parentElement;
    if (nav && active.current) nav.scrollLeft = active.current.offsetLeft - (nav.clientWidth - active.current.offsetWidth) / 2;
  }, []);
  return <aside className="sidebar">
    <div className="brand-mark"><span className="brand-glyph" aria-hidden="true">PH</span>Phong Hỏa</div>
    <nav className="portal-nav" aria-label={m.label}>
      {GROUPS.flatMap((group) => [
        <p key={group.title} className="nav-group">{m[group.title]}</p>,
        ...group.items.map(([page, path]) => page === current
          ? <span key={page} ref={active} className="nav-active" aria-current="page">{m[page]}{badge !== undefined && <span className="count-badge">{badge}</span>}</span>
          : <Link key={page} className="nav-link" href={sample && page !== "export" ? path + "/mau" : path}>{m[page]}</Link>),
      ])}
    </nav>
    {children}
  </aside>;
}

export function LocaleSwitch({ locale, onChange }: { locale: Locale; onChange: (locale: Locale) => void }) {
  return <div className="locale-switch" role="group" aria-label={messages(locale).language}>
    <button type="button" aria-pressed={locale === "vi"} onClick={() => onChange("vi")}>Tiếng Việt</button>
    <button type="button" aria-pressed={locale === "en"} onClick={() => onChange("en")}>English</button>
  </div>;
}

/** Khung trang chung: thanh trái, thanh trên (đường dẫn + ngôn ngữ) và nội dung của từng màn. */
export function PortalShell({ onLocaleChange, children, badge, sidebarNote, ...nav }: {
  current: Page;
  locale: Locale;
  sample?: boolean;
  badge?: React.ReactNode;
  sidebarNote?: React.ReactNode;
  onLocaleChange: (locale: Locale) => void;
  children: React.ReactNode;
}) {
  const { current, locale } = nav;
  const m = messages(locale);
  const group = GROUPS.find(({ items }) => items.some(([page]) => page === current))!.title;
  useEffect(() => { document.documentElement.lang = locale; }, [locale]);
  return <div className="app-shell">
    <PortalSidebar {...nav} badge={badge}>{sidebarNote}</PortalSidebar>
    <div className="main-content">
      <header className="topbar">
        <span>{m[group]} / {m[current]}</span>
        <LocaleSwitch locale={locale} onChange={onLocaleChange} />
      </header>
      {children}
    </div>
  </div>;
}
