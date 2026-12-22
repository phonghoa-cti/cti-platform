import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { AssetsApp } from "@/components/assets-app";
import { CopyButton } from "@/components/copy-button";
import { CveSampleClient } from "@/components/cve-sample-client";
import { DashboardApp } from "@/components/dashboard-app";
import { IocLookup } from "@/components/ioc-lookup";
import { createSampleAssetsDataSource } from "@/data/assets";
import { createSampleDashboardProvider } from "@/data/dashboard";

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
});
