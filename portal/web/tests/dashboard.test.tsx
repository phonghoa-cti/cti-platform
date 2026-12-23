import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { DashboardApp } from "@/components/dashboard-app";
import {
  createDashboardHttpProvider,
  createSampleDashboardProvider,
  DashboardError,
  parseDashboard,
  type Dashboard,
} from "@/data/dashboard";
import sample from "@/data/fixtures/f06-dashboard.json";

const copy = () => structuredClone(sample.response) as unknown as Dashboard;

function json(value: unknown, status = 200) {
  return new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
}

function provider(load: () => Promise<Dashboard>) {
  return { load: vi.fn(load) };
}

describe("F06 dashboard data", () => {
  it("accepts the synthetic sample fixture and rejects contract drift", () => {
    expect(sample.note).toContain("GIẢ LẬP");
    const parsed = parseDashboard(copy());
    expect(parsed.iocs?.timeline).toHaveLength(30);
    expect(() => parseDashboard({ ...copy(), extra: true })).toThrow();
    const badTactic = copy();
    badTactic.iocs!.techniques[0] = { ...badTactic.iocs!.techniques[0], tactic: "magic" as never };
    expect(() => parseDashboard(badTactic)).toThrow();
    expect(() => parseDashboard({ iocs: { ...copy().iocs, total: -1 }, cves: null })).toThrow();
  });

  it("calls only same-origin GET /api/dashboard and maps API errors", async () => {
    const fetcher = vi.fn()
      .mockResolvedValueOnce(json(copy()))
      .mockResolvedValueOnce(json({ error: { code: "forbidden", message: "Không có quyền" } }, 403))
      .mockResolvedValueOnce(new Response("<html>", { status: 502, headers: { "Content-Type": "text/html" } }));
    const http = createDashboardHttpProvider({ fetcher });

    expect((await http.load()).iocs?.total).toBe(sample.response.iocs.total);
    expect(fetcher).toHaveBeenCalledWith("/api/dashboard", expect.objectContaining({ method: "GET", credentials: "same-origin" }));
    await expect(http.load()).rejects.toMatchObject({ kind: "forbidden" });
    await expect(http.load()).rejects.toMatchObject({ kind: "unavailable" });
  });
});

describe("F06 dashboard page", () => {
  it("shows loading, then KPIs, timeline, heatmap and labelled sample data", async () => {
    render(<DashboardApp mode="sample" provider={createSampleDashboardProvider()} />);
    expect(screen.getByRole("status")).toHaveTextContent("Đang tải số liệu");

    const total = await screen.findByRole("heading", { name: "IOC đang theo dõi" });
    expect(within(total.closest("section")!).getByText(String(sample.response.iocs.total))).toBeInTheDocument();
    expect(screen.getByText(/Dữ liệu mẫu GIẢ LẬP/)).toBeInTheDocument();
    expect(screen.getByRole("img", { name: /Biểu đồ cột chồng số IOC mới mỗi ngày trong 30 ngày/ })).toBeInTheDocument();
    expect(screen.getByRole("table", { name: "Số IOC mới theo ngày và loại" })).toBeInTheDocument();
    const initialAccess = screen.getByRole("region", { name: "Xâm nhập ban đầu" });
    const top = sample.response.iocs.techniques.find((item) => item.tactic === "initial-access")!;
    expect(within(initialAccess).getByLabelText(new RegExp(`^${top.technique.replace(".", "\\.")} .+, Xâm nhập ban đầu: ${top.count} IOC$`))).toBeInTheDocument();
    expect(screen.getByText(sample.response.cves.top[0].cve_id)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Về trang API" })).toHaveAttribute("href", "/bang-dieu-khien");
  });

  it("names a technique on the heatmap and leaves an unknown ID as it was", async () => {
    const data = copy();
    data.iocs!.techniques = [{ technique: "T1486", tactic: "impact", count: 3 }, { technique: "T9999", tactic: "impact", count: 1 }];
    render(<DashboardApp mode="api" provider={provider(async () => data)} />);

    const named = await screen.findByLabelText("T1486 Data Encrypted for Impact, Gây tác động: 3 IOC");
    expect(within(named).getByTitle("Data Encrypted for Impact")).toHaveTextContent("Data Encrypted for Impact");
    expect(within(screen.getByLabelText("T9999, Gây tác động: 1 IOC")).queryByTitle(/./)).not.toBeInTheDocument();
    expect(screen.getByText("© 2026 The MITRE Corporation · MITRE ATT&CK®")).toBeInTheDocument();
  });

  it("shows five techniques per tactic, says how many are hidden and expands from the keyboard", async () => {
    const data = copy();
    const many = Array.from({ length: 8 }, (_, index) => ({ technique: `T1${100 + index}`, tactic: "execution" as const, count: 20 - index }));
    data.iocs!.techniques = [...many, { technique: "T1486", tactic: "impact", count: 1 }];
    const user = userEvent.setup();
    render(<DashboardApp mode="api" provider={provider(async () => data)} />);

    const toggle = await screen.findByRole("button", { name: "Hiện tất cả 9 kỹ thuật" });
    const execution = screen.getByRole("region", { name: "Thực thi" });
    expect(toggle).toHaveAttribute("aria-expanded", "false");
    expect(screen.getByText("5 kỹ thuật nhiều IOC nhất mỗi chiến thuật · đang ẩn 3 trên 9 kỹ thuật")).toBeInTheDocument();
    expect(within(execution).getAllByRole("listitem")).toHaveLength(5);
    expect(within(execution).getByLabelText("T1100, Thực thi: 20 IOC")).toBeInTheDocument();
    expect(within(execution).getByText("+3 đang ẩn")).toBeInTheDocument();

    toggle.focus();
    await user.keyboard("{Enter}");
    expect(within(execution).getAllByRole("listitem")).toHaveLength(8);
    expect(toggle).toHaveFocus();
    expect(toggle).toHaveAttribute("aria-expanded", "true");
    expect(toggle).toHaveTextContent("Thu gọn");
    expect(screen.queryByText(/đang ẩn/)).not.toBeInTheDocument();

    await user.keyboard("{Enter}");
    expect(within(execution).getAllByRole("listitem")).toHaveLength(5);
    await user.click(screen.getByRole("button", { name: "English" }));
    expect(screen.getByRole("button", { name: "Show all 9 techniques" })).toBeInTheDocument();
    expect(screen.getByText("Top 5 techniques by IOC count per tactic · 3 of 9 hidden")).toBeInTheDocument();
  });

  it("keeps the CVE block when the IOC snapshot is missing, and says empty is not safe", async () => {
    render(<DashboardApp mode="api" provider={provider(async () => ({ ...copy(), iocs: null }))} />);

    expect((await screen.findAllByText(/Khối trống không có nghĩa là an toàn/)).length).toBeGreaterThan(0);
    expect(screen.getByRole("heading", { name: "Ảnh chụp IOC (F07)" })).toBeInTheDocument();
    expect(screen.getByText(sample.response.cves.top[0].cve_id)).toBeInTheDocument();
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
  });

  it("renders a valid empty snapshot and a missing CVE source distinctly", async () => {
    const empty = copy();
    Object.assign(empty.iocs!, { total: 0, high: 0, new_24h: 0, malware: [], actors: [], techniques: [], by_source: [] });
    render(<DashboardApp mode="api" provider={provider(async () => ({ iocs: empty.iocs, cves: null }))} />);

    expect((await screen.findAllByText("Chưa có IOC nào trong ảnh chụp hiện tại.")).length).toBeGreaterThan(0);
    expect(screen.getByText("Chưa có kỹ thuật ATT&CK nào gắn với IOC trong 30 ngày.")).toBeInTheDocument();
    expect(screen.getAllByText("Chưa đọc được dữ liệu lỗ hổng.").length).toBeGreaterThan(0);
  });

  it("explains zero figures and a nearly empty timeline with the real numbers, in both languages", async () => {
    const data = copy();
    const days = data.iocs!.timeline.map((day) => ({ ...day, ip: 0, domain: 0, url: 0, hash: 0, email: 0 }));
    days[days.length - 4].ip = 7;
    days[days.length - 1].ip = 3;
    Object.assign(data.iocs!, { total: 10, high: 0, max_score: 30, timeline: days });
    data.cves = { matched: 0, kev: 0, top: [], has_technologies: false };
    const user = userEvent.setup();
    const { rerender } = render(<DashboardApp mode="api" provider={provider(async () => data)} />);

    expect(await screen.findByText("Điểm cao nhất hiện có: 30; mức Cao cần từ 70.")).toBeInTheDocument();
    expect(screen.getAllByText("Chưa khai công nghệ nên chưa có CVE nào để đối chiếu.")).toHaveLength(2);
    expect(screen.getByRole("link", { name: /Khai công nghệ ở trang Tài sản/ })).toHaveAttribute("href", "/tai-san#cong-nghe");
    expect(screen.getByText("Dữ liệu bắt đầu từ ngày 16/12/2026: cả 10 IOC đang theo dõi đều thấy lần đầu từ ngày đó, nên các ngày trước để trống.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "English" }));
    expect(screen.getByText("Highest score right now: 30; High starts at 70.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Declare technologies on the Assets page/ })).toBeInTheDocument();
    expect(screen.getByText(/^Data starts on 16\/12\/2026: all 10 tracked IOCs/)).toBeInTheDocument();

    const older = structuredClone(data);
    Object.assign(older.iocs!, { total: 25, high: 1, max_score: 80 });
    older.cves!.has_technologies = true;
    rerender(<DashboardApp mode="api" provider={provider(async () => older)} />);
    expect(await screen.findByText(/15 IOCs were first seen before these 30 days/)).toBeInTheDocument();
    expect(screen.queryByText(/Highest score right now/)).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Declare technologies/ })).not.toBeInTheDocument();
  });

  it("shows an error with the reason and retries from the keyboard", async () => {
    const load = vi.fn()
      .mockRejectedValueOnce(new DashboardError("forbidden"))
      .mockResolvedValue(copy());
    const user = userEvent.setup();
    render(<DashboardApp mode="api" provider={{ load }} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Tài khoản chưa được cấp quyền xem bảng điều khiển.");
    const refresh = screen.getByRole("button", { name: "Làm mới" });
    while (document.activeElement !== refresh) await user.tab();
    await user.keyboard("{Enter}");

    expect(await screen.findByRole("heading", { name: "Heatmap ATT&CK" })).toBeInTheDocument();
    expect(load).toHaveBeenCalledTimes(2);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("is keyboard navigable through the sidebar and switches language", async () => {
    const user = userEvent.setup();
    render(<DashboardApp mode="api" provider={createSampleDashboardProvider()} />);
    await screen.findByRole("heading", { name: "Heatmap ATT&CK" });

    const nav = screen.getByRole("navigation", { name: "Điều hướng chính" });
    expect(within(nav).getByText("Bảng điều khiển")).toHaveAttribute("aria-current", "page");
    await user.tab();
    expect(document.activeElement).toBe(within(nav).getByRole("link", { name: "Tổng quan" }));
    await user.tab();
    expect(document.activeElement).toBe(within(nav).getByRole("link", { name: "Điều tra IOC" }));
    expect(within(nav).getByRole("link", { name: "Xuất dữ liệu" })).toHaveAttribute("href", "/xuat-du-lieu");

    const english = screen.getByRole("button", { name: "English" });
    english.focus();
    await user.keyboard("{Enter}");
    expect(screen.getByRole("heading", { level: 1, name: "Dashboard" })).toBeInTheDocument();
    expect(english).toHaveAttribute("aria-pressed", "true");
  });
});
