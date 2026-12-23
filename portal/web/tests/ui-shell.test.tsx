import { readFileSync } from "node:fs";
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { renderToString } from "react-dom/server";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import Home from "@/app/page";
import { AssetsApp } from "@/components/assets-app";
import { CopyButton } from "@/components/copy-button";
import { CveSampleClient } from "@/components/cve-sample-client";
import { DashboardApp } from "@/components/dashboard-app";
import { CveStatusPanel } from "@/components/cve-status-panel";
import { IocLookup } from "@/components/ioc-lookup";
import { createSampleAssetsDataSource } from "@/data/assets";
import { CVE_STATUS_NOTICE, createSampleCveStatusProvider } from "@/data/cve-status";
import { createSampleDashboardProvider } from "@/data/dashboard";
import { useLocale } from "@/lib/locale";
import en from "@/messages/en.json";
import viMessages from "@/messages/vi.json";

const ROUTES = ["/tong-quan", "/bang-dieu-khien", "/tra-cuu", "/lo-hong", "/tai-san", "/duyet", "/xuat-du-lieu"];

describe("B58 shared shell", () => {
  it.each([
    ["Điều tra IOC", "/tra-cuu", () => <IocLookup />],
    ["Lỗ hổng", "/lo-hong", () => <CveSampleClient />],
    ["Tài sản", "/tai-san", () => <AssetsApp />],
  ])("%s reaches every other page from the sidebar", (label, own, page) => {
    render(page());
    const nav = screen.getByRole("navigation", { name: "Điều hướng chính" });
    expect(within(nav).getByText(label)).toHaveAttribute("aria-current", "page");
    expect(within(nav).getAllByRole("link").map((link) => link.getAttribute("href"))).toEqual(
      ROUTES.filter((path) => path !== own).map((path) => path === "/xuat-du-lieu" ? path : `${path}/mau`),
    );
    expect(screen.getAllByRole("main")).toHaveLength(1);
  });

  it("shows active CVE filters as removable chips and closes the detail with Escape", async () => {
    const user = userEvent.setup();
    render(<CveSampleClient />);
    const trigger = await screen.findByRole("button", { name: "Xem chi tiết CVE-2026-0001" });
    await user.click(trigger);
    expect(screen.getByRole("region", { name: "Chi tiết CVE-2026-0001" })).toHaveFocus();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("region", { name: "Chi tiết CVE-2026-0001" })).not.toBeInTheDocument();
    await waitFor(() => expect(trigger).toHaveFocus());

    await user.click(screen.getByRole("button", { name: "Bỏ lọc Chỉ KEV" }));
    expect(screen.getByRole("checkbox", { name: "Chỉ KEV" })).not.toBeChecked();
    await waitFor(() => expect(screen.queryByRole("button", { name: "Xóa bộ lọc" })).not.toBeInTheDocument());
  });

  // jsdom không dàn trang: test chỉ khóa các luật CSS; bề rộng thật đo bằng trình duyệt (B61).
  it("lets the CVE table fit beside the detail panel at 1440 and keeps the affected column readable", () => {
    const css = readFileSync("app/globals.css", "utf8");
    const beside = 1440 - 15 - 232 - 48 - 16 - 400; // thanh cuộn, menu, lề trang, khe, cột chi tiết
    expect(Number(/\.cve-app__table \{[^}]*min-width: (\d+)px/.exec(css)?.[1])).toBeLessThanOrEqual(beside);
    expect(Number(/\.cve-app__table th:nth-child\(3\) \{ min-width: (\d+)px/.exec(css)?.[1])).toBeGreaterThanOrEqual(110);
    expect(css).not.toMatch(/\.cve-app__table td[^{]*\{ white-space: nowrap/);
  });

  it("lets the CVE detail panel scroll on its own instead of stretching the row past the table (B64)", () => {
    const css = readFileSync("app/globals.css", "utf8");
    const beside = /^\.cve-app__detail \{([^}]*)\}/m.exec(css)?.[1] ?? "";
    for (const rule of ["position: sticky", "contain: size", "align-self: stretch", "min-height: min(600px, calc(100vh - 80px))", "overflow-y: auto"]) expect(beside).toContain(rule);
    expect(css).toMatch(/\.cve-app__detail \{ position: static; align-self: auto; contain: none; min-height: 0; max-height: none; \}/);
  });

  it("keeps figures visible while refreshing and exposes chart values to the keyboard", async () => {
    const sample = createSampleDashboardProvider();
    const load = vi.fn().mockImplementationOnce(() => sample.load()).mockReturnValue(new Promise(() => {}));
    const user = userEvent.setup();
    const { container } = render(<DashboardApp mode="sample" provider={{ load }} />);
    await screen.findByRole("heading", { name: "Heatmap ATT&CK" });
    const chart = container.querySelector<HTMLElement>(".f06-chart")!;
    chart.focus();
    await user.keyboard("{ArrowLeft}");
    expect(chart.querySelector(".f06-tip")).toHaveTextContent(/IOC/);

    await user.click(screen.getByRole("button", { name: "Làm mới" }));
    expect(screen.getByRole("status")).toHaveTextContent("Đang cập nhật…");
    expect(screen.getByRole("heading", { name: "Heatmap ATT&CK" })).toBeInTheDocument();
  });

  it("puts a validation error beside its field, focuses it and highlights the saved row", async () => {
    const user = userEvent.setup();
    render(<AssetsApp dataSource={createSampleAssetsDataSource()} />);
    await user.click(await screen.findByRole("button", { name: "Thêm tên miền" }));
    await user.click(screen.getByRole("button", { name: "Lưu tài sản" }));
    const input = screen.getByRole("textbox", { name: "Tên miền" });
    expect(input).toHaveFocus();
    expect(input).toHaveAccessibleDescription(screen.getByRole("alert").textContent!);
    await user.type(input, "moi.example");
    await user.click(screen.getByRole("button", { name: "Lưu tài sản" }));
    expect((await screen.findByText("moi.example")).closest("tr")).toHaveClass("is-saved");
  });

  it("reports copy success on the button itself", async () => {
    const user = userEvent.setup();
    const writeText = vi.spyOn(navigator.clipboard, "writeText").mockResolvedValue();
    render(<CopyButton value="abc" name="Collection ID" locale="vi" />);
    await user.click(screen.getByRole("button", { name: "Sao chép Collection ID" }));
    expect(writeText).toHaveBeenCalledWith("abc");
    expect(await screen.findByRole("button", { name: "Đã sao chép" })).toBeInTheDocument();
  });

  it("keeps the chosen language on another page and after a reload, hydrating from Vietnamese HTML", async () => {
    const user = userEvent.setup();
    const first = render(<IocLookup />);
    await user.click(screen.getByRole("button", { name: "English" }));
    first.unmount();
    render(<AssetsApp />);
    expect(screen.getByRole("navigation", { name: "Main navigation" })).toBeInTheDocument();
    cleanup();

    function Probe() { return <p>{useLocale()[0]}</p>; }
    const container = document.body.appendChild(document.createElement("div"));
    container.innerHTML = renderToString(<Probe />);
    expect(container).toHaveTextContent("vi");
    const errors = vi.spyOn(console, "error");
    const onRecoverableError = vi.fn();
    render(<Probe />, { container, hydrate: true, onRecoverableError });
    expect(container).toHaveTextContent("en");
    expect(onRecoverableError).not.toHaveBeenCalled();
    expect(errors).not.toHaveBeenCalled();
    errors.mockRestore();
  });

  it("still switches language when the browser blocks storage", async () => {
    const blocked = vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("blocked"); });
    const blockedSet = vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("blocked"); });
    const user = userEvent.setup();
    render(<IocLookup />);
    await user.click(screen.getByRole("button", { name: "English" }));
    expect(screen.getByRole("navigation", { name: "Main navigation" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Tiếng Việt" }));
    expect(screen.getByRole("navigation", { name: "Điều hướng chính" })).toBeInTheDocument();
    blocked.mockRestore();
    blockedSet.mockRestore();
  });

  it("renders the CVE status panel in English with the same boundary as the API notice", async () => {
    expect(viMessages.cveStatus.boundary).toBe(CVE_STATUS_NOTICE);
    const provider = createSampleCveStatusProvider();
    const { container } = render(<CveStatusPanel provider={provider} cveId="CVE-2026-0001" technologyId={101} locale="en" />);
    expect(await screen.findByRole("button", { name: "Save status" })).toBeDisabled();
    expect(screen.getByText(en.cveStatus.boundary)).toBeInTheDocument();
    expect(container.textContent).not.toMatch(/[À-ỹ]/);
  });

  it("opens the dashboard from the root path", () => {
    expect(() => Home()).toThrow(expect.objectContaining({ digest: expect.stringContaining(";/bang-dieu-khien;") }));
  });
});
