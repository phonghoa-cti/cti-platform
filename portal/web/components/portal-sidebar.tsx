import Link from "next/link";
import en from "@/messages/en.json";
import vi from "@/messages/vi.json";

type Page = "dashboard" | "export";

/** Thanh điều hướng trái cho các trang F06/F07; trang mẫu trỏ tới bản `/mau` của từng màn. */
export function PortalSidebar({ current, locale, sample = false }: {
  current: Page;
  locale: "vi" | "en";
  sample?: boolean;
}) {
  const m = locale === "vi" ? vi.nav : en.nav;
  const route = (path: string) => (sample ? path + "/mau" : path);
  const item = (page: Page | null, href: string, label: string) => page === current
    ? <span className="nav-active" aria-current="page">{label}</span>
    : <Link className="nav-link" href={href}>{label}</Link>;
  return <aside className="sidebar">
    <div className="brand-mark"><span className="brand-glyph" aria-hidden="true">PH</span>Phong Hỏa</div>
    <nav className="portal-nav" aria-label={m.label}>
      <p className="nav-group">{m.monitoring}</p>
      {item(null, route("/tong-quan"), m.overview)}
      {item("dashboard", route("/bang-dieu-khien"), m.dashboard)}
      {item(null, route("/tra-cuu"), m.ioc)}
      <p className="nav-group">{m.risk}</p>
      {item(null, route("/lo-hong"), m.cves)}
      {item(null, route("/tai-san"), m.assets)}
      <p className="nav-group">{m.operations}</p>
      {item(null, route("/duyet"), m.drafts)}
      {item("export", "/xuat-du-lieu", m.export)}
    </nav>
  </aside>;
}

export function LocaleSwitch({ locale, onChange }: { locale: "vi" | "en"; onChange: (locale: "vi" | "en") => void }) {
  return <div className="locale-switch" role="group" aria-label={(locale === "vi" ? vi : en).nav.language}>
    <button type="button" aria-pressed={locale === "vi"} onClick={() => onChange("vi")}>Tiếng Việt</button>
    <button type="button" aria-pressed={locale === "en"} onClick={() => onChange("en")}>English</button>
  </div>;
}
